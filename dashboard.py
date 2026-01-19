#!/usr/bin/env python
"""
Web Dashboard для News Scraper
Зручний інтерфейс для керування системою
"""
from flask import Flask, render_template, jsonify, request, send_from_directory
import os
import subprocess
from datetime import datetime, timedelta
from dotenv import load_dotenv
from sqlalchemy import create_engine, func
from sqlalchemy.orm import sessionmaker
from news_scraper.pipelines import NewsArticle
import chromadb
from sentence_transformers import SentenceTransformer

load_dotenv()

app = Flask(__name__,
            static_folder='static',
            template_folder='templates')

# Налаштування БД
db_type = os.getenv("DB_TYPE", "postgresql")
db_host = os.getenv("DB_HOST", "localhost")
db_port = os.getenv("DB_PORT", "5432")
db_name = os.getenv("DB_NAME", "news_db")
db_user = os.getenv("DB_USER")
db_password = os.getenv("DB_PASSWORD")

# ChromaDB
vector_db_type = os.getenv("VECTOR_DB_TYPE", "chromadb")
chroma_dir = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")
collection_name = os.getenv("VECTOR_COLLECTION_NAME", "news_collection")

# Глобальні змінні
engine = None
Session = None
chroma_client = None
chroma_collection = None
embedding_model = None


def init_databases():
    """Ініціалізація підключень до БД"""
    global engine, Session, chroma_client, chroma_collection, embedding_model

    # PostgreSQL/MySQL
    if db_user and db_password:
        if db_type == "postgresql":
            conn_str = f"postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
        else:
            conn_str = f"mysql+mysqlconnector://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"

        try:
            engine = create_engine(conn_str, echo=False, pool_pre_ping=True)
            Session = sessionmaker(bind=engine)
        except:
            pass

    # ChromaDB
    try:
        chroma_client = chromadb.PersistentClient(path=chroma_dir)
        chroma_collection = chroma_client.get_or_create_collection(name=collection_name)
    except:
        pass


# Ініціалізація при старті
init_databases()


@app.route('/')
def index():
    """Головна сторінка dashboard"""
    return render_template('index.html')


@app.route('/api/stats')
def get_stats():
    """Статистика системи"""
    try:
        stats = {
            "postgresql": {"status": "disconnected", "total": 0, "today": 0},
            "chromadb": {"status": "disconnected", "total": 0},
            "sources": {},
            "recent": []
        }

        # PostgreSQL статистика
        if Session:
            session = Session()
            try:
                total = session.query(NewsArticle).count()
                today = session.query(NewsArticle)\
                    .filter(NewsArticle.scraped_date >= datetime.now().date())\
                    .count()

                # По джерелах
                sources = session.query(
                    NewsArticle.source,
                    func.count(NewsArticle.id).label('count')
                ).group_by(NewsArticle.source).all()

                sources_dict = {source: count for source, count in sources}

                # Останні новини
                recent = session.query(NewsArticle)\
                    .order_by(NewsArticle.scraped_date.desc())\
                    .limit(5)\
                    .all()

                recent_list = [{
                    "id": n.id,
                    "title": n.title,
                    "source": n.source,
                    "date": n.published_date.isoformat() if n.published_date else None
                } for n in recent]

                stats["postgresql"] = {
                    "status": "connected",
                    "total": total,
                    "today": today
                }
                stats["sources"] = sources_dict
                stats["recent"] = recent_list

            except Exception as e:
                stats["postgresql"]["error"] = str(e)
            finally:
                session.close()

        # ChromaDB статистика
        if chroma_collection:
            try:
                count = chroma_collection.count()
                stats["chromadb"] = {
                    "status": "connected",
                    "total": count
                }
            except Exception as e:
                stats["chromadb"]["error"] = str(e)

        return jsonify(stats)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/news')
