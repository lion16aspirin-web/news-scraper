#!/bin/bash

# News Scraper - Startup Script
# Запуск всієї системи одним скриптом

echo "=================================="
echo "🚀 News Scraper - Запуск системи"
echo "=================================="
echo ""

# Перевірка Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 не знайдено!"
    exit 1
fi

echo "✅ Python знайдено: $(python3 --version)"
echo ""

# Перевірка .env
if [ ! -f ".env" ]; then
    echo "⚠️  Файл .env не знайдено!"
    echo "📝 Створюю з .env.example..."
    cp .env.example .env
    echo "✅ Створено .env"
    echo ""
    echo "⚠️  ВАЖЛИВО: Відредагуйте .env файл з вашими налаштуваннями!"
    echo "   nano .env"
    echo ""
    read -p "Натисніть Enter після редагування .env..."
fi

echo "✅ Конфігурація знайдена"
echo ""

# Вибір режиму запуску
echo "Виберіть режим запуску:"
echo ""
echo "  1) 🎨 Dashboard (веб-інтерфейс) - рекомендовано"
echo "  2) 📡 API Server (тільки REST API)"
echo "  3) 🤖 RAG API (тільки семантичний пошук)"
echo "  4) 🚀 Все разом (Dashboard + API + RAG)"
echo "  5) ⚙️  Запустити scraper"
echo ""
read -p "Ваш вибір (1-5): " choice

case $choice in
    1)
        echo ""
        echo "🎨 Запуск Dashboard..."
        echo "📡 Відкрийте: http://localhost:8000"
        echo ""
        python3 dashboard.py
        ;;
    2)
        echo ""
        echo "📡 Запуск API Server..."
        echo "📡 API: http://localhost:5000"
        echo "📚 Docs: http://localhost:5000/api/docs"
        echo ""
        python3 api_server.py
        ;;
    3)
        echo ""
        echo "🤖 Запуск RAG API..."
        echo "📡 API: http://localhost:5001"
        echo ""
        python3 rag_api.py
        ;;
    4)
        echo ""
        echo "🚀 Запуск всіх сервісів..."
        echo ""
        echo "📡 Dashboard: http://localhost:8000"
        echo "📡 API: http://localhost:5000"
        echo "📡 RAG API: http://localhost:5001"
        echo ""

        # Запуск у фоні
        python3 api_server.py &
        API_PID=$!

        python3 rag_api.py &
        RAG_PID=$!

        sleep 2

        echo "✅ API Server запущено (PID: $API_PID)"
        echo "✅ RAG API запущено (PID: $RAG_PID)"
        echo "🎨 Запуск Dashboard..."
        echo ""

        # Dashboard на передньому плані
        python3 dashboard.py

        # Cleanup при виході
        kill $API_PID $RAG_PID 2>/dev/null
        ;;
    5)
        echo ""
        echo "⚙️  Запуск scraper..."
        echo ""
        echo "Виберіть джерела:"
        echo "  1) Всі джерела"
        echo "  2) Тільки українські (УП, Ліга, 24)"
        echo "  3) Тільки міжнародні (BBC, Reuters, AP)"
        echo "  4) Тільки технологічні (TechCrunch, Wired)"
        echo "  5) Тільки RSS feeds"
        echo ""
        read -p "Ваш вибір (1-5): " scraper_choice

        case $scraper_choice in
            1)
                python3 run_scraper.py --spiders all
                ;;
            2)
                python3 run_scraper.py --spiders ukr_pravda liga_news channel24
                ;;
            3)
                python3 run_scraper.py --spiders bbc_news reuters ap_news
                ;;
            4)
                python3 run_scraper.py --spiders techcrunch wired
                ;;
            5)
                python3 run_scraper.py --spiders rss_feed
                ;;
            *)
                echo "❌ Невірний вибір"
                exit 1
                ;;
        esac
        ;;
    *)
        echo "❌ Невірний вибір"
        exit 1
        ;;
esac
