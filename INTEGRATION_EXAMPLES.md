# 🔌 Приклади інтеграції з YouTube проектом

Приклади використання зібраних новин для створення відео з нейро-новинами.

## 📊 Вибір топ новин для відео

### Python скрипт для вибору найкращих новин

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from news_scraper.pipelines import NewsArticle
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv

load_dotenv()

def get_top_news_for_video(days=1, limit=5):
    """Отримати топ новини для відео"""

    # Підключення до БД
    db_type = os.getenv("DB_TYPE")
    db_host = os.getenv("DB_HOST")
    db_port = os.getenv("DB_PORT")
    db_name = os.getenv("DB_NAME")
    db_user = os.getenv("DB_USER")
    db_password = os.getenv("DB_PASSWORD")

    if db_type == "postgresql":
        conn_str = f"postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
    else:
        conn_str = f"mysql+mysqlconnector://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"

    engine = create_engine(conn_str)
    Session = sessionmaker(bind=engine)
    session = Session()

    # Отримати новини за останні N днів
    date_from = datetime.now() - timedelta(days=days)

    articles = session.query(NewsArticle)\
        .filter(NewsArticle.scraped_date >= date_from)\
        .order_by(NewsArticle.published_date.desc())\
        .limit(limit)\
        .all()

    session.close()

    return articles


# Використання
if __name__ == "__main__":
    news = get_top_news_for_video(days=1, limit=5)

    print("📰 Топ новини для сьогоднішнього відео:\n")

    for i, article in enumerate(news, 1):
        print(f"{i}. {article.title}")
        print(f"   Джерело: {article.source}")
        print(f"   URL: {article.url}")
        print(f"   Опис: {article.summary[:100]}...")
        print(f"   Зображення: {article.image_url}")
        print()
```

## 🎬 Генерація скрипту для відео

```python
def generate_video_script(news_list):
    """Генерує текст для озвучки новин"""

    script = "Доброго дня! Ось головні новини за сьогодні:\n\n"

    for i, article in enumerate(news_list, 1):
        script += f"Новина {i}:\n"
        script += f"{article.title}\n"

        # Використовуємо summary або перші речення content
        if article.summary:
            script += f"{article.summary}\n"
        elif article.content:
            # Беремо перші 200 символів контенту
            script += f"{article.content[:200]}...\n"

        script += "\n"

    script += "Це були головні новини. Підписуйтесь на канал!"

    return script


# Використання
news = get_top_news_for_video(days=1, limit=5)
script = generate_video_script(news)
print(script)

# Зберегти в файл
with open("video_script.txt", "w", encoding="utf-8") as f:
    f.write(script)
```

## 🖼️ Завантаження зображень для відео

```python
import requests
from pathlib import Path

def download_news_images(news_list, output_dir="images"):
    """Завантажити зображення для новин"""

    Path(output_dir).mkdir(exist_ok=True)

    for i, article in enumerate(news_list, 1):
        if article.image_url:
            try:
                response = requests.get(article.image_url, timeout=10)
                if response.status_code == 200:
                    # Визначаємо розширення файлу
                    ext = article.image_url.split(".")[-1].split("?")[0]
                    if ext not in ["jpg", "jpeg", "png", "webp"]:
                        ext = "jpg"

                    filename = f"{output_dir}/news_{i}.{ext}"

                    with open(filename, "wb") as f:
                        f.write(response.content)

                    print(f"✅ Завантажено: {filename}")
                else:
                    print(f"❌ Помилка завантаження: {article.image_url}")
            except Exception as e:
                print(f"❌ Помилка: {e}")


# Використання
news = get_top_news_for_video(days=1, limit=5)
download_news_images(news)
```

## 📝 Експорт для різних AI інструментів

### Для ChatGPT/Claude (генерація озвучки)

```python
def export_for_ai_narration(news_list, output_file="ai_prompt.txt"):
    """Експорт для AI генерації озвучки"""

    prompt = """Створи професійну озвучку для YouTube новинного випуску.

Стиль: динамічний, інформативний, професійний
Тривалість: ~30 секунд на новину

Новини:

"""

    for i, article in enumerate(news_list, 1):
        prompt += f"{i}. {article.title}\n"
        if article.summary:
            prompt += f"Деталі: {article.summary}\n"
        prompt += "\n"

    prompt += "\nСтвори озвучку українською мовою з вступом та заключенням."

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(prompt)

    print(f"✅ Prompt збережено в {output_file}")
    return prompt
```

### Для ElevenLabs (генерація голосу)

```python
import json

def export_for_elevenlabs(news_list, output_file="elevenlabs_input.json"):
    """Експорт для ElevenLabs TTS"""

    script_parts = []

    # Вступ
    script_parts.append({
        "text": "Доброго дня! Ось головні новини дня.",
        "pause_ms": 500
    })

    # Новини
    for i, article in enumerate(news_list, 1):
        script_parts.append({
            "text": f"Новина {i}. {article.title}",
            "pause_ms": 300
        })

        if article.summary:
            script_parts.append({
                "text": article.summary,
                "pause_ms": 500
            })

    # Заключення
    script_parts.append({
        "text": "Це були головні новини. Підписуйтесь на наш канал!",
        "pause_ms": 0
    })

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(script_parts, f, ensure_ascii=False, indent=2)

    print(f"✅ Експорт для ElevenLabs: {output_file}")