def get_news():
    """Отримати список новин"""
    if not Session:
        return jsonify({"error": "Database not connected"}), 500

    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    source = request.args.get('source')
    search = request.args.get('search')

    session = Session()

    try:
        query = session.query(NewsArticle)

        if source:
            query = query.filter(NewsArticle.source == source)

        if search:
            query = query.filter(
                NewsArticle.title.ilike(f'%{search}%') |
                NewsArticle.content.ilike(f'%{search}%')
            )

        total = query.count()

        news = query.order_by(NewsArticle.published_date.desc())\
            .offset((page - 1) * per_page)\
            .limit(per_page)\
            .all()

        news_list = [{
            "id": n.id,
            "title": n.title,
            "url": n.url,
            "source": n.source,
            "category": n.category,
            "summary": n.summary,
            "image_url": n.image_url,
            "author": n.author,
            "published_date": n.published_date.isoformat() if n.published_date else None,
            "language": n.language
        } for n in news]

        return jsonify({
            "news": news_list,
            "total": total,
            "page": page,
            "per_page": per_page,
            "pages": (total + per_page - 1) // per_page
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        session.close()


@app.route('/api/rag/search', methods=['POST'])
def rag_search():
    """RAG семантичний пошук"""
    if not chroma_collection:
        return jsonify({"error": "ChromaDB not connected"}), 500

    data = request.get_json()
    query = data.get('query', '')
    n_results = data.get('n_results', 5)

    if not query:
        return jsonify({"error": "Query required"}), 400

    try:
        # Lazy load моделі
        global embedding_model
        if not embedding_model:
            model_name = os.getenv("EMBEDDING_MODEL",
                "sentence-transformers/paraphrase-multilingual-mpnet-base-v2")
            embedding_model = SentenceTransformer(model_name)

        # Створення embedding
        query_embedding = embedding_model.encode(query).tolist()

        # Пошук
        results = chroma_collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results
        )

        formatted_results = []
        for i in range(len(results['ids'][0])):
            formatted_results.append({
                "id": results['ids'][0][i],
                "text": results['documents'][0][i][:300] + "...",
                "metadata": results['metadatas'][0][i],
                "score": 1 - results['distances'][0][i] if 'distances' in results else None
            })

        return jsonify({
            "success": True,
            "results": formatted_results,
            "count": len(formatted_results)
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/scraper/run', methods=['POST'])
def run_scraper():
    """Запустити scraper"""
    data = request.get_json()
    spiders = data.get('spiders', ['all'])

    try:
        # Запуск scraper в фоні
        cmd = ['python', 'run_scraper.py', '--spiders'] + spiders

        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        return jsonify({
            "success": True,
            "message": f"Scraper запущено для: {', '.join(spiders)}",
            "pid": process.pid
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/sources')
def get_sources():
    """Список доступних джерел"""
    sources = [
        {"id": "ukr_pravda", "name": "Українська Правда", "type": "ukrainian"},
        {"id": "liga_news", "name": "Liga.net", "type": "ukrainian"},
        {"id": "channel24", "name": "24 Канал", "type": "ukrainian"},
        {"id": "bbc_news", "name": "BBC News", "type": "international"},
        {"id": "reuters", "name": "Reuters", "type": "international"},
        {"id": "ap_news", "name": "Associated Press", "type": "international"},
        {"id": "techcrunch", "name": "TechCrunch", "type": "tech"},
        {"id": "wired", "name": "Wired", "type": "tech"},
        {"id": "rss_feed", "name": "RSS Feeds", "type": "rss"},
    ]
    return jsonify(sources)


@app.route('/health')
def health():
    """Health check"""
    return jsonify({
        "status": "healthy",
        "postgresql": "connected" if Session else "disconnected",
        "chromadb": "connected" if chroma_collection else "disconnected"
    })


if __name__ == '__main__':
    print("=" * 60)
    print("🎨 News Scraper Dashboard")
    print("=" * 60)
    print(f"📡 Dashboard: http://localhost:8000")
    print(f"💚 Health: http://localhost:8000/health")
    print("=" * 60)
    print("\n✨ Відкрийте браузер та перейдіть на http://localhost:8000")
    print("Press CTRL+C to stop\n")

    app.run(debug=True, host='0.0.0.0', port=8000)
