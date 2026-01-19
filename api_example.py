#!/usr/bin/env python
"""
Приклад REST API для доступу до новин
Можна використовувати для інтеграції з вашим YouTube проектом
"""
from flask import Flask, jsonify, request
from flask_cors import CORS
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from news_scraper.pipelines import NewsArticle
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app)  # Дозволяє CORS для frontend

# Підключення до БД
db_type = os.getenv("DB_TYPE", "postgresql")
db_host = os.getenv("DB_HOST", "localhost")
db_port = os.getenv("DB_PORT", "5432")
db_name = os.getenv("DB_NAME", "news_db")
db_user = os.getenv("DB_USER")
db_password = os.getenv("DB_PASSWORD")

if db_type == "postgresql":
    connection_string = f"postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
else:
    connection_string = f"mysql+mysqlconnector://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"

engine = create_engine(connection_string, echo=False)
Session = sessionmaker(bind=engine)


def serialize_article(article):
    """Конвертація NewsArticle в словник"""
    return {
        "id": article.id,
        "title": article.title,
        "url": article.url,
        "source": article.source,
        "category": article.category,
        "content": article.content,
        "summary": article.summary,
        "image_url": article.image_url,
        "author": article.author,
        "published_date": article.published_date.isoformat() if article.published_date else None,
        "scraped_date": article.scraped_date.isoformat() if article.scraped_date else None,
        "tags": article.tags.split(",") if article.tags else [],
        "language": article.language,
    }


@app.route("/")
def home():
    """Головна сторінка API"""
    return jsonify({
        "name": "News Scraper API",
        "version": "1.0",
        "endpoints": {
            "/api/news": "Отримати список новин",
            "/api/news/<id>": "Отримати конкретну новину",
            "/api/news/latest": "Останні новини",
            "/api/news/today": "Новини за сьогодні",
            "/api/sources": "Список джерел",
            "/api/stats": "Статистика",
        }
    })


@app.route("/api/news", methods=["GET"])
def get_news():
    """
    Отримати список новин з фільтрами

    Параметри:
    - source: фільтр по джерелу
    - category: фільтр по категорії
    - language: фільтр по мові (uk/en)
    - days: новини за останні N днів
    - limit: кількість новин (default: 50)
    - offset: зміщення для пагінації
    """
    session = Session()

    # Параметри запиту
    source = request.args.get("source")
    category = request.args.get("category")
    language = request.args.get("language")
    days = request.args.get("days", type=int)
    limit = request.args.get("limit", default=50, type=int)
    offset = request.args.get("offset", default=0, type=int)

    # Побудова запиту
    query = session.query(NewsArticle)

    if source:
        query = query.filter(NewsArticle.source == source)

    if category:
        query = query.filter(NewsArticle.category == category)

    if language:
        query = query.filter(NewsArticle.language == language)

    if days:
        date_from = datetime.now() - timedelta(days=days)
        query = query.filter(NewsArticle.scraped_date >= date_from)

    # Пагінація
    total = query.count()
    articles = query.order_by(NewsArticle.published_date.desc())\
                    .offset(offset)\
                    .limit(limit)\
                    .all()

    session.close()

    return jsonify({
        "total": total,
        "limit": limit,
        "offset": offset,
        "news": [serialize_article(article) for article in articles]
    })


@app.route("/api/news/<int:news_id>", methods=["GET"])
def get_news_by_id(news_id):
    """Отримати конкретну новину по ID"""
    session = Session()
    article = session.query(NewsArticle).filter_by(id=news_id).first()
    session.close()

    if not article:
        return jsonify({"error": "News not found"}), 404

    return jsonify(serialize_article(article))


@app.route("/api/news/latest", methods=["GET"])
def get_latest_news():
    """Отримати останні 10 новин"""
    limit = request.args.get("limit", default=10, type=int)

    session = Session()
    articles = session.query(NewsArticle)\
                     .order_by(NewsArticle.published_date.desc())\
                     .limit(limit)\
                     .all()
    session.close()

    return jsonify({
        "news": [serialize_article(article) for article in articles]
    })


