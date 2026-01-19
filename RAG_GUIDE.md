# 🤖 RAG Guide - Векторна База Даних для AI Агентів

Повний гід по використанню векторної БД для вашого RAG агента та YouTube каналу.

## 🎯 Що таке RAG?

**RAG (Retrieval-Augmented Generation)** - це техніка, коли AI агент спочатку шукає релевантну інформацію в базі знань, а потім генерує відповідь на основі знайденого.

### Переваги для вашого YouTube каналу:

✅ AI агент може відповідати на питання про новини
✅ Семантичний пошук - знаходить схожі новини навіть без точного співпадіння слів
✅ Автоматична генерація контенту на основі актуальних новин
✅ Інтеграція з n8n для автоматизації

## 📦 Архітектура

```
┌─────────────────┐
│  News Scraper   │ → Збирає новини
└────────┬────────┘
         │
         ├─→ PostgreSQL (структуровані дані, SQL запити)
         │
         └─→ ChromaDB/Pinecone (векторна БД для RAG)
                  ↓
            Embeddings (векторне представлення)
                  ↓
         ┌────────────────┐
         │   RAG Agent    │ → Семантичний пошук
         └────────────────┘
```

## 🚀 Швидкий старт

### 1. Встановлення

```bash
# Встановіть всі залежності включно з векторними БД
pip install -r requirements.txt
```

### 2. Налаштування .env

```env
# Векторна БД (оберіть одну)
VECTOR_DB_TYPE=chromadb  # найпростіший варіант, працює локально

# Для ChromaDB (локально, безкоштовно)
CHROMA_PERSIST_DIR=./chroma_db

# Для Pinecone (хмара, є безкоштовний план)
# VECTOR_DB_TYPE=pinecone
# PINECONE_API_KEY=your_api_key
# PINECONE_ENVIRONMENT=us-east-1

# Для Qdrant (хмара або локально)
# VECTOR_DB_TYPE=qdrant
# QDRANT_URL=http://localhost:6333

# Модель для створення embeddings
EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-mpnet-base-v2
```

### 3. Збір новин з автоматичним збереженням у векторну БД

```bash
# Запустити scraper - автоматично збереже в обидві БД
python run_scraper.py --spiders all
```

### 4. Запуск RAG API

```bash
# API для семантичного пошуку
python rag_api.py
```

API буде доступне на `http://localhost:5001`

## 💡 Використання RAG API

### Семантичний пошук

```bash
curl -X POST http://localhost:5001/api/search \
  -H "Content-Type: application/json" \
  -d '{
    "query": "новини про штучний інтелект",
    "n_results": 5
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
      "text": "OpenAI випустила нову модель GPT-5...",
      "metadata": {
        "title": "OpenAI анонсувала GPT-5",
        "source": "TechCrunch",
        "url": "https://...",
        "published_date": "2024-01-20"
      },
      "score": 0.89
    }
  ],
  "count": 5
}
```

### Пошук з фільтрами

```bash
curl -X POST http://localhost:5001/api/search \
  -H "Content-Type: application/json" \
  -d '{
    "query": "технологічні новини",
    "n_results": 10,
    "filter": {
      "source": "BBC News",
      "language": "en"
    }
  }'
```

### Пошук схожих новин

```bash
curl -X POST http://localhost:5001/api/similar \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Apple презентувала нові iPhone з покращеним AI чіпом",
    "n_results": 5
  }'
```

## 🔗 Інтеграція з n8n

### Приклад n8n workflow

```json
{
  "nodes": [
    {
      "name": "Get Daily News",
      "type": "n8n-nodes-base.httpRequest",
      "parameters": {
        "url": "http://localhost:5001/api/search",
        "method": "POST",
        "body": {
          "query": "{{$json.user_question}}",
          "n_results": 5
        }
      }
    },
    {
      "name": "Format for AI",
      "type": "n8n-nodes-base.code",
      "parameters": {
        "jsCode": "// Форматування результатів для OpenAI\nconst results = $input.all();\nconst context = results[0].json.results\n  .map(r => `Джерело: ${r.metadata.source}\\nЗаголовок: ${r.metadata.title}\\nТекст: ${r.text}\\n`)\n  .join('\\n---\\n');\n\nreturn { context };"
      }
    },
    {
      "name": "OpenAI Chat",
      "type": "n8n-nodes-base.openAi",
      "parameters": {
        "operation": "message",
        "text": "На основі цих новин:\\n{{$json.context}}\\n\\nВідповідь на питання: {{$json.user_question}}"
      }
    }
  ]
}
```

### Налаштування в n8n:

1. **HTTP Request node**:
   - URL: `http://localhost:5001/api/search`
   - Method: POST
   - Body: JSON з query

2. **Code node**: Форматує результати

3. **OpenAI node**: Генерує відповідь на основі знайдених новин

## 🎬 Приклади для YouTube каналу

### 1. Автоматична підбірка новин для відео

```python
import requests

def get_news_for_video(topic, count=5):
    """Отримати топ новини для відео по темі"""

    response = requests.post(
        "http://localhost:5001/api/search",
        json={
            "query": topic,
            "n_results": count
        }
    )

    results = response.json()

    if results['success']:
        news = []
        for item in results['results']:
            news.append({
                'title': item['metadata']['title'],
                'text': item['text'],
                'source': item['metadata']['source'],
                'url': item['metadata']['url'],
                'relevance': item['score']
            })
        return news

    return []


# Використання
topic = "технології та штучний інтелект"
news = get_news_for_video(topic)

for n in news:
    print(f"📰 {n['title']}")
    print(f"   Релевантність: {n['relevance']:.2f}")
    print(f"   Джерело: {n['source']}")
    print()
```

