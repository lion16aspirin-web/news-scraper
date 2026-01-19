#!/usr/bin/env python
"""
Скрипт для налаштування бази даних
Створює таблиці та перевіряє підключення
"""
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from news_scraper.pipelines import Base

load_dotenv()


def setup_database():
    """Створення таблиць в базі даних"""

    db_type = os.getenv("DB_TYPE", "postgresql")
    db_host = os.getenv("DB_HOST", "localhost")
    db_port = os.getenv("DB_PORT", "5432")
    db_name = os.getenv("DB_NAME", "news_db")
    db_user = os.getenv("DB_USER")
    db_password = os.getenv("DB_PASSWORD")

    # Перевірка наявності credentials
    if not db_user or not db_password:
        print("❌ Помилка: DB_USER та DB_PASSWORD повинні бути вказані в .env файлі")
        return False

    # Створення connection string
    if db_type == "postgresql":
        connection_string = f"postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
    elif db_type == "mysql":
        connection_string = f"mysql+mysqlconnector://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
    else:
        print(f"❌ Непідтримуваний тип бази даних: {db_type}")
        return False

    try:
        # Створення engine
        print(f"📡 Підключення до {db_type} database...")
        engine = create_engine(connection_string, echo=False)

        # Створення всіх таблиць
        print("🔨 Створення таблиць...")
        Base.metadata.create_all(engine)

        # Перевірка підключення
        with engine.connect() as connection:
            print("✅ База даних налаштована успішно!")
            print(f"   Тип: {db_type}")
            print(f"   Хост: {db_host}:{db_port}")
            print(f"   База даних: {db_name}")

        engine.dispose()
        return True

    except Exception as e:
        print(f"❌ Помилка налаштування бази даних: {e}")
        return False


if __name__ == "__main__":
    print("=" * 50)
    print("News Scraper - Налаштування бази даних")
    print("=" * 50)
    setup_database()
