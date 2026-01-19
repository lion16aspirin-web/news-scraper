#!/usr/bin/env python
"""
Швидкий тест RAG системи
Перевірка векторної БД та семантичного пошуку
"""
import os
import sys
from dotenv import load_dotenv

load_dotenv()


def test_chromadb():
    """Тест ChromaDB"""
    print("=" * 60)
    print("🧪 Тестування ChromaDB")
    print("=" * 60)

    try:
        import chromadb
        from sentence_transformers import SentenceTransformer

        # Підключення
        persist_dir = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")
        collection_name = os.getenv("VECTOR_COLLECTION_NAME", "news_collection")

        print(f"\n📁 Directory: {persist_dir}")
        print(f"📚 Collection: {collection_name}")

        client = chromadb.PersistentClient(path=persist_dir)
        collection = client.get_or_create_collection(name=collection_name)

        # Статистика
        count = collection.count()
        print(f"\n✅ ChromaDB працює!")
        print(f"📊 Документів у БД: {count}")

        if count == 0:
            print("\n⚠️  База порожня. Запустіть scraper:")
            print("   python run_scraper.py --spiders rss_feed")
            return False

        # Тест пошуку
        print("\n🔍 Тестування семантичного пошуку...")

        model = SentenceTransformer(
            os.getenv("EMBEDDING_MODEL", "sentence-transformers/paraphrase-multilingual-mpnet-base-v2")
        )

        # Тестовий запит
        test_queries = [
            "новини про технології",
            "штучний інтелект",
            "останні події"
        ]

        for query in test_queries:
            print(f"\n📝 Запит: '{query}'")
            query_embedding = model.encode(query).tolist()

            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=3
            )

            if results['ids'] and len(results['ids'][0]) > 0:
                print(f"   ✓ Знайдено {len(results['ids'][0])} результатів")
                for i, (doc_id, metadata) in enumerate(zip(results['ids'][0], results['metadatas'][0])):
                    print(f"   {i+1}. {metadata.get('title', 'No title')[:60]}...")
            else:
                print("   ❌ Нічого не знайдено")

        print("\n✅ Всі тести пройдено!")
        return True

    except ImportError as e:
        print(f"\n❌ Помилка: {e}")
        print("\n💡 Встановіть залежності:")
        print("   pip install -r requirements.txt")
        return False

    except Exception as e:
        print(f"\n❌ Помилка: {e}")
        return False


def test_rag_api():
    """Тест RAG API"""
    print("\n" + "=" * 60)
    print("🧪 Тестування RAG API")
    print("=" * 60)

    try:
        import requests

        # Перевірка доступності API
        print("\n📡 Перевірка API на http://localhost:5001...")

        try:
            response = requests.get("http://localhost:5001/health", timeout=2)

            if response.status_code == 200:
                data = response.json()
                print(f"✅ RAG API працює!")
                print(f"📊 Документів: {data.get('documents_count', 'N/A')}")

                # Тест пошуку
                print("\n🔍 Тестування пошуку через API...")

                search_response = requests.post(
                    "http://localhost:5001/api/search",
                    json={
                        "query": "новини про технології",
                        "n_results": 3
                    },
                    timeout=10
                )

                if search_response.status_code == 200:
                    results = search_response.json()
                    print(f"✅ Пошук працює!")
                    print(f"📊 Знайдено: {results['count']} результатів")

                    for i, result in enumerate(results['results'][:3], 1):
                        print(f"   {i}. {result['metadata']['title'][:60]}...")

                return True

            else:
                print(f"❌ API недоступний (код: {response.status_code})")
                return False

        except requests.exceptions.ConnectionError:
            print("❌ RAG API не запущений")
            print("\n💡 Запустіть API:")
            print("   python rag_api.py")
            return False

    except ImportError:
        print("❌ Модуль requests не встановлено")
        print("   pip install requests")
        return False


def test_postgresql():
    """Тест PostgreSQL підключення"""
    print("\n" + "=" * 60)
    print("🧪 Тестування PostgreSQL")
    print("=" * 60)

    try:
        from sqlalchemy import create_engine
        from news_scraper.pipelines import NewsArticle

        db_type = os.getenv("DB_TYPE", "postgresql")
        db_host = os.getenv("DB_HOST", "localhost")
        db_port = os.getenv("DB_PORT", "5432")
        db_name = os.getenv("DB_NAME", "news_db")
        db_user = os.getenv("DB_USER")
        db_password = os.getenv("DB_PASSWORD")

        if not db_user or not db_password:
            print("⚠️  DB credentials не налаштовані в .env")
            return False

        print(f"\n📡 Підключення до {db_type}...")

        if db_type == "postgresql":
            conn_str = f"postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
        else:
            conn_str = f"mysql+mysqlconnector://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"

        engine = create_engine(conn_str, echo=False)

        with engine.connect() as conn:
            result = conn.execute("SELECT COUNT(*) FROM news_articles")
            count = result.scalar()
            print(f"✅ PostgreSQL працює!")
            print(f"📊 Новин у БД: {count}")

        engine.dispose()
        return True

    except Exception as e:
        print(f"❌ Помилка PostgreSQL: {e}")
        print("\n💡 Перевірте:")
        print("   1. Чи запущений PostgreSQL")
        print("   2. Чи правильні credentials в .env")
        print("   3. Чи створена база: python setup_database.py")
        return False


def main():
    """Запуск всіх тестів"""
    print("\n🚀 News Scraper RAG - Система тестування\n")

    # Перевірка .env
    if not os.path.exists(".env"):
        print("❌ Файл .env не знайдено!")
        print("💡 Створіть .env на основі .env.example")
        return

    results = {
        "PostgreSQL": test_postgresql(),
        "ChromaDB": test_chromadb(),
        "RAG API": test_rag_api()
    }

    # Підсумок
    print("\n" + "=" * 60)
    print("📊 ПІДСУМОК ТЕСТУВАННЯ")
    print("=" * 60)

    for name, status in results.items():
        emoji = "✅" if status else "❌"
        print(f"{emoji} {name}: {'OK' if status else 'FAILED'}")

    all_passed = all(results.values())

    if all_passed:
        print("\n🎉 Всі тести пройдено! Система готова до роботи.")
        print("\n📚 Наступні кроки:")
        print("   1. Запустіть scraper: python run_scraper.py --spiders all")
        print("   2. Запустіть API: python api_server.py &")
        print("   3. Запустіть RAG API: python rag_api.py &")
        print("   4. Відкрийте документацію: http://localhost:5000/api/docs")
    else:
        print("\n⚠️  Деякі тести не пройдено. Перевірте помилки вище.")

    print("")


if __name__ == "__main__":
    main()