### 2. Генерація скрипту для відео з RAG

```python
import openai

def generate_video_script_with_rag(topic):
    """Генерація скрипту для відео з використанням RAG"""

    # 1. Знайти релевантні новини
    response = requests.post(
        "http://localhost:5001/api/search",
        json={
            "query": topic,
            "n_results": 5
        }
    )

    news_data = response.json()

    # 2. Підготувати контекст для AI
    context = "Ось актуальні новини по темі:\\n\\n"
    for item in news_data['results']:
        context += f"- {item['metadata']['title']}\\n"
        context += f"  {item['text'][:200]}...\\n\\n"

    # 3. Генерація скрипту через OpenAI
    prompt = f"""
{context}

На основі цих новин створи професійний скрипт для YouTube відео на тему "{topic}".

Вимоги:
- Тривалість: 2-3 хвилини
- Стиль: динамічний, інформативний
- Українською мовою
- Включи вступ та висновок
"""

    response = openai.ChatCompletion.create(
        model="gpt-4",
        messages=[
            {"role": "system", "content": "Ти професійний сценарист для новинних YouTube каналів."},
            {"role": "user", "content": prompt}
        ]
    )

    script = response.choices[0].message.content

    return script


# Використання
script = generate_video_script_with_rag("останні досягнення в AI")
print(script)
```

## 🔧 Вибір векторної БД

### ChromaDB (Рекомендовано для початку)

**Переваги:**
- ✅ Безкоштовно
- ✅ Працює локально
- ✅ Простий setup
- ✅ Не потрібен інтернет

**Недоліки:**
- ❌ Тільки локально (не можна з різних серверів)

**Коли використовувати:** Для розробки, тестування, локальних проектів

### Pinecone (Хмарний варіант)

**Переваги:**
- ✅ Хмарний (доступ звідки завгодно)
- ✅ Масштабується автоматично
- ✅ Швидкий
- ✅ Безкоштовний план (до 1M векторів)

**Недоліки:**
- ❌ Потрібна реєстрація та API key

**Коли використовувати:** Production, робота з n8n в хмарі

**Setup:**
```bash
# 1. Реєстрація: https://www.pinecone.io/
# 2. Створити API key
# 3. Додати в .env:
VECTOR_DB_TYPE=pinecone
PINECONE_API_KEY=your_api_key
PINECONE_ENVIRONMENT=us-east-1
```

### Qdrant (Гібридний варіант)

**Переваги:**
- ✅ Можна локально або в хмарі
- ✅ Open source
- ✅ Підтримка фільтрів

**Коли використовувати:** Якщо потрібен контроль над інфраструктурою

## 🌐 Deployment для n8n

### Варіант 1: Локальний запуск

```bash
# Запустіть обидва API
python api_server.py &  # Структуровані дані
python rag_api.py &     # RAG пошук
```

### Варіант 2: Docker

Створіть `docker-compose.yml`:

```yaml
version: '3.8'

services:
  # PostgreSQL
  postgres:
    image: postgres:15
    environment:
      POSTGRES_DB: news_db
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: password
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

  # News API
  news_api:
    build: .
    command: python api_server.py
    ports:
      - "5000:5000"
    environment:
      DB_TYPE: postgresql
      DB_HOST: postgres
      DB_PORT: 5432
      DB_NAME: news_db
      DB_USER: postgres
      DB_PASSWORD: password
    depends_on:
      - postgres

  # RAG API
  rag_api:
    build: .
    command: python rag_api.py
    ports:
      - "5001:5001"
    environment:
      VECTOR_DB_TYPE: chromadb
      CHROMA_PERSIST_DIR: /data/chroma
    volumes:
      - chroma_data:/data/chroma

volumes:
  postgres_data:
  chroma_data:
```

```bash
docker-compose up -d
```

## 📊 Моніторинг

### Перевірка стану векторної БД

```bash
curl http://localhost:5001/health
```

### Статистика

```bash
curl http://localhost:5001/api/stats
```

## ❓ FAQ

**Q: Скільки місця займає векторна БД?**
A: ~1MB на 100 новин (з embeddings)

**Q: Як швидко працює пошук?**
A: <100ms для 10K документів (ChromaDB локально)

**Q: Чи можна використовувати з LangChain?**
A: Так! Див. приклади нижче

**Q: Підтримка української мови?**
A: Так, модель paraphrase-multilingual-mpnet підтримує 50+ мов

## 🔗 Інтеграція з LangChain

```python
from langchain.vectorstores import Chroma
from langchain.embeddings import HuggingFaceEmbeddings
from langchain.chains import RetrievalQA
from langchain.llms import OpenAI

# Підключення до ChromaDB
embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/paraphrase-multilingual-mpnet-base-v2"
)

vectorstore = Chroma(
    persist_directory="./chroma_db",
    collection_name="news_collection",
    embedding_function=embeddings
)

# Створення RAG chain
qa_chain = RetrievalQA.from_chain_type(
    llm=OpenAI(temperature=0),
    chain_type="stuff",
    retriever=vectorstore.as_retriever(search_kwargs={"k": 5})
)

# Використання
question = "Які останні новини про штучний інтелект?"
answer = qa_chain.run(question)
print(answer)
```

Успіхів з RAG агентом! 🚀
