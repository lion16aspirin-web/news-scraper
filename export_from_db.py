#!/usr/bin/env python
"""
Скрипт для експорту новин з бази даних в JSON або CSV
"""
import argparse
import json
import csv
import os
from datetime import datetime, timedelta
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from news_scraper.pipelines import NewsArticle

load_dotenv()


def export_to_json(articles, filename):
    """Експорт в JSON"""
    data = []
    for article in articles:
        data.append({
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
            "tags": article.tags,
            "language": article.language,
        })

    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"✅ Експортовано {len(data)} новин в {filename}")


def export_to_csv(articles, filename):
    """Експорт в CSV"""
    if not articles:
        print("⚠️ Немає новин для експорту")
        return

    fieldnames = [
        "id", "title", "url", "source", "category", "content",
        "summary", "image_url", "author", "published_date",
        "scraped_date", "tags", "language"
    ]

    with open(filename, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for article in articles:
            writer.writerow({
                "id": article.id,
                "title": article.title,
                "url": article.url,
                "source": article.source,
                "category": article.category,
                "content": article.content,
                "summary": article.summary,
                "image_url": article.image_url,
                "author": article.author,
                "published_date": article.published_date.isoformat() if article.published_date else "",
                "scraped_date": article.scraped_date.isoformat() if article.scraped_date else "",
                "tags": article.tags or "",
                "language": article.language,
            })

    print(f"✅ Експортовано {len(articles)} новин в {filename}")


def main():
    parser = argparse.ArgumentParser(description="Експорт новин з бази даних")
    parser.add_argument(
        "--format",
        choices=["json", "csv"],
        default="json",
        help="Формат експорту (default: json)",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="data/exported_news",
        help="Назва вихідного файлу без розширення (default: data/exported_news)",
    )
    parser.add_argument(
        "--source",
        type=str,
        help="Фільтр по джерелу (наприклад: 'BBC News')",
    )
    parser.add_argument(
        "--category",
        type=str,
        help="Фільтр по категорії (наприклад: 'Technology')",
    )
    parser.add_argument(
        "--days",
        type=int,
        help="Експорт новин за останні N днів",
    )
    parser.add_argument(
        "--limit",
        type=int,
        help="Максимальна кількість новин",
    )

    args = parser.parse_args()

    # Підключення до БД
    db_type = os.getenv("DB_TYPE", "postgresql")
    db_host = os.getenv("DB_HOST", "localhost")
    db_port = os.getenv("DB_PORT", "5432")
    db_name = os.getenv("DB_NAME", "news_db")
    db_user = os.getenv("DB_USER")
    db_password = os.getenv("DB_PASSWORD")

    if not db_user or not db_password:
        print("❌ Помилка: DB_USER та DB_PASSWORD повинні бути вказані в .env файлі")
        return

    if db_type == "postgresql":
        connection_string = f"postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
    elif db_type == "mysql":
        connection_string = f"mysql+mysqlconnector://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
    else:
        print(f"❌ Непідтримуваний тип БД: {db_type}")
        return

    try:
        engine = create_engine(connection_string, echo=False)
        Session = sessionmaker(bind=engine)
        session = Session()

        # Побудова запиту
        query = session.query(NewsArticle)

        # Застосування фільтрів
        if args.source:
            query = query.filter(NewsArticle.source == args.source)

        if args.category:
            query = query.filter(NewsArticle.category == args.category)

        if args.days:
            date_from = datetime.now() - timedelta(days=args.days)
            query = query.filter(NewsArticle.scraped_date >= date_from)

        # Сортування та ліміт
        query = query.order_by(NewsArticle.published_date.desc())

        if args.limit:
            query = query.limit(args.limit)

        # Виконання запиту
        articles = query.all()

        if not articles:
            print("⚠️ Новини не знайдені з заданими параметрами")
            session.close()
            return

        # Створення директорії якщо не існує
        output_dir = os.path.dirname(args.output)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir)

        # Експорт
        filename = f"{args.output}.{args.format}"

        if args.format == "json":
            export_to_json(articles, filename)
        else:
            export_to_csv(articles, filename)

        session.close()
        engine.dispose()

        # Статистика
        print("\n📊 Статистика експорту:")
        print(f"   Всього новин: {len(articles)}")
        if articles:
            sources = {}
            for article in articles:
                sources[article.source] = sources.get(article.source, 0) + 1
            print("   По джерелах:")
            for source, count in sorted(sources.items(), key=lambda x: x[1], reverse=True):
                print(f"     - {source}: {count}")

    except Exception as e:
        print(f"❌ Помилка: {e}")


if __name__ == "__main__":
    main()