@app.route("/api/news/today", methods=["GET"])
def get_today_news():
    """Отримати новини за сьогодні"""
    session = Session()
    today = datetime.now().date()

    articles = session.query(NewsArticle)\
                     .filter(NewsArticle.scraped_date >= today)\
                     .order_by(NewsArticle.published_date.desc())\
                     .all()
    session.close()

    return jsonify({
        "date": today.isoformat(),
        "total": len(articles),
        "news": [serialize_article(article) for article in articles]
    })


@app.route("/api/sources", methods=["GET"])
def get_sources():
    """Отримати список всіх джерел"""
    session = Session()

    # Отримуємо унікальні джерела з кількістю новин
    sources = session.query(
        NewsArticle.source,
        session.query(NewsArticle).filter(NewsArticle.source == NewsArticle.source).count().label('count')
    ).distinct().all()

    session.close()

    return jsonify({
        "sources": [{"name": source, "count": count} for source, count in sources]
    })


@app.route("/api/stats", methods=["GET"])
def get_stats():
    """Отримати статистику"""
    session = Session()

    # Загальна статистика
    total_news = session.query(NewsArticle).count()

    # По джерелах
    sources_stats = {}
    sources = session.query(NewsArticle.source).distinct().all()
    for (source,) in sources:
        count = session.query(NewsArticle).filter_by(source=source).count()
        sources_stats[source] = count

    # По категоріях
    categories_stats = {}
    categories = session.query(NewsArticle.category).distinct().all()
    for (category,) in categories:
        if category:
            count = session.query(NewsArticle).filter_by(category=category).count()
            categories_stats[category] = count

    # За сьогодні
    today = datetime.now().date()
    today_count = session.query(NewsArticle)\
                        .filter(NewsArticle.scraped_date >= today)\
                        .count()

    # За тиждень
    week_ago = datetime.now() - timedelta(days=7)
    week_count = session.query(NewsArticle)\
                       .filter(NewsArticle.scraped_date >= week_ago)\
                       .count()

    session.close()

    return jsonify({
        "total_news": total_news,
        "today": today_count,
        "last_7_days": week_count,
        "by_source": sources_stats,
        "by_category": categories_stats,
    })


@app.route("/api/search", methods=["GET"])
def search_news():
    """
    Пошук новин по ключовим словам

    Параметри:
    - q: пошуковий запит
    - limit: кількість результатів
    """
    query_text = request.args.get("q", "")
    limit = request.args.get("limit", default=20, type=int)

    if not query_text:
        return jsonify({"error": "Query parameter 'q' is required"}), 400

    session = Session()

    # Пошук в заголовках та контенті
    articles = session.query(NewsArticle)\
                     .filter(
                         (NewsArticle.title.ilike(f"%{query_text}%")) |
                         (NewsArticle.content.ilike(f"%{query_text}%"))
                     )\
                     .order_by(NewsArticle.published_date.desc())\
                     .limit(limit)\
                     .all()

    session.close()

    return jsonify({
        "query": query_text,
        "total": len(articles),
        "news": [serialize_article(article) for article in articles]
    })


if __name__ == "__main__":
    print("🚀 Starting News Scraper API...")
    print("📡 API available at: http://localhost:5000")
    print("\nEndpoints:")
    print("  GET /api/news          - List all news")
    print("  GET /api/news/<id>     - Get specific news")
    print("  GET /api/news/latest   - Latest news")
    print("  GET /api/news/today    - Today's news")
    print("  GET /api/sources       - List sources")
    print("  GET /api/stats         - Statistics")
    print("  GET /api/search?q=...  - Search news")
    print("\n✨ Press CTRL+C to stop")

    app.run(debug=True, host="0.0.0.0", port=5000)
