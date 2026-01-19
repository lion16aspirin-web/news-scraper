# 📰 News Scraper + RAG для AI Агентів

**Потужна система збору новин з інтеграцією векторної бази даних для RAG (Retrieval-Augmented Generation) агентів.**

Ідеально для YouTube каналів з AI-новинами, чат-ботів, та автоматизації через n8n.

---

## 🎯 Що це?

Це **повний стек** для роботи з новинами:

1. **Scraper** - збирає новини з 9+ джерел щодня
2. **PostgreSQL** - структуровані дані (SQL запити, статистика)
3. **Векторна БД** - для RAG агентів (семантичний пошук)
4. **REST API** - для інтеграції з n8n, Make.com, власними додатками
5. **RAG API** - спеціальний API для AI агентів

---

## ✨ Можливості

### Збір новин
- 🇺🇦 Українські ЗМІ: Українська Правда, Liga.net, 24 Канал
- 🌍 Світові: BBC News, Reuters, Associated Press
- 💻 Технологічні: TechCrunch, Wired
- 📡 Будь-які RSS feeds

### База даних
- **PostgreSQL/MySQL** - традиційна БД для структурованих даних
- **ChromaDB/Pinecone/Qdrant** - векторна БД для RAG
- Автоматична векторизація новин (embeddings)
- Підтримка багатомовності (українська + англійська)

### AI та автоматизація
- ✅ Семантичний пошук (знаходить схожі новини без точних слів)
- ✅ RAG для ChatGPT, Claude, LangChain
- ✅ Інтеграція з n8n, Make.com, Zapier
- ✅ REST API з документацією Swagger
- ✅ GitHub Actions для автоматичного збору

---

## 🚀 Швидкий старт

### 1. Клонування та встановлення

```bash
cd news_scraper
pip install -r requirements.txt
```

### 2. Налаштування

Скопіюйте та відредагуйте `.env`:

```bash
cp .env.example .env
```

Мінімальна конфігурація:

```env
# PostgreSQL (для структурованих даних)
DB_TYPE=postgresql
DB_HOST=localhost
DB_PORT=5432
DB_NAME=news_db
DB_USER=postgres
DB_PASSWORD=your_password

# Векторна БД (для RAG агента)
VECTOR_DB_TYPE=chromadb  # найпростіший варіант
CHROMA_PERSIST_DIR=./chroma_db
```

### 3. Створення баз даних

```bash
# PostgreSQL
python setup_database.py

# ChromaDB створюється автоматично при першому запуску
```

### 4. Збір новин

```bash
# Зберігає одночасно в PostgreSQL і векторну БД
python run_scraper.py --spiders all
```

### 5. Запуск API серверів

```bash
# Структуровані дані
python api_server.py &

# RAG API (семантичний пошук)
python rag_api.py &
```

**Готово!** 🎉

- PostgreSQL API: http://localhost:5000
- RAG API: http://localhost:5001
- Swagger Docs: http://localhost:5000/api/docs

---

## 💡 Приклади використання

### Семантичний пошук через RAG API

```bash
curl -X POST http://localhost:5001/api/search \
  -H "Content-Type: application/json" \
  -d '{
    "query": "новини про штучний інтелект",
    "n_results": 5
  }'
```

### SQL запит до PostgreSQL

```sql
SELECT * FROM news_articles
WHERE DATE(scraped_date) = CURRENT_DATE
AND source = 'BBC News'
ORDER BY published_date DESC;
```

### Python приклад

```python
import requests

# RAG пошук
response = requests.post(
    "http://localhost:5001/api/search",
    json={"query": "технології AI", "n_results": 5}
)

news = response.json()['results']

for item in news:
    print(f"📰 {item['metadata']['title']}")
    print(f"   Релевантність: {item['score']:.2f}")
```

---

## 🔗 Інтеграція з n8n

### Приклад workflow для AI новинного бота

1. **Trigger**: Webhook або Schedule (щодня о 9:00)
2. **HTTP Request**: `POST http://localhost:5001/api/search`
   ```json
   {
     "query": "{{$json.user_question}}",
     "n_results": 5
   }
   ```
3. **Code**: Форматування результатів
4. **OpenAI**: Генерація відповіді на основі знайдених новин
5. **Telegram/Slack**: Відправка готового контенту

Детальні приклади → [RAG_GUIDE.md](RAG_GUIDE.md)

---

## 📊 Дві бази даних - чому?

### PostgreSQL (Структуровані дані)
- ✅ SQL запити
- ✅ Фільтри по датах, джерелах, категоріях
- ✅ Статистика, аналітика
- ✅ Легко експортувати в Excel

### Векторна БД (RAG для AI)
- ✅ Семантичний пошук
- ✅ Знаходить схожі новини
- ✅ Працює з AI (ChatGPT, Claude)
- ✅ Контекст для генерації

**Використовуються одночасно!** Scraper автоматично зберігає новини в обидві БД.

---

## 🤖 Для вашого YouTube каналу

### 1. Автоматичний підбір новин

```python
# Знайти топ-5 новин для відео
news = get_news_for_video(topic="AI технології", count=5)

for n in news:
    print(f"✓ {n['title']} (релевантність: {n['score']})")
```

