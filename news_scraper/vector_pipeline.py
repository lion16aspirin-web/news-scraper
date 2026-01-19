"""
Pipeline для збереження новин у векторну базу даних (ChromaDB, Pinecone, Qdrant)
Для використання з RAG агентами
"""
import os
from typing import List, Dict, Any
import chromadb
from chromadb.config import Settings
from itemadapter import ItemAdapter
from sentence_transformers import SentenceTransformer
import hashlib


class VectorDatabasePipeline:
    """
    Pipeline для збереження новин у векторну БД
    Підтримує: ChromaDB (локально), Pinecone, Qdrant
    """

    def __init__(self, vector_db_type, collection_name="news_collection"):
        self.vector_db_type = vector_db_type.lower()
        self.collection_name = collection_name
        self.client = None
        self.collection = None
        self.embedding_model = None

    @classmethod
    def from_crawler(cls, crawler):
        vector_db_type = crawler.settings.get("VECTOR_DB_TYPE", "chromadb")
        collection_name = crawler.settings.get("VECTOR_COLLECTION_NAME", "news_collection")
        return cls(vector_db_type, collection_name)

    def open_spider(self, spider):
        """Ініціалізація векторної БД при старті"""
        spider.logger.info(f"Initializing vector database: {self.vector_db_type}")

        # Завантаження моделі для embeddings
        # Використовуємо багатомовну модель для українських та англійських новин
        model_name = os.getenv("EMBEDDING_MODEL", "sentence-transformers/paraphrase-multilingual-mpnet-base-v2")
        spider.logger.info(f"Loading embedding model: {model_name}")
        self.embedding_model = SentenceTransformer(model_name)

        if self.vector_db_type == "chromadb":
            self._init_chromadb(spider)
        elif self.vector_db_type == "pinecone":
            self._init_pinecone(spider)
        elif self.vector_db_type == "qdrant":
            self._init_qdrant(spider)
        else:
            spider.logger.warning(f"Unknown vector DB type: {self.vector_db_type}, using ChromaDB")
            self._init_chromadb(spider)

    def _init_chromadb(self, spider):
        """Ініціалізація ChromaDB"""
        persist_directory = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")

        self.client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )

        # Створення або отримання колекції
        try:
            self.collection = self.client.get_collection(name=self.collection_name)
            spider.logger.info(f"Using existing collection: {self.collection_name}")
        except:
            self.collection = self.client.create_collection(
                name=self.collection_name,
                metadata={"description": "News articles for RAG"}
            )
            spider.logger.info(f"Created new collection: {self.collection_name}")

    def _init_pinecone(self, spider):
        """Ініціалізація Pinecone"""
        try:
            from pinecone import Pinecone, ServerlessSpec

            api_key = os.getenv("PINECONE_API_KEY")
            environment = os.getenv("PINECONE_ENVIRONMENT", "us-east-1")

            if not api_key:
                spider.logger.error("PINECONE_API_KEY not set in environment")
                return

            pc = Pinecone(api_key=api_key)

            # Створення або підключення до індексу
            index_name = self.collection_name

            if index_name not in pc.list_indexes().names():
                pc.create_index(
                    name=index_name,
                    dimension=768,  # Розмірність для paraphrase-multilingual-mpnet
                    metric="cosine",
                    spec=ServerlessSpec(cloud="aws", region=environment)
                )
                spider.logger.info(f"Created Pinecone index: {index_name}")

            self.collection = pc.Index(index_name)
            spider.logger.info(f"Connected to Pinecone index: {index_name}")

        except Exception as e:
            spider.logger.error(f"Failed to initialize Pinecone: {e}")

    def _init_qdrant(self, spider):
        """Ініціалізація Qdrant"""
        try:
            from qdrant_client import QdrantClient
            from qdrant_client.models import Distance, VectorParams

            url = os.getenv("QDRANT_URL", "http://localhost:6333")
            api_key = os.getenv("QDRANT_API_KEY")

            self.client = QdrantClient(url=url, api_key=api_key)

            # Створення колекції якщо не існує
            collections = self.client.get_collections().collections
            collection_names = [col.name for col in collections]

            if self.collection_name not in collection_names:
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(size=768, distance=Distance.COSINE)
                )
                spider.logger.info(f"Created Qdrant collection: {self.collection_name}")

            self.collection = self.collection_name
            spider.logger.info(f"Connected to Qdrant collection: {self.collection_name}")

        except Exception as e:
            spider.logger.error(f"Failed to initialize Qdrant: {e}")

    def close_spider(self, spider):
        """Закриття з'єднання"""
        spider.logger.info("Closing vector database connection")

    def process_item(self, item, spider):
        """Обробка та збереження новини у векторну БД"""
        if not self.collection:
            spider.logger.warning("Vector database not initialized, skipping")
            return item

        adapter = ItemAdapter(item)

        try:
            # Підготовка тексту для embedding
            text_content = self._prepare_text_for_embedding(adapter)

            # Генерація embedding
            embedding = self.embedding_model.encode(text_content).tolist()

            # Генерація унікального ID
            doc_id = self._generate_id(adapter.get("url"))

            # Метадані
            metadata = {
                "title": adapter.get("title", ""),
                "url": adapter.get("url", ""),
                "source": adapter.get("source", ""),
                "category": adapter.get("category", ""),
                "author": adapter.get("author", ""),
                "published_date": adapter.get("published_date").isoformat() if adapter.get("published_date") else "",
                "scraped_date": adapter.get("scraped_date").isoformat() if adapter.get("scraped_date") else "",
                "language": adapter.get("language", ""),
                "tags": adapter.get("tags", ""),
            }

            # Збереження в відповідну БД
            if self.vector_db_type == "chromadb":
                self._save_to_chromadb(doc_id, text_content, embedding, metadata, spider)
            elif self.vector_db_type == "pinecone":
                self._save_to_pinecone(doc_id, embedding, metadata, spider)
            elif self.vector_db_type == "qdrant":
                self._save_to_qdrant(doc_id, embedding, metadata, text_content, spider)

            spider.logger.info(f"Saved to vector DB: {adapter.get('title')}")

        except Exception as e:
            spider.logger.error(f"Error saving to vector DB: {e}")

        return item

    def _prepare_text_for_embedding(self, adapter):
        """Підготовка тексту для створення embedding"""
        title = adapter.get("title", "")
        summary = adapter.get("summary", "")
        content = adapter.get("content", "")

        # Комбінуємо title, summary та частину content
        text_parts = [title]

        if summary:
            text_parts.append(summary)

        if content:
            # Обмежуємо content до 1000 символів для ефективності
            text_parts.append(content[:1000])

        return " ".join(text_parts)

    def _generate_id(self, url):
        """Генерація унікального ID з URL"""
        return hashlib.md5(url.encode()).hexdigest()

    def _save_to_chromadb(self, doc_id, text, embedding, metadata, spider):
        """Збереження в ChromaDB"""
        try:
            # Перевіряємо чи документ вже існує
            existing = self.collection.get(ids=[doc_id])

            if existing['ids']:
                spider.logger.debug(f"Document already exists in ChromaDB: {doc_id}")
                return

            self.collection.add(
                ids=[doc_id],
                embeddings=[embedding],
                documents=[text],
                metadatas=[metadata]
            )
        except Exception as e:
            spider.logger.error(f"ChromaDB save error: {e}")

    def _save_to_pinecone(self, doc_id, embedding, metadata, spider):
        """Збереження в Pinecone"""
        try:
            self.collection.upsert(
                vectors=[(doc_id, embedding, metadata)]
            )
        except Exception as e:
            spider.logger.error(f"Pinecone save error: {e}")

    def _save_to_qdrant(self, doc_id, embedding, metadata, text, spider):
        """Збереження в Qdrant"""
        try:
            from qdrant_client.models import PointStruct

            # Додаємо текст до метадати для Qdrant
            metadata["text"] = text

            self.client.upsert(
                collection_name=self.collection,
                points=[
                    PointStruct(
                        id=doc_id,
                        vector=embedding,
                        payload=metadata
                    )
                ]
            )
        except Exception as e:
            spider.logger.error(f"Qdrant save error: {e}")
