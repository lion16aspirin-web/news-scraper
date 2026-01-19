# 🚀 Швидкий старт

## 5 хвилин до першого збору новин

### 1. Встановлення (30 сек)

```bash
# Клонуйте проект
cd news_scraper

# Встановіть залежності
pip install -r requirements.txt
```

### 2. Налаштування БД (1 хв)

#### Варіант А: PostgreSQL (рекомендовано)

```bash
# Встановіть PostgreSQL якщо ще не встановлено
# macOS: brew install postgresql
# Ubuntu: sudo apt-get install postgresql

# Створіть базу даних
createdb news_db

# або через psql:
psql -U postgres
CREATE DATABASE news_db;
\q
```

#### Варіант Б: MySQL

```bash
# Встановіть MySQL якщо ще не встановлено
# macOS: brew install mysql
# Ubuntu: sudo apt-get install mysql-server

# Створіть базу даних
mysql -u root -p
CREATE DATABASE news_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
exit;
```

### 3. Конфігурація (1 хв)

```bash
# Скопіюйте приклад конфігурації
cp .env.example .env

# Відредагуйте .env (nano або будь-який текстовий редактор)
nano .env
```

Приклад для PostgreSQL:
```env
DB_TYPE=postgresql
DB_HOST=localhost
DB_PORT=5432
DB_NAME=news_db
DB_USER=postgres
DB_PASSWORD=your_password
```

Приклад для MySQL:
```env
DB_TYPE=mysql
DB_HOST=localhost
DB_PORT=3306
DB_NAME=news_db
DB_USER=root
DB_PASSWORD=your_password
```

### 4. Ініціалізація БД (30 сек)

```bash
python setup_database.py
```

Ви побачите:
```
==================================================
News Scraper - Налаштування бази даних
==================================================
📡 Підключення до postgresql database...
🔨 Створення таблиць...
✅ База даних налаштована успішно!
```

### 5. Перший запуск! (2-5 хв)

```bash
# Швидкий тест - тільки RSS feeds (найшвидший)
python run_scraper.py --spiders rss_feed

# Або запустіть всі спайдери
python run_scraper.py --spiders all
```

## 🎯 Приклади використання

### Експорт в JSON

```bash
# Всі новини в JSON
python run_scraper.py --spiders all --output data/today_news.json

# Тільки українські джерела
python run_scraper.py --spiders ukr_pravda liga_news channel24 --output data/ua_news.json
```

### Експорт в CSV для Excel

```bash
python run_scraper.py --spiders all --output data/news.csv
```

### Експорт з бази даних

```bash
# Експорт всіх новин
python export_from_db.py --format json --output data/all_news

# Новини за останній тиждень
python export_from_db.py --format json --days 7 --output data/week_news

# Новини з конкретного джерела
python export_from_db.py --format json --source "BBC News" --output data/bbc_news

# Топ 100 новин
python export_from_db.py --format csv --limit 100 --output data/top100
```

## 📊 Перегляд даних

### SQL запити

```bash
# Підключіться до PostgreSQL
psql -U postgres news_db

# Або до MySQL
mysql -u root -p news_db
```

```sql
-- Кількість новин
SELECT COUNT(*) FROM news_articles;

-- Останні 10 новин
SELECT title, source, published_date
FROM news_articles
ORDER BY published_date DESC
LIMIT 10;

-- Статистика по джерелах
SELECT source, COUNT(*) as count
FROM news_articles
GROUP BY source
ORDER BY count DESC;

-- Новини за сьогодні
SELECT title, source, published_date
FROM news_articles
WHERE DATE(scraped_date) = CURRENT_DATE
ORDER BY published_date DESC;
```

## 🤖 Налаштування GitHub Actions

### 1. Створіть репозиторій на GitHub

```bash
git init
git add .
git commit -m "Initial commit: News Scraper"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/news-scraper.git
git push -u origin main
```

### 2. Додайте Secrets

Перейдіть в **Settings → Secrets and variables → Actions** і додайте:

- `DB_TYPE` → `postgresql` (або `mysql`)
- `DB_HOST` → адреса вашої БД (наприклад IP сервера або хмарної БД)
- `DB_PORT` → `5432` (або `3306` для MySQL)
- `DB_NAME` → `news_db`
- `DB_USER` → ваш користувач БД
- `DB_PASSWORD` → ваш пароль

> **Важливо:** Для GitHub Actions потрібна БД доступна з інтернету (не localhost)

### 3. Запустіть workflow

GitHub Actions автоматично запуститься **щодня о 6:00 UTC**.

Або запустіть вручну:
1. Перейдіть в **Actions**
2. Виберіть **"Daily News Scraper"**
3. Натисніть **"Run workflow"**

## 💡 Поради

### Збільшення швидкості

Відредагуйте `.env`:
```env
CONCURRENT_REQUESTS=32  # Більше паралельних запитів (default: 16)
DOWNLOAD_DELAY=1        # Менша затримка (default: 2)
```

### Додавання власних RSS feeds

Відредагуйте `news_scraper/spiders/rss_spider.py`:

```python
RSS_FEEDS = [
    # Додайте свої RSS feeds тут
    "https://your-site.com/rss",
    "https://another-site.com/feed",
]
```

### Інтеграція з вашим YouTube проектом

```python
# Приклад: отримання новин для відео
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from news_scraper.pipelines import NewsArticle
from datetime import datetime, timedelta

# Підключення
engine = create_engine("postgresql://user:pass@localhost/news_db")
Session = sessionmaker(bind=engine)
session = Session()

# Отримати топ новини за сьогодні
today = datetime.now().date()
news = session.query(NewsArticle)\
    .filter(NewsArticle.scraped_date >= today)\
    .order_by(NewsArticle.published_date.desc())\
    .limit(10)\
    .all()

for article in news:
    print(f"📰 {article.title}")
    print(f"🔗 {article.url}")
    print(f"📅 {article.published_date}")
    print()
```

## ❓ FAQ

**Q: Скільки новин збирається за день?**
A: Залежить від джерел. В середньому 100-500 новин/день з усіх джерел.

**Q: Чи можна додати інші джерела?**
A: Так! Додайте новий спайдер або RSS feed.

**Q: Як часто запускати збір?**
A: Рекомендовано 1-2 рази на день. Налаштовується через GitHub Actions cron.

**Q: Чи потрібен сервер?**
A: Ні, якщо використовуєте GitHub Actions. Або можна запускати локально/на VPS.

**Q: Скільки місця займає БД?**
A: Приблизно 1-2 MB на 100 новин (з текстом). За місяць ~30-60 MB.

## 🆘 Допомога

Якщо щось не працює:

1. Перевірте `.env` файл
2. Перевірте підключення до БД: `python setup_database.py`
3. Перевірте логи: додайте `--verbose` до команди
4. Створіть Issue на GitHub

Успішного збору новин! 🎉
