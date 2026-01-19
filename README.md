# 📰 News Scraper - Автоматичний збір новин

Потужний інструмент для щоденного збору новин з великої кількості джерел для вашого YouTube каналу з нейро-новинами.

## 🚀 Можливості

- ✅ Збір новин з **9+ джерел**:
  - 🇺🇦 Українські ЗМІ: Українська Правда, Liga.net, 24 Канал
  - 🌍 Світові медіа: BBC News, Reuters, Associated Press
  - 💻 Технологічні: TechCrunch, Wired
  - 📡 Підтримка будь-яких RSS feeds

- ✅ Збереження в **PostgreSQL або MySQL**
- ✅ Автоматизація через **GitHub Actions** (щоденний запуск)
- ✅ Фільтрація дублікатів
- ✅ Структуровані дані (заголовок, контент, зображення, автор, дата, теги)

## 📦 Встановлення

### 1. Клонування репозиторію

```bash
git clone <your-repo-url>
cd news_scraper
```

### 2. Встановлення залежностей

```bash
pip install -r requirements.txt
```

### 3. Налаштування бази даних

Створіть файл `.env` на основі `.env.example`:

```bash
cp .env.example .env
```

Відредагуйте `.env` файл:

```env
# Database Configuration
DB_TYPE=postgresql  # або mysql
DB_HOST=localhost
DB_PORT=5432        # 5432 для PostgreSQL, 3306 для MySQL
DB_NAME=news_db
DB_USER=your_username
DB_PASSWORD=your_password
```

### 4. Створення таблиць в БД

```bash
python setup_database.py
```

## 🎯 Використання

### Запуск всіх спайдерів

```bash
python run_scraper.py --spiders all
```

### Запуск конкретних спайдерів

```bash
# Тільки українські джерела
python run_scraper.py --spiders ukr_pravda liga_news channel24

# Тільки світові джерела
python run_scraper.py --spiders bbc_news reuters ap_news

# Тільки технологічні джерела
python run_scraper.py --spiders techcrunch wired

# Тільки RSS feeds
python run_scraper.py --spiders rss_feed
```

### Експорт в JSON або CSV

```bash
# Експорт в JSON
python run_scraper.py --spiders all --output data/news.json

# Експорт в CSV
python run_scraper.py --spiders all --output data/news.csv
```

### Запуск окремого спайдера через Scrapy CLI

```bash
cd news_scraper
scrapy crawl ukr_pravda
scrapy crawl bbc_news
scrapy crawl rss_feed
```

## 🤖 Автоматизація через GitHub Actions

### Налаштування GitHub Secrets

Перейдіть в Settings → Secrets and variables → Actions і додайте:

- `DB_TYPE` - тип БД (postgresql або mysql)
- `DB_HOST` - адреса БД
- `DB_PORT` - порт БД
- `DB_NAME` - назва БД
- `DB_USER` - користувач БД
- `DB_PASSWORD` - пароль БД

### Розклад запуску

GitHub Actions налаштовано на запуск **щодня о 6:00 UTC (8:00 за київським часом)**.

Ви також можете запустити вручну:
1. Перейдіть в Actions
2. Виберіть "Daily News Scraper"
3. Натисніть "Run workflow"

## 📊 Структура даних

Кожна новина зберігається з наступними полями:

```python
{
    "title": "Заголовок новини",
    "url": "https://...",
    "source": "BBC News",
    "category": "Technology",
    "content": "Повний текст новини...",
    "summary": "Короткий опис...",
    "image_url": "https://...",
    "author": "Ім'я автора",
    "published_date": "2024-01-22T14:30:00+00:00",
    "scraped_date": "2024-01-22T15:00:00+00:00",
    "tags": ["AI", "Technology"],
    "language": "uk" або "en"
}
```

## 📁 Структура проекту