### 2. Генерація скрипту з AI

```python
# RAG: знайти новини → OpenAI: згенерувати скрипт
script = generate_video_script_with_rag(
    topic="останні досягнення в AI"
)
```

### 3. Щоденна автоматизація

GitHub Actions автоматично:
1. Збирає новини о 6:00 UTC
2. Зберігає в обидві БД
3. Новини готові для вашого AI агента

---

## 📁 Структура проекту

```
news_scraper/
├── news_scraper/
│   ├── spiders/              # 9 спайдерів
│   ├── pipelines.py          # PostgreSQL збереження
│   └── vector_pipeline.py    # Векторна БД + embeddings
├── api_server.py             # REST API (PostgreSQL)
├── rag_api.py                # RAG API (векторна БД)
├── run_scraper.py            # Запуск збору
├── setup_database.py         # Setup PostgreSQL
├── README_RAG.md             # Цей файл
├── RAG_GUIDE.md              # Детальний гід по RAG
└── QUICKSTART.md             # Швидкий старт
```

---

## 🔧 Вибір векторної БД

| БД | Переваги | Коли використовувати |
|---|---|---|
| **ChromaDB** | Безкоштовно, локально, просто | Розробка, тестування |
| **Pinecone** | Хмарно, швидко, масштабується | Production, n8n в хмарі |
| **Qdrant** | Open source, гнучко | Власна інфраструктура |

**Рекомендація для старту:** ChromaDB (нічого налаштовувати не треба!)

---

## 📚 Документація

- [RAG_GUIDE.md](RAG_GUIDE.md) - повний гід по RAG та векторних БД
- [QUICKSTART.md](QUICKSTART.md) - швидкий старт за 5 хвилин
- [INTEGRATION_EXAMPLES.md](INTEGRATION_EXAMPLES.md) - приклади для YouTube

---

## 🎬 Use Cases

### ✅ YouTube канал з AI новинами
- Автоматичний збір новин
- AI генерує скрипти на основі актуальних подій
- Семантичний пошук для підбору тем

### ✅ Telegram/Discord бот
- Користувач запитує: "Які новини про ChatGPT?"
- RAG знаходить релевантні статті
- AI генерує відповідь

### ✅ n8n автоматизація
- Щоденний digest новин
- Автоматична публікація в соцмережі
- Моніторинг ключових тем

### ✅ Аналітика та дослідження
- Тренди в новинах
- Аналіз по категоріях
- Експорт для обробки

---

## 🌐 API Endpoints

### PostgreSQL API (port 5000)

```
GET  /api/news              - Список новин з фільтрами
GET  /api/news/:id          - Конкретна новина
GET  /api/news/latest       - Останні новини
GET  /api/news/today        - Новини за сьогодні
GET  /api/sources           - Список джерел
GET  /api/stats             - Статистика
GET  /api/search?q=query    - Пошук по ключовим словам
```

### RAG API (port 5001)

```
POST /api/search            - Семантичний пошук
POST /api/search/hybrid     - Гібридний пошук
POST /api/similar           - Схожі новини
GET  /api/stats             - Статистика векторної БД
```

---

## ⚙️ Технології

- **Scrapy** - веб скрапінг
- **PostgreSQL** - реляційна БД
- **ChromaDB/Pinecone/Qdrant** - векторні БД
- **Sentence Transformers** - створення embeddings
- **Flask** - REST API
- **SQLAlchemy** - ORM
- **GitHub Actions** - автоматизація

---

## 💰 Вартість

- **Scrapy, PostgreSQL, ChromaDB** - безкоштовно
- **GitHub Actions** - безкоштовно (2000 хв/міс)
- **Pinecone** - безкоштовний план (1M векторів)
- **Sentence Transformers** - безкоштовно (open source)

**Total: $0/міс для початку!**

---

## 🚀 Production Deployment

### Docker Compose (рекомендовано)

```bash
docker-compose up -d
```

Включає:
- PostgreSQL
- API сервери
- ChromaDB volume
- Auto-restart

### Хмарні варіанти

- **БД**: Supabase (PostgreSQL), Pinecone (vectors)
- **API**: Railway, Render, Fly.io
- **Scraper**: GitHub Actions (безкоштовно)

---

## ❓ FAQ

**Q: Чому дві бази даних?**
A: PostgreSQL для структурованих запитів, векторна БД для AI семантичного пошуку.

**Q: Скільки новин можна зберігати?**
A: Необмежено. ~50-100 новин/день = ~3K новин/міс = ~40MB БД + ~30MB векторів.

**Q: Чи працює з ChatGPT/Claude?**
A: Так! RAG API надає контекст для будь-якого LLM.

**Q: Чи можна додати свої джерела?**
A: Так, додайте новий spider або RSS feed.

**Q: Українська мова підтримується?**
A: Так, модель paraphrase-multilingual-mpnet підтримує українську.

---

## 📞 Підтримка

- Питання: створіть Issue на GitHub
- Документація: `/docs` в проекті
- Приклади: `INTEGRATION_EXAMPLES.md`, `RAG_GUIDE.md`

---

**Створено для автоматизації новинних YouTube каналів з AI** 🎬🤖

Успіхів! 🚀
