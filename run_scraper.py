#!/usr/bin/env python
"""
Скрипт для запуску всіх спайдерів або окремих спайдерів
"""
import argparse
from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings


def main():
    parser = argparse.ArgumentParser(description="Запуск news scraper")
    parser.add_argument(
        "--spiders",
        nargs="+",
        choices=[
            "all",
            "ukr_pravda",
            "liga_news",
            "channel24",
            "bbc_news",
            "reuters",
            "ap_news",
            "techcrunch",
            "wired",
            "rss_feed",
        ],
        default=["all"],
        help="Які спайдери запустити (default: all)",
    )
    parser.add_argument(
        "--output",
        type=str,
        help="Файл для експорту результатів (JSON або CSV)",
    )

    args = parser.parse_args()

    # Завантаження налаштувань Scrapy
    settings = get_project_settings()

    # Додаємо налаштування експорту якщо вказано файл
    if args.output:
        settings.set("FEEDS", {args.output: {"format": "json" if args.output.endswith(".json") else "csv"}})

    process = CrawlerProcess(settings)

    # Список всіх спайдерів
    all_spiders = [
        "ukr_pravda",
        "liga_news",
        "channel24",
        "bbc_news",
        "reuters",
        "ap_news",
        "techcrunch",
        "wired",
        "rss_feed",
    ]

    # Визначаємо які спайдери запускати
    spiders_to_run = all_spiders if "all" in args.spiders else args.spiders

    # Запускаємо кожен спайдер
    for spider_name in spiders_to_run:
        print(f"Запуск спайдера: {spider_name}")
        process.crawl(spider_name)

    # Запуск процесу
    print(f"\nЗапуск {len(spiders_to_run)} спайдер(ів)...")
    process.start()
    print("\nЗбір новин завершено!")


if __name__ == "__main__":
    main()