```
news_scraper/
├── .github/
│   └── workflows/
│       └── daily-scraper.yml    # GitHub Actions workflow
├── news_scraper/
│   ├── spiders/                 # Спайдери для різних джерел
│   │   ├── ukr_pravda.py       # Українська Правда
│   │   ├── liga_news.py        # Liga.net
│   │   ├── channel24.py        # 24 Канал
│   │   ├── bbc_news.py         # BBC News
│   │   ├── reuters.py          # Reuters
│   │   ├── associated_press.py # Associated Press
│   │   ├── techcrunch.py       # TechCrunch
│   │   ├── wired.py            # Wired
│   │   └── rss_spider.py       # Універсальний RSS парсер
│   ├── items.py                 # Структура даних
│   ├── pipelines.py             # Обробка та збереження
│   ├── settings.py              # Налаштування Scrapy
│   └── middlewares.py           # Middleware
├── run_scraper.py               # Скрипт запуску
├── setup_database.py            # Налаштування БД
├── requirements.txt             # Залежності
├── .env.example                 # Приклад конфігурації
└── README.md                    # Документація
```

## 🔧 Додавання нових джерел

### Додавання звичайного веб-сайту

Створіть новий файл в `news_scraper/spiders/`:

```python
import scrapy
from news_scraper.items import NewsItem

class MyNewsSpider(scrapy.Spider):
    name = "my_news"
    start_urls = ["https://example.com/news"]

    def parse(self, response):
        # Ваш код парсингу
        pass
```

### Додавання RSS feed

Відредагуйте `news_scraper/spiders/rss_spider.py` і додайте URL в список `RSS_FEEDS`:

```python
RSS_FEEDS = [
    # ... існуючі feeds
    "https://your-rss-feed-url.com/rss",
]
```

## 🛠️ Налаштування

### Зміна частоти збору

Відредагуйте `.github/workflows/daily-scraper.yml`:

```yaml
schedule:
  - cron: '0 6 * * *'  # Змініть на потрібний час
```

Формат cron: `хвилина година день місяць день_тижня`

Приклади:
- `0 */6 * * *` - кожні 6 годин
- `0 9,18 * * *` - о 9:00 та 18:00
- `0 8 * * 1-5` - о 8:00 в робочі дні

### Налаштування затримки між запитами

Відредагуйте `.env`:

```env
DOWNLOAD_DELAY=2          # Секунди між запитами
CONCURRENT_REQUESTS=16    # Кількість паралельних запитів
```

## 📝 SQL Запити

### Отримати всі новини за сьогодні

```sql
SELECT * FROM news_articles
WHERE DATE(scraped_date) = CURRENT_DATE
ORDER BY published_date DESC;
```

### Отримати новини по джерелу

```sql
SELECT * FROM news_articles
WHERE source = 'BBC News'
ORDER BY published_date DESC
LIMIT 10;
```

### Отримати новини по категорії

```sql
SELECT * FROM news_articles
WHERE category = 'Technology'
ORDER BY published_date DESC;
```

### Статистика по джерелах

```sql
SELECT source, COUNT(*) as count
FROM news_articles
GROUP BY source
ORDER BY count DESC;
```

## 🐛 Troubleshooting

### Помилка підключення до БД

Перевірте:
1. Чи запущена база даних
2. Правильність credentials в `.env`
3. Чи доступний хост та порт

### Спайдер не знаходить новини

Деякі сайти можуть змінювати структуру HTML. Перевірте селектори в коді спайдера.

### GitHub Actions не запускається

Перевірте:
1. Чи додані всі Secrets в налаштуваннях репозиторію
2. Чи є доступ до БД з GitHub Actions (можливо потрібен whitelist IP)

## 📄 Ліцензія

MIT License - використовуйте вільно для вашого YouTube каналу!

## 🤝 Підтримка

Створено для автоматизації збору новин для YouTube каналу з нейро-новинами.

Для питань та пропозицій створюйте Issues в GitHub.
