import scrapy
from datetime import datetime
import pytz
from news_scraper.items import NewsItem


class UkrPravdaSpider(scrapy.Spider):
    """Спайдер для Української Правди"""

    name = "ukr_pravda"
    allowed_domains = ["pravda.com.ua"]
    start_urls = [
        "https://www.pravda.com.ua/news/",
        "https://www.pravda.com.ua/eng/news/",  # англійська версія
    ]

    custom_settings = {
        "DOWNLOAD_DELAY": 1,
    }

    def parse(self, response):
        """Парсинг головної сторінки з новинами"""
        # Парсинг списку новин
        articles = response.css("div.article_header")

        for article in articles:
            article_url = article.css("a::attr(href)").get()

            if article_url:
                # Перетворюємо відносні URL в абсолютні
                article_url = response.urljoin(article_url)
                yield scrapy.Request(article_url, callback=self.parse_article)

    def parse_article(self, response):
        """Парсинг окремої статті"""
        item = NewsItem()

        # Основна інформація
        item["title"] = response.css("div.post_title::text").get() or response.css(
            "h1::text"
        ).get()
        item["url"] = response.url
        item["source"] = "Українська Правда"
        item["language"] = "uk" if "/eng/" not in response.url else "en"

        # Контент
        content_blocks = response.css("div.post_text p::text").getall()
        item["content"] = " ".join(content_blocks).strip() if content_blocks else None

        # Короткий опис
        item["summary"] = response.css('meta[property="og:description"]::attr(content)').get()

        # Зображення
        item["image_url"] = response.css('meta[property="og:image"]::attr(content)').get()

        # Автор
        item["author"] = response.css("div.post_author a::text").get()

        # Дата публікації
        date_str = response.css("div.post_time::text").get()
        if date_str:
            try:
                # Приклад формату: "22 січня 2024, 14:30"
                item["published_date"] = self.parse_date(date_str)
            except:
                item["published_date"] = None
        else:
            item["published_date"] = None

        # Категорія
        category = response.css('meta[property="article:section"]::attr(content)').get()
        item["category"] = category or "Новини"

        # Теги
        tags = response.css('meta[property="article:tag"]::attr(content)').getall()
        item["tags"] = tags if tags else []

        if item.get("title") and item.get("content"):
            yield item

    def parse_date(self, date_str):
        """Парсинг дати з українського формату"""
        # Мапінг українських назв місяців
        months_uk = {
            "січня": 1,
            "лютого": 2,
            "березня": 3,
            "квітня": 4,
            "травня": 5,
            "червня": 6,
            "липня": 7,
            "серпня": 8,
            "вересня": 9,
            "жовтня": 10,
            "листопада": 11,
            "грудня": 12,
        }

        try:
            # Видаляємо зайві пробіли
            date_str = date_str.strip()
            # Розбиваємо "22 січня 2024, 14:30"
            parts = date_str.replace(",", "").split()
            if len(parts) >= 3:
                day = int(parts[0])
                month = months_uk.get(parts[1].lower())
                year = int(parts[2])

                if len(parts) >= 4:
                    time_parts = parts[3].split(":")
                    hour = int(time_parts[0])
                    minute = int(time_parts[1])
                else:
                    hour = 0
                    minute = 0

                if month:
                    return datetime(
                        year, month, day, hour, minute, tzinfo=pytz.timezone("Europe/Kiev")
                    )
        except Exception as e:
            self.logger.error(f"Error parsing date '{date_str}': {e}")

        return None