```

## 🎨 JSON для відео редакторів

```python
def export_for_video_editor(news_list, output_file="video_data.json"):
    """Експорт структурованих даних для відео редакторів"""

    video_data = {
        "title": f"Новини {datetime.now().strftime('%d.%m.%Y')}",
        "description": "Головні новини дня з використанням AI",
        "segments": []
    }

    for i, article in enumerate(news_list, 1):
        segment = {
            "id": i,
            "title": article.title,
            "text": article.summary or article.content[:200],
            "image_url": article.image_url,
            "source": article.source,
            "url": article.url,
            "duration_seconds": 30,  # Припустима тривалість
        }
        video_data["segments"].append(segment)

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(video_data, f, ensure_ascii=False, indent=2)

    print(f"✅ Дані для відео: {output_file}")
    return video_data
```

## 🌐 REST API для веб інтерфейсу

Запустіть API сервер:

```bash
pip install flask flask-cors
python api_example.py
```

Тепер можна отримати дані через HTTP:

```javascript
// Приклад використання в JavaScript
async function getLatestNews() {
    const response = await fetch('http://localhost:5000/api/news/latest?limit=5');
    const data = await response.json();
    return data.news;
}

async function getTodayNews() {
    const response = await fetch('http://localhost:5000/api/news/today');
    const data = await response.json();
    return data.news;
}

async function searchNews(query) {
    const response = await fetch(`http://localhost:5000/api/search?q=${query}`);
    const data = await response.json();
    return data.news;
}

// Використання
const news = await getLatestNews();
console.log(news);
```

## 🤖 Автоматизація створення відео

### Повний пайплайн

```python
import os
from datetime import datetime

def create_daily_video_package():
    """Повний пайплайн для створення відео"""

    print("🎬 Створення пакету для відео...")

    # 1. Отримати топ новини
    news = get_top_news_for_video(days=1, limit=5)
    print(f"✅ Отримано {len(news)} новин")

    # 2. Завантажити зображення
    download_news_images(news, output_dir="today_images")
    print("✅ Зображення завантажені")

    # 3. Згенерувати скрипт
    script = generate_video_script(news)
    with open("today_script.txt", "w", encoding="utf-8") as f:
        f.write(script)
    print("✅ Скрипт створено")

    # 4. Експорт для AI
    export_for_ai_narration(news, "ai_narration_prompt.txt")
    print("✅ AI prompt створено")

    # 5. Експорт для відео редактора
    export_for_video_editor(news, "video_data.json")
    print("✅ JSON для редактора створено")

    print("\n🎉 Пакет готовий! Файли:")
    print("   - today_script.txt")
    print("   - ai_narration_prompt.txt")
    print("   - video_data.json")
    print("   - today_images/")


# Запуск
if __name__ == "__main__":
    create_daily_video_package()
```

## 📱 Telegram бот для моніторингу

```python
# Приклад інтеграції з Telegram ботом
# Потрібно: pip install python-telegram-bot

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

async def get_news_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /news для отримання останніх новин"""

    news = get_top_news_for_video(days=1, limit=3)

    message = "📰 Останні новини:\n\n"

    for i, article in enumerate(news, 1):
        message += f"{i}. *{article.title}*\n"
        message += f"Джерело: {article.source}\n"
        if article.summary:
            message += f"{article.summary[:100]}...\n"
        message += f"[Читати повністю]({article.url})\n\n"

    await update.message.reply_text(message, parse_mode='Markdown')


def run_telegram_bot(token):
    """Запуск Telegram бота"""
    application = Application.builder().token(token).build()
    application.add_handler(CommandHandler("news", get_news_command))
    application.run_polling()
```

## 📊 Аналітика новин

```python
def analyze_news_trends(days=7):
    """Аналіз трендів новин"""

    # Підключення до БД
    # ... (код підключення)

    date_from = datetime.now() - timedelta(days=days)

    articles = session.query(NewsArticle)\
        .filter(NewsArticle.scraped_date >= date_from)\
        .all()

    # Аналіз по категоріях
    categories = {}
    for article in articles:
        cat = article.category or "Інше"
        categories[cat] = categories.get(cat, 0) + 1

    # Аналіз по джерелах
    sources = {}
    for article in articles:
        sources[article.source] = sources.get(article.source, 0) + 1

    # Топ теги
    tags_count = {}
    for article in articles:
        if article.tags:
            for tag in article.tags.split(","):
                tag = tag.strip()
                tags_count[tag] = tags_count.get(tag, 0) + 1

    print(f"📊 Аналіз за {days} днів:")
    print(f"\nВсього новин: {len(articles)}")

    print("\n🏷️ Топ категорії:")
    for cat, count in sorted(categories.items(), key=lambda x: x[1], reverse=True)[:5]:
        print(f"  - {cat}: {count}")

    print("\n📰 Топ джерела:")
    for source, count in sorted(sources.items(), key=lambda x: x[1], reverse=True)[:5]:
        print(f"  - {source}: {count}")

    print("\n#️⃣ Топ теги:")
    for tag, count in sorted(tags_count.items(), key=lambda x: x[1], reverse=True)[:10]:
        print(f"  - {tag}: {count}")
```

## 🎯 Поради для YouTube каналу

1. **Регулярність**: Запускайте scraper щодня в один і той же час
2. **Різноманітність**: Використовуйте новини з різних категорій
3. **Актуальність**: Створюйте відео з новинами максимум за 24 години
4. **Візуал**: Використовуйте зображення з новин для обкладинок
5. **SEO**: Використовуйте заголовки та теги з новин для оптимізації

## 🔗 Корисні ресурси

- [ElevenLabs API](https://elevenlabs.io/) - генерація голосу
- [OpenAI API](https://openai.com/) - генерація скриптів
- [FFmpeg](https://ffmpeg.org/) - обробка відео
- [MoviePy](https://zulko.github.io/moviepy/) - автоматизація відео

Успіхів у створенні контенту! 🎬
