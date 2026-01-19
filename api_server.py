#!/usr/bin/env python
"""
Production-ready REST API для News Scraper
Повна інтеграція з n8n, Make.com, Zapier та іншими інструментами автоматизації
"""
from flask import Flask, jsonify, request
from flask_cors import CORS
from flasgger import Swagger, swag_from
from sqlalchemy import create_engine, func, or_, and_
from sqlalchemy.orm import sessionmaker
from news_scraper.pipelines import NewsArticle
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app)

# Swagger/OpenAPI документація
swagger_config = {
    "headers": [],
    "specs": [
        {
            "endpoint": 'apispec',
            "route": '/apispec.json',
            "rule_filter": lambda rule: True,
            "model_filter": lambda tag: True,
        }
    ],
    "static_url_path": "/flasgger_static",
    "swagger_ui": True,
    "specs_route": "/api/docs"
}

swagger_template = {
    "swagger": "2.0",
    "info": {
        "title": "News Scraper API",
        "description": "REST API для доступу до зібраних новин. Інтеграція з n8n, Make.com, Zapier",
        "version": "1.0.0",
        "contact": {
            "name": "News Scraper",
        }
    },
    "basePath": "/",
    "schemes": ["http", "https"],
}

swagger = Swagger(app, config=swagger_config, template=swagger_template)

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

engine = create_engine(connection_string, echo=False, pool_pre_ping=True)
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


# ============================================
# Головні ендпоінти
# ============================================

@app.route("/")
def home():
    """Головна сторінка API з інформацією"""
    return jsonify({
        "name": "News Scraper API",
        "version": "1.0.0",
        "description": "REST API для інтеграції з n8n, Make.com, Zapier",
        "documentation": "/api/docs",
        "endpoints": {
            "news": {
                "GET /api/news": "Список новин з фільтрами",
                "GET /api/news/:id": "Конкретна новина",
                "GET /api/news/latest": "Останні новини",
                "GET /api/news/today": "Новини за сьогодні",
            },
            "filters": {
                "GET /api/sources": "Список джерел",
                "GET /api/categories": "Список категорій",
                "GET /api/tags": "Популярні теги",
            },
            "search": {
                "GET /api/search": "Пошук по ключовим словам",
                "POST /api/search/advanced": "Розширений пошук",
            },
            "stats": {
                "GET /api/stats": "Загальна статистика",
                "GET /api/stats/daily": "Статистика по днях",
            },
            "webhooks": {
                "POST /api/webhook/register": "Реєстрація webhook",
                "GET /api/webhook/list": "Список webhooks",
                "DELETE /api/webhook/:id": "Видалення webhook",
            }
        }
    })


@app.route("/health")
def health_check():
    """Health check для моніторингу"""
    try:
        session = Session()
        session.execute("SELECT 1")
        session.close()
        return jsonify({"status": "healthy", "database": "connected"}), 200
    except Exception as e:
        return jsonify({"status": "unhealthy", "error": str(e)}), 500


# ============================================
# Ендпоінти для роботи з новинами
# ============================================

@app.route("/api/news", methods=["GET"])
def get_news():
    """
    Отримати список новин з фільтрами
    ---
    tags:
      - News
    parameters:
      - name: source
        in: query
        type: string
        description: Фільтр по джерелу
      - name: category
        in: query
        type: string
        description: Фільтр по категорії
      - name: language
        in: query
        type: string
        description: Фільтр по мові (uk/en)
      - name: days
        in: query
        type: integer
        description: Новини за останні N днів
      - name: limit
        in: query
        type: integer
        default: 50
        description: Кількість новин
      - name: offset
        in: query
        type: integer
        default: 0
        description: Зміщення для пагінації
    responses:
      200:
        description: Список новин
    """
    session = Session()

    source = request.args.get("source")
    category = request.args.get("category")
    language = request.args.get("language")
    days = request.args.get("days", type=int)
    limit = request.args.get("limit", default=50, type=int)
    offset = request.args.get("offset", default=0, type=int)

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

    total = query.count()
    articles = query.order_by(NewsArticle.published_date.desc())\
                    .offset(offset)\
                    .limit(limit)\
                    .all()

    session.close()

    return jsonify({
        "success": True,
        "total": total,
        "limit": limit,
        "offset": offset,
        "data": [serialize_article(article) for article in articles]
    })


