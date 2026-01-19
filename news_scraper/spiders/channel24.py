import scrapy
from datetime import datetime
import pytz
from news_scraper.items import NewsItem


class Channel24Spider(scrapy.Spider):
    """Спайдер для 24 Канал"""

    name = "channel24"
    allowed_domains = ["24tv.ua"]
    start_urls = [
        "https://24tv.ua/news/",
        "https://24tv.ua/techno/",
        "https://24tv.ua/sport/",
    ]

    custom_settings = {
        "DOWNLOAD_DELAY": 1,
    }

    def parse(self, response):
        """Парсинг головної сторінки з новинами"""
        # Парсинг списку новин
        articles = response.css("article.article_news_list")

        for article in articles:
            article_url = article.css("a.article_header::attr(href)").get()

            if article_url:
                # Перетворюємо відносні URL в абсолютні
                article_url = response.urljoin(article_url)
                yield scrapy.Request(article_url, callback=self.parse_article)

    def parse_article(self, response):
        """Парсинг окремої статті"""
        item = NewsItem()

        # Основна інформація
        item["title"] = (
            response.css("h1.article_header::text").get()
            or response.css('meta[property="og:title"]::attr(content)').get()
        )
        item["url"] = response.url
        item["source"] = "24 Канал"
        item["language"] = "uk"

        # Контент
        content_blocks = response.css(
            "div.article_content p::text, div.article_content p strong::text, div.article_content p em::text"
        ).getall()
        item["content"] = " ".join(content_blocks).strip() if content_blocks else None

        # Короткий опис
        item["summary"] = (
            response.css("div.article_description::text").get()
            or response.css('meta[property="og:description"]::attr(content)').get()
        )

        # Зображення
        item["image_url"] = response.css('meta[property="og:image"]::attr(content)').get()

        # Автор
        item["author"] = response.css("div.article_author span::text").get()

        # Дата публікації
        date_str = response.css('meta[property="article:published_time"]::attr(content)').get()
        if date_str:
            try:
                # Формат ISO 8601
                item["published_date"] = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
            except:
                item["published_date"] = None
        else:
            item["published_date"] = None

        # Категорія
        category = response.css('meta[property="article:section"]::attr(content)').get()
        if not category:
            if "/techno/" in response.url:
                category = "Технології"
            elif "/sport/" in response.url:
                category = "Спорт"
            else:
                category = "Новини"
        item["category"] = category

        # Теги
        tags = response.css("div.article_tags a::text").getall()
        item["tags"] = [tag.strip() for tag in tags] if tags else []

        if item.get("title") and item.get("content"):
            yield item
