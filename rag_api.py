#!/usr/bin/env python
"""
RAG API для семантичного пошуку новин
Інтеграція з n8n, LangChain, LlamaIndex
"""
from flask import Flask, jsonify, request
from flask_cors import CORS
import os
from dotenv import load_dotenv
import chromadb
from sentence_transformers import SentenceTransformer

load_dotenv()

app = Flask(__name__)
CORS(app)

# Ініціалізація
vector_db_type = os.getenv("VECTOR_DB_TYPE", "chromadb")
collection_name = os.getenv("VECTOR_COLLECTION_NAME", "news_collection")
model_name = os.getenv("EMBEDDING_MODEL", "sentence-transformers/paraphrase-multilingual-mpnet-base-v2")

print(f"🤖 Loading embedding model: {model_name}")
embedding_model = SentenceTransformer(model_name)

# Підключення до векторної БД
if vector_db_type == "chromadb":
    persist_directory = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")
    chroma_client = chromadb.PersistentClient(path=persist_directory)
    collection = chroma_client.get_or_create_collection(name=collection_name)
elif vector_db_type == "pinecone":
    from pinecone import Pinecone
    api_key = os.getenv("PINECONE_API_KEY")
    pc = Pinecone(api_key=api_key)
    collection = pc.Index(collection_name)
elif vector_db_type == "qdrant":
    from qdrant_client import QdrantClient
    url = os.getenv("QDRANT_URL", "http://localhost:6333")
    api_key = os.getenv("QDRANT_API_KEY")
    qdrant_client = QdrantClient(url=url, api_key=api_key)
    collection = collection_name


@app.route("/")
def home():
    """Головна сторінка RAG API"""
    return jsonify({
        "name": "News Scraper RAG API",
        "version": "1.0.0",
        "description": "Семантичний пошук новин для RAG агентів",
        "vector_db": vector_db_type,
        "collection": collection_name,
        "endpoints": {
            "/api/search": "Семантичний пошук новин",
            "/api/search/hybrid": "Гібридний пошук (семантичний + ключові слова)",
            "/api/similar": "Пошук схожих новин",
            "/api/stats": "Статистика векторної БД",
        }
    })


@app.route("/health")
def health():
    """Health check"""
    try:
        if vector_db_type == "chromadb":
            count = collection.count()
        elif vector_db_type == "qdrant":
            from qdrant_client.models import Filter
            count = qdrant_client.count(collection_name=collection).count
        else:
            count = "N/A"

        return jsonify({
            "status": "healthy",
            "vector_db": vector_db_type,
            "documents_count": count
        }), 200
    except Exception as e:
        return jsonify({
            "status": "unhealthy",
            "error": str(e)
        }), 500