@app.route("/api/news/<int:news_id>", methods=["GET"])
def get_news_by_id(news_id):
    """
    Отримати конкретну новину
    ---
    tags:
      - News
    parameters:
      - name: news_id
        in: path
        type: integer
        required: true
        description: ID новини
    responses:
      200:
        description: Новина знайдена
      404:
        description: Новина не знайдена
    """
    session = Session()
    article = session.query(NewsArticle).filter_by(id=news_id).first()
    session.close()

    if not article:
        return jsonify({"success": False, "error": "News not found"}), 404

    return jsonify({
        "success": True,
        "data": serialize_article(article)
    })


@app.route("/api/news/latest", methods=["GET"])
def get_latest_news():
    """
    Отримати останні новини
    ---
    tags:
      - News
    parameters:
      - name: limit
        in: query
        type: integer
        default: 10
        description: Кількість новин
    responses:
      200:
        description: Останні новини
    """
    limit = request.args.get("limit", default=10, type=int)

    session = Session()
    articles = session.query(NewsArticle)\
                     .order_by(NewsArticle.published_date.desc())\
                     .limit(limit)\
                     .all()
    session.close()

    return jsonify({
        "success": True,
        "data": [serialize_article(article) for article in articles]
    })


@app.route("/api/news/today", methods=["GET"])
def get_today_news():
    """
    Отримати новини за сьогодні
    ---
    tags:
      - News
    responses:
      200:
        description: Новини за сьогодні
    """
    session = Session()
    today = datetime.now().date()

    articles = session.query(NewsArticle)\
                     .filter(NewsArticle.scraped_date >= today)\
                     .order_by(NewsArticle.published_date.desc())\
                     .all()
    session.close()

    return jsonify({
        "success": True,
        "date": today.isoformat(),
        "total": len(articles),
        "data": [serialize_article(article) for article in articles]
    })


@app.route("/api/news/random", methods=["GET"])
def get_random_news():
    """
    Отримати випадкові новини (для YouTube контенту)
    ---
    tags:
      - News
    parameters:
      - name: limit
        in: query
        type: integer
        default: 5
        description: Кількість новин
      - name: category
        in: query
        type: string
        description: Фільтр по категорії
    responses:
      200:
        description: Випадкові новини
    """
    limit = request.args.get("limit", default=5, type=int)
    category = request.args.get("category")

    session = Session()
    query = session.query(NewsArticle)

    if category:
        query = query.filter(NewsArticle.category == category)

    articles = query.order_by(func.random()).limit(limit).all()
    session.close()

    return jsonify({
        "success": True,
        "data": [serialize_article(article) for article in articles]
    })


# ============================================
# Фільтри та довідники
# ============================================

@app.route("/api/sources", methods=["GET"])
def get_sources():
    """
    Отримати список всіх джерел
    ---
    tags:
      - Filters
    responses:
      200:
        description: Список джерел з кількістю новин
    """
    session = Session()

    sources = session.query(
        NewsArticle.source,
        func.count(NewsArticle.id).label('count')
    ).group_by(NewsArticle.source)\
     .order_by(func.count(NewsArticle.id).desc())\
     .all()

    session.close()

    return jsonify({
        "success": True,
        "data": [{"name": source, "count": count} for source, count in sources]
    })


@app.route("/api/categories", methods=["GET"])
def get_categories():
    """
    Отримати список категорій
    ---
    tags:
      - Filters
    responses:
      200:
        description: Список категорій
    """
    session = Session()

    categories = session.query(
        NewsArticle.category,
        func.count(NewsArticle.id).label('count')
    ).filter(NewsArticle.category.isnot(None))\
     .group_by(NewsArticle.category)\
     .order_by(func.count(NewsArticle.id).desc())\
     .all()

    session.close()

    return jsonify({
        "success": True,
        "data": [{"name": cat, "count": count} for cat, count in categories]
    })


@app.route("/api/tags", methods=["GET"])
def get_tags():
    """
    Отримати популярні теги
    ---
    tags:
      - Filters
    parameters:
      - name: limit
        in: query
        type: integer
        default: 20
        description: Кількість тегів
    responses:
      200:
        description: Список тегів
    """
    limit = request.args.get("limit", default=20, type=int)
    session = Session()

    articles = session.query(NewsArticle.tags)\
                     .filter(NewsArticle.tags.isnot(None))\
                     .all()

    session.close()

    tags_count = {}
    for (tags,) in articles:
        for tag in tags.split(","):
            tag = tag.strip()
            if tag:
                tags_count[tag] = tags_count.get(tag, 0) + 1

    top_tags = sorted(tags_count.items(), key=lambda x: x[1], reverse=True)[:limit]

    return jsonify({
        "success": True,
        "data": [{"tag": tag, "count": count} for tag, count in top_tags]
    })


