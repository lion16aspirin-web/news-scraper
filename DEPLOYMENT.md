# 🚀 Деплой на Vercel + Neon PostgreSQL

Інструкція по розгортанню News Scraper Dashboard в продакшн.

---

## 📋 Що потрібно

1. **GitHub акаунт** - для розміщення коду
2. **Vercel акаунт** - для хостингу (безкоштовно на vercel.com)
3. **Neon акаунт** - для PostgreSQL БД (безкоштовно на neon.tech)

---

## 🔧 Крок 1: Підготовка Neon PostgreSQL

### 1.1 Створити БД на Neon

1. Перейти на https://neon.tech
2. Зареєструватися / Увійти
3. Створити новий проект:
   - Назва: `news-scraper`
   - Регіон: `US East (Ohio)` або найближчий
4. Скопіювати **Connection String**:
   ```
   postgresql://username:password@ep-xxx.us-east-2.aws.neon.tech/neondb
   ```

### 1.2 Створити таблиці

Виконати SQL в Neon SQL Editor:

```sql
CREATE TABLE news_articles (
    id SERIAL PRIMARY KEY,
    title TEXT NOT NULL,
    url TEXT UNIQUE NOT NULL,
    content TEXT,
    summary TEXT,
    source VARCHAR(100),
    category VARCHAR(100),
    author VARCHAR(200),
    published_date TIMESTAMP,
    scraped_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    image_url TEXT,
    language VARCHAR(10) DEFAULT 'uk'
);

CREATE INDEX idx_source ON news_articles(source);
CREATE INDEX idx_published_date ON news_articles(published_date);
CREATE INDEX idx_scraped_date ON news_articles(scraped_date);
```

---

## 📦 Крок 2: Підготовка GitHub

### 2.1 Ініціалізація Git (якщо ще не зроблено)

```bash
cd news_scraper
git init
git add .
git commit -m "Initial commit: News Scraper Dashboard"
```

### 2.2 Створити репозиторій на GitHub

1. Перейти на https://github.com/new
2. Назва: `news-scraper`
3. Visibility: `Public` або `Private`
4. **НЕ** створювати README, .gitignore (вони вже є)

### 2.3 Push на GitHub

```bash
git remote add origin https://github.com/YOUR_USERNAME/news-scraper.git
git branch -M main
git push -u origin main
```

---

## 🚀 Крок 3: Деплой на Vercel

### 3.1 Підключити GitHub до Vercel

1. Перейти на https://vercel.com
2. Зареєструватися через GitHub
3. "New Project" → Імпортувати репозиторій `news-scraper`

### 3.2 Налаштувати Environment Variables

В налаштуваннях проекту додати змінні:

```env
DATABASE_URL=postgresql://username:password@ep-xxx.neon.tech/neondb
FLASK_ENV=production
```

Взяти `DATABASE_URL` з Neon (крок 1.1)

### 3.3 Deploy

1. Клік "Deploy"
2. Зачекати ~2 хвилини
3. Готово! 🎉

**Ваш сайт:** `https://your-project.vercel.app`

---

## ✅ Крок 4: Перевірка

### Тестування endpoints

```bash
# Health check
curl https://your-project.vercel.app/health

# Статистика
curl https://your-project.vercel.app/api/stats

# Джерела
curl https://your-project.vercel.app/api/sources
```

### Відкрити в браузері

```
https://your-project.vercel.app
```

---

## 🔄 Автоматичний деплой

Після налаштування кожен `git push` автоматично деплоїть нову версію:

```bash
git add .
git commit -m "Update feature X"
git push
```

Vercel автоматично:
- ✅ Збудує проект
- ✅ Задеплоїть
- ✅ Створить preview URL
- ✅ Опублікує на production

---

## 🎯 Налаштування custom домену (опційно)

1. Vercel Dashboard → Settings → Domains
2. Додати свій домен: `news.yourdomain.com`
3. Налаштувати DNS (Vercel покаже інструкції)
4. SSL сертифікат створюється автоматично

---

## 📊 Моніторинг

### Vercel Dashboard

- Логи: `https://vercel.com/your-project/logs`
- Аналітика: `https://vercel.com/your-project/analytics`
- Deployment history

### Neon Dashboard

- Metrics: CPU, Memory, Storage
- Query performance
- Connection pooling

---

## 💰 Вартість

**Безкоштовний plan:**
- Vercel: 100GB bandwidth/міс
- Neon: 512MB storage, 100 compute hours/міс

**Достатньо для:** 10,000+ відвідувачів/міс

---

## 🔧 Налаштування scraper (опційно)

Для автоматичного збору новин:

### Варіант 1: GitHub Actions

Створити `.github/workflows/scraper.yml`:

```yaml
name: Daily News Scraper
on:
  schedule:
    - cron: '0 8 * * *'  # Щодня о 8:00 UTC
  workflow_dispatch:

jobs:
  scrape:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      - run: pip install -r requirements.txt
      - run: python run_scraper.py --spiders all
        env:
          DATABASE_URL: ${{ secrets.DATABASE_URL }}
```

### Варіант 2: Vercel Cron Jobs (Pro plan)

У `vercel.json` додати:

```json
{
  "crons": [{
    "path": "/api/cron/scraper",
    "schedule": "0 8 * * *"
  }]
}
```

---

## ❓ Troubleshooting

### Build Failed

- Перевірити `requirements-production.txt`
- Подивитись логи в Vercel Dashboard

### Database Connection Error

- Перевірити `DATABASE_URL` в Environment Variables
- Переконатися що Neon БД активна

### 500 Internal Server Error

- Перевірити логи: Vercel Dashboard → Functions → Logs
- Можливо не створені таблиці в БД

---

## 📚 Корисні посилання

- Vercel Docs: https://vercel.com/docs
- Neon Docs: https://neon.tech/docs
- Flask на Vercel: https://vercel.com/guides/using-flask-with-vercel

---

**Готово!** 🎉 Ваш News Scraper Dashboard тепер в продакшн!