@app.route("/api/search", methods=["POST"])
def semantic_search():
    """
    Семантичний пошук новин для RAG агента

    Body (JSON):
    {
        "query": "останні новини про штучний інтелект",
        "n_results": 5,
        "filter": {
            "source": "BBC News",
            "language": "en"
        }
    }
    """
    try:
        data = request.get_json()
        query = data.get("query")
        n_results = data.get("n_results", 5)
        filters = data.get("filter", {})

        if not query:
            return jsonify({
                "success": False,
                "error": "Query is required"
            }), 400

        # Генерація embedding для запиту
        query_embedding = embedding_model.encode(query).tolist()

        # Пошук в векторній БД
        if vector_db_type == "chromadb":
            results = _search_chromadb(query_embedding, n_results, filters)
        elif vector_db_type == "pinecone":
            results = _search_pinecone(query_embedding, n_results, filters)
        elif vector_db_type == "qdrant":
            results = _search_qdrant(query_embedding, n_results, filters)
        else:
            return jsonify({
                "success": False,
                "error": "Unsupported vector DB"
            }), 500

        return jsonify({
            "success": True,
            "query": query,
            "results": results,
            "count": len(results)
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route("/api/search/hybrid", methods=["POST"])
def hybrid_search():
    """
    Гібридний пошук (семантичний + ключові слова)
    Краща точність для RAG
    """
    try:
        data = request.get_json()
        query = data.get("query")
        keywords = data.get("keywords", [])  # Додаткові ключові слова
        n_results = data.get("n_results", 5)

        if not query:
            return jsonify({
                "success": False,
                "error": "Query is required"
            }), 400

        # Семантичний пошук
        query_embedding = embedding_model.encode(query).tolist()

        # Фільтр по ключовим словам
        where_filters = {}
        if keywords:
            # Це залежить від вашої імплементації
            pass

        if vector_db_type == "chromadb":
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                where=where_filters if where_filters else None
            )

            formatted_results = []
            for i in range(len(results['ids'][0])):
                formatted_results.append({
                    "id": results['ids'][0][i],
                    "text": results['documents'][0][i],
                    "metadata": results['metadatas'][0][i],
                    "distance": results['distances'][0][i] if 'distances' in results else None
                })

            return jsonify({
                "success": True,
                "query": query,
                "keywords": keywords,
                "results": formatted_results,
                "count": len(formatted_results)
            })

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route("/api/similar", methods=["POST"])
def find_similar():
    """
    Знайти схожі новини до даного тексту
    Корисно для рекомендацій
    """
    try:
        data = request.get_json()
        text = data.get("text")
        n_results = data.get("n_results", 5)

        if not text:
            return jsonify({
                "success": False,
                "error": "Text is required"
            }), 400

        # Генерація embedding
        text_embedding = embedding_model.encode(text).tolist()

        # Пошук схожих
        if vector_db_type == "chromadb":
            results = collection.query(
                query_embeddings=[text_embedding],
                n_results=n_results
            )

            formatted_results = []
            for i in range(len(results['ids'][0])):
                formatted_results.append({
                    "id": results['ids'][0][i],
                    "text": results['documents'][0][i],
                    "metadata": results['metadatas'][0][i],
                    "similarity": 1 - results['distances'][0][i] if 'distances' in results else None
                })

            return jsonify({
                "success": True,
                "results": formatted_results,
                "count": len(formatted_results)
            })

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route("/api/stats", methods=["GET"])
def get_stats():
    """Статистика векторної БД"""
    try:
        if vector_db_type == "chromadb":
            count = collection.count()
            # Отримати sample для статистики
            sample = collection.peek(10)

            sources = {}
            languages = {}

            for metadata in sample.get('metadatas', []):
                source = metadata.get('source', 'Unknown')
                sources[source] = sources.get(source, 0) + 1

                lang = metadata.get('language', 'Unknown')
                languages[lang] = languages.get(lang, 0) + 1

            return jsonify({
                "success": True,
                "total_documents": count,
                "sample_size": len(sample.get('ids', [])),
                "sources": sources,
                "languages": languages
            })

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


# Helper functions
def _search_chromadb(query_embedding, n_results, filters):
    """Пошук в ChromaDB"""
    where_clause = None
    if filters:
        where_clause = {k: v for k, v in filters.items() if v is not None}

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=n_results,
        where=where_clause
    )

    formatted_results = []
    for i in range(len(results['ids'][0])):
        formatted_results.append({
            "id": results['ids'][0][i],
            "text": results['documents'][0][i],
            "metadata": results['metadatas'][0][i],
            "score": 1 - results['distances'][0][i] if 'distances' in results else None
        })

    return formatted_results


def _search_pinecone(query_embedding, n_results, filters):
    """Пошук в Pinecone"""
    results = collection.query(
        vector=query_embedding,
        top_k=n_results,
        filter=filters if filters else None,
        include_metadata=True
    )

    formatted_results = []
    for match in results['matches']:
        formatted_results.append({
            "id": match['id'],
            "metadata": match.get('metadata', {}),
            "score": match.get('score')
        })

    return formatted_results


def _search_qdrant(query_embedding, n_results, filters):
    """Пошук в Qdrant"""
    from qdrant_client.models import Filter, FieldCondition, MatchValue

    # Створення фільтрів
    filter_conditions = []
    if filters:
        for key, value in filters.items():
            filter_conditions.append(
                FieldCondition(key=key, match=MatchValue(value=value))
            )

    search_filter = Filter(must=filter_conditions) if filter_conditions else None

    results = qdrant_client.search(
        collection_name=collection,
        query_vector=query_embedding,
        limit=n_results,
        query_filter=search_filter
    )

    formatted_results = []
    for hit in results:
        formatted_results.append({
            "id": hit.id,
            "text": hit.payload.get('text', ''),
            "metadata": {k: v for k, v in hit.payload.items() if k != 'text'},
            "score": hit.score
        })

    return formatted_results


if __name__ == "__main__":
    print("=" * 60)
    print("🤖 RAG API Server for News Scraper")
    print("=" * 60)
    print(f"📡 API: http://0.0.0.0:5001")
    print(f"💚 Health: http://0.0.0.0:5001/health")
    print(f"🗃️  Vector DB: {vector_db_type}")
    print(f"📚 Collection: {collection_name}")
    print("=" * 60)
    print("\n✨ Ready for RAG queries!")
    print("Press CTRL+C to stop\n")

    app.run(debug=False, host="0.0.0.0", port=5001)