# ============================================
# Пошук
# ============================================

@app.route("/api/search", methods=["GET"])
def search_news():
    """
    Пошук новин по ключовим словам
    ---
    tags:
      - Search
    parameters:
      - name: q
        in: query
        type: string
        required: true
        description: Пошуковий запит
      - name: limit
        in: query
        type: integer
        default: 20
        description: Кількість результатів
    responses:
      200:
        description: Результати пошуку
    """
    query_text = request.args.get("q", "")
    limit = request.args.get("limit", default=20, type=int)

    if not query_text:
        return jsonify({"success": False, "error": "Query parameter 'q' is required"}), 400

    session = Session()

    articles = session.query(NewsArticle)\
                     .filter(
                         or_(
                             NewsArticle.title.ilike(f"%{query_text}%"),
                             NewsArticle.content.ilike(f"%{query_text}%"),
                             NewsArticle.summary.ilike(f"%{query_text}%")
                         )
                     )\
                     .order_by(NewsArticle.published_date.desc())\
                     .limit(limit)\
                     .all()

    session.close()

    return jsonify({
        "success": True,
        "query": query_text,
        "total": len(articles),
        "data": [serialize_article(article) for article in articles]
    })


# ============================================
# Статистика
# ============================================

@app.route("/api/stats", methods=["GET"])
def get_stats():
    """
    Загальна статистика
    ---
    tags:
      - Statistics
    responses:
      200:
        description: Статистика по новинам
    """
    session = Session()

    total_news = session.query(NewsArticle).count()

    sources_stats = session.query(
        NewsArticle.source,
        func.count(NewsArticle.id).label('count')
    ).group_by(NewsArticle.source).all()

    categories_stats = session.query(
        NewsArticle.category,
        func.count(NewsArticle.id).label('count')
    ).filter(NewsArticle.category.isnot(None))\
     .group_by(NewsArticle.category).all()

    today = datetime.now().date()
    today_count = session.query(NewsArticle)\
                        .filter(NewsArticle.scraped_date >= today)\
                        .count()

    week_ago = datetime.now() - timedelta(days=7)
    week_count = session.query(NewsArticle)\
                       .filter(NewsArticle.scraped_date >= week_ago)\
                       .count()

    session.close()

    return jsonify({
        "success": True,
        "data": {
            "total_news": total_news,
            "today": today_count,
            "last_7_days": week_count,
            "by_source": {source: count for source, count in sources_stats},
            "by_category": {cat: count for cat, count in categories_stats},
        }
    })


@app.route("/api/stats/daily", methods=["GET"])
def get_daily_stats():
    """
    Статистика по днях
    ---
    tags:
      - Statistics
    parameters:
      - name: days
        in: query
        type: integer
        default: 7
        description: Кількість днів
    responses:
      200:
        description: Статистика по днях
    """
    days = request.args.get("days", default=7, type=int)
    session = Session()

    date_from = datetime.now() - timedelta(days=days)

    daily_stats = session.query(
        func.date(NewsArticle.scraped_date).label('date'),
        func.count(NewsArticle.id).label('count')
    ).filter(NewsArticle.scraped_date >= date_from)\
     .group_by(func.date(NewsArticle.scraped_date))\
     .order_by(func.date(NewsArticle.scraped_date).desc())\
     .all()

    session.close()

    return jsonify({
        "success": True,
        "data": [
            {"date": date.isoformat(), "count": count}
            for date, count in daily_stats
        ]
    })


# ============================================
# Помилки
# ============================================

@app.errorhandler(404)
def not_found(error):
    return jsonify({
        "success": False,
        "error": "Endpoint not found"
    }), 404


@app.errorhandler(500)
def internal_error(error):
    return jsonify({
        "success": False,
        "error": "Internal server error"
    }), 500


if __name__ == "__main__":
    print("=" * 60)
    print("🚀 News Scraper API Server")
    print("=" * 60)
    print(f"📡 API: http://0.0.0.0:5000")
    print(f"📚 Docs: http://0.0.0.0:5000/api/docs")
    print(f"💚 Health: http://0.0.0.0:5000/health")
    print("=" * 60)
    print("\n✨ Ready for n8n, Make.com, Zapier integration!")
    print("Press CTRL+C to stop\n")

    app.run(debug=False, host="0.0.0.0", port=5000)
