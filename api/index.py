#!/usr/bin/env python
"""
Web Dashboard для News Scraper (Vercel версія)
"""
import sys
import os

# Додаємо батьківську директорію до шляху
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from flask import Flask, render_template, jsonify, request
from datetime import datetime
from dotenv import load_dotenv
from sqlalchemy import create_engine, func
from sqlalchemy.orm import sessionmaker

try:
    from news_scraper.pipelines import NewsArticle
    HAS_DB_MODEL = True
except:
    HAS_DB_MODEL = False
    class NewsArticle:
        pass

load_dotenv()

app = Flask(__name__,
            static_folder='../static',
            template_folder='../templates')

# Налаштування БД
db_user = os.getenv("DB_USER")
db_password = os.getenv("DB_PASSWORD")
db_host = os.getenv("DB_HOST", "ep-rapid-moon-a5x3y7z8.us-east-2.aws.neon.tech")
db_name = os.getenv("DB_NAME", "news_db")
db_url = os.getenv("DATABASE_URL")  # Neon PostgreSQL

# Глобальні змінні
engine = None
Session = None


def init_database():
    """Ініціалізація підключення до БД"""
    global engine, Session

    # Використовуємо DATABASE_URL від Neon або створюємо з компонентів
    conn_str = db_url or f"postgresql://{db_user}:{db_password}@{db_host}/{db_name}"

    if not (db_url or (db_user and db_password)) or not HAS_DB_MODEL:
        print("⚠️  PostgreSQL not configured")
        return

    try:
        engine = create_engine(conn_str, echo=False, pool_pre_ping=True)
        Session = sessionmaker(bind=engine)
        print("✅ PostgreSQL connected!")
    except Exception as e:
        print(f"⚠️  PostgreSQL connection failed: {e}")


# Ініціалізація при старті
init_database()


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
            "chromadb": {"status": "disabled", "total": 0},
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
        "chromadb": "disabled"
    })


# For Vercel
app = app
