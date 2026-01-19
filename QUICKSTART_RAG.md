# ⚡ Швидкий старт з RAG - 10 хвилин

Найшвидший спосіб почати використовувати векторну БД для вашого AI агента.

## 🎯 Мета

За 10 хвилин ви матимете:
- ✅ Робочу векторну БД з новинами
- ✅ RAG API для семантичного пошуку
- ✅ Готовність до інтеграції з n8n та AI

## 🚀 Покрокова інструкція

### Крок 1: Встановлення (2 хв)

```bash
cd news_scraper

# Встановити всі залежності
pip install -r requirements.txt
```

> ⏳ Це завантажить ~2GB даних (модель для embeddings)
> Зробіть собі каву ☕

### Крок 2: Налаштування (1 хв)

```bash
# Створіть .env файл
cp .env.example .env
```

Мінімальна конфігурація для RAG (відредагуйте `.env`):

```env
# PostgreSQL (опційно, але рекомендовано)
DB_TYPE=postgresql
DB_HOST=localhost
DB_PORT=5432
DB_NAME=news_db
DB_USER=postgres
DB_PASSWORD=your_password

# Векторна БД (головне!)
VECTOR_DB_TYPE=chromadb
CHROMA_PERSIST_DIR=./chroma_db

# Модель для embeddings (автоматично завантажиться)
EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-mpnet-base-v2
```

> 💡 ChromaDB працює локально, нічого встановлювати не треба!

### Крок 3: Створення PostgreSQL (1 хв, опційно)

Якщо маєте PostgreSQL:

```bash
# Створіть БД
createdb news_db

# Або через psql
psql -U postgres
CREATE DATABASE news_db;
\q

# Створіть таблиці
python setup_database.py
```

Якщо немає PostgreSQL - **пропустіть**, векторна БД працюватиме без нього!

### Крок 4: Збір перших новин (3-5 хв)

```bash
# Швидкий тест - тільки RSS (найшвидше)
python run_scraper.py --spiders rss_feed
```

Ви побачите:
```
2024-01-20 10:00:00 [scrapy.core.engine] INFO: Spider opened
2024-01-20 10:00:01 [news_scraper.vector_pipeline] INFO: Loading embedding model
2024-01-20 10:00:05 [news_scraper.vector_pipeline] INFO: Connected to ChromaDB
2024-01-20 10:00:10 [news_scraper.vector_pipeline] INFO: Saved to vector DB: OpenAI анонсувала...
...
```

> ⏱️ Перший запуск ~3-5 хв (завантажується модель для embeddings)
> Наступні запуски будуть швидші (<1 хв)

### Крок 5: Тестування (1 хв)

```bash
# Перевірте що все працює
python test_rag.py
```

Очікуваний результат:
```
🚀 News Scraper RAG - Система тестування

===========================================================
🧪 Тестування ChromaDB
===========================================================
📁 Directory: ./chroma_db
📚 Collection: news_collection
✅ ChromaDB працює!
📊 Документів у БД: 47

🔍 Тестування семантичного пошуку...
📝 Запит: 'новини про технології'
   ✓ Знайдено 3 результатів
   1. OpenAI випустила GPT-5 з покращеними можливостями...
   2. Apple презентувала нові iPhone з AI чіпом...
   3. Google анонсував Gemini 2.0...

✅ Всі тести пройдено!
```

### Крок 6: Запуск RAG API (1 хв)

```bash
# Запустіть RAG API сервер
python rag_api.py
```

API буде доступне на `http://localhost:5001`

### Крок 7: Перший RAG запит! 🎉

Відкрийте новий термінал:

```bash
curl -X POST http://localhost:5001/api/search \
  -H "Content-Type: application/json" \
  -d '{
    "query": "новини про штучний інтелект",
    "n_results": 3
  }'
```

Відповідь:
```json
{
  "success": true,
  "query": "новини про штучний інтелект",
  "results": [
    {
      "id": "abc123",
      "text": "OpenAI оголосила про випуск GPT-5...",
      "metadata": {
        "title": "OpenAI випустила GPT-5",
        "source": "TechCrunch",
        "url": "https://...",
        "published_date": "2024-01-20"
      },
      "score": 0.87
    }
  ],
  "count": 3
}
```

## ✅ Готово!

Тепер у вас є:
- ✅ Векторна БД з новинами
- ✅ Семантичний пошук через API
- ✅ Готовність до інтеграції з AI

## 🎯 Наступні кроки

### 1. Автоматизація збору

```bash
# Додайте в cron (Linux/Mac) для щоденного збору
crontab -e

# Додайте рядок (запуск щодня о 8:00)
0 8 * * * cd /path/to/news_scraper && python run_scraper.py --spiders all
```

Або використовуйте GitHub Actions (вже налаштовано!)

### 2. Інтеграція з n8n

1. Створіть HTTP Request node
2. URL: `http://localhost:5001/api/search`
3. Method: POST
4. Body:
```json
{
  "query": "{{$json.user_question}}",
  "n_results": 5
}
```

Детально → [RAG_GUIDE.md](RAG_GUIDE.md)

### 3. Використання з ChatGPT/Claude

```python
import requests
import openai

# 1. Знайти релевантні новини через RAG
response = requests.post(
    "http://localhost:5001/api/search",
    json={"query": "AI новини", "n_results": 5}
)

news_context = response.json()['results']

# 2. Створити контекст для ChatGPT
context = "\n\n".join([
    f"Джерело: {n['metadata']['source']}\n{n['text']}"
    for n in news_context
])

# 3. Запит до ChatGPT з контекстом
completion = openai.ChatCompletion.create(
    model="gpt-4",
    messages=[
        {"role": "system", "content": "Ти новинний AI асистент"},
        {"role": "user", "content": f"На основі цих новин:\n\n{context}\n\nВідповідь на питання: які найважливіші події у сфері AI?"}
    ]
)

print(completion.choices[0].message.content)
```

## 🆘 Troubleshooting

### Помилка: "No module named 'chromadb'"

```bash
pip install chromadb sentence-transformers
```

### Помилка: "Failed to load model"

Модель завантажується автоматично при першому запуску. Переконайтесь що є інтернет.

### Помилка: "Connection refused на 5001"

RAG API не запущений. Запустіть:
```bash
python rag_api.py
```

### База порожня після scraping

Перевірте логи scraper'а. Можливо треба:
1. Перевірити інтернет з'єднання
2. Спробувати інші спайдери
3. Перевірити чи `VECTOR_DB_TYPE=chromadb` в `.env`

## 💡 Корисні команди

```bash
# Перевірити скільки новин у векторній БД
python test_rag.py

# Повний збір з усіх джерел
python run_scraper.py --spiders all

# Тільки українські джерела
python run_scraper.py --spiders ukr_pravda liga_news channel24

# Експорт з PostgreSQL
python export_from_db.py --format json --output news.json

# Запустити обидва API
python api_server.py & python rag_api.py &
```

## 🎓 Додаткове навчання

- [RAG_GUIDE.md](RAG_GUIDE.md) - детальний гід по RAG
- [README_RAG.md](README_RAG.md) - повна документація
- [INTEGRATION_EXAMPLES.md](INTEGRATION_EXAMPLES.md) - приклади для YouTube

## 🎉 Вітаємо!

Ви тепер маєте повноцінну RAG систему для AI агентів!

**Що далі?**
- Інтегруйте з n8n для автоматизації
- Підключіть до ChatGPT/Claude для AI відповідей
- Використовуйте для свого YouTube каналу

Успіхів! 🚀🤖
