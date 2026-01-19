import scrapy
from datetime import datetime
import pytz
from news_scraper.items import NewsItem


class LigaNewsSpider(scrapy.Spider):
    """Спайдер для Liga.net"""

    name = "liga_news"
    allowed_domains = ["liga.net"]
    start_urls = [
        "https://news.liga.net/",
        "https://tech.liga.net/",
        "https://finance.liga.net/",
    ]

    custom_settings = {
        "DOWNLOAD_DELAY": 1,
    }

    def parse(self, response):
        """Парсинг головної сторінки з новинами"""
        # Парсинг списку новин
        articles = response.css("article.publication-preview")

        for article in articles:
            article_url = article.css("a.publication-preview__title::attr(href)").get()

            if article_url:
                # Перетворюємо відносні URL в абсолютні
                article_url = response.urljoin(article_url)
                yield scrapy.Request(article_url, callback=self.parse_article)

    def parse_article(self, response):
        """Парсинг окремої статті"""
        item = NewsItem()

        # Основна інформація
        item["title"] = (
            response.css("h1.publication-title::text").get()
            or response.css('meta[property="og:title"]::attr(content)').get()
        )
        item["url"] = response.url
        item["source"] = "Liga.net"
        item["language"] = "uk"

        # Контент
        content_blocks = response.css("div.publication-text p::text, div.publication-text p strong::text").getall()
        item["content"] = " ".join(content_blocks).strip() if content_blocks else None

        # Короткий опис
        item["summary"] = (
            response.css("div.publication-lead::text").get()
            or response.css('meta[property="og:description"]::attr(content)').get()
        )

        # Зображення
        item["image_url"] = response.css('meta[property="og:image"]::attr(content)').get()

        # Автор
        item["author"] = response.css("a.publication-author__name::text").get()

        # Дата публікації
        date_str = response.css("time.publication-time::attr(datetime)").get()
        if date_str:
            try:
                # Формат: 2024-01-22T14:30:00+02:00
                item["published_date"] = datetime.fromisoformat(date_str)
            except:
                item["published_date"] = None
        else:
            item["published_date"] = None

        # Категорія з URL
        if "tech.liga.net" in response.url:
            item["category"] = "Технології"
        elif "finance.liga.net" in response.url:
            item["category"] = "Фінанси"
        else:
            item["category"] = "Новини"

        # Теги
        tags = response.css("a.publication-tag::text").getall()
        item["tags"] = [tag.strip() for tag in tags] if tags else []

        if item.get("title") and item.get("content"):
            yield item
