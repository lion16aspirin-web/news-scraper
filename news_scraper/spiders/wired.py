import scrapy
from datetime import datetime
from news_scraper.items import NewsItem


class WiredSpider(scrapy.Spider):
    """Спайдер для Wired"""

    name = "wired"
    allowed_domains = ["wired.com"]
    start_urls = [
        "https://www.wired.com/",
        "https://www.wired.com/tag/artificial-intelligence/",
        "https://www.wired.com/tag/startups/",
    ]

    custom_settings = {
        "DOWNLOAD_DELAY": 2,
    }

    def parse(self, response):
        """Парсинг головної сторінки з новинами"""
        # Парсинг списку новин
        articles = response.css('h2 a, h3 a')

        seen_urls = set()
        for article in articles:
            article_url = article.css("::attr(href)").get()

            if article_url and article_url not in seen_urls:
                seen_urls.add(article_url)
                article_url = response.urljoin(article_url)
                # Фільтруємо тільки статті
                if "/story/" in article_url or "/article/" in article_url:
                    yield scrapy.Request(article_url, callback=self.parse_article)

    def parse_article(self, response):
        """Парсинг окремої статті"""
        item = NewsItem()

        # Основна інформація
        item["title"] = (
            response.css('h1[data-testid="ContentHeaderHed"]::text').get()
            or response.css('meta[property="og:title"]::attr(content)').get()
        )
        item["url"] = response.url
        item["source"] = "Wired"
        item["language"] = "en"

        # Контент
        content_blocks = response.css(
            'div[class*="body__inner-container"] p::text, '
            'article p::text'
        ).getall()
        item["content"] = " ".join(content_blocks).strip() if content_blocks else None

        # Короткий опис
        item["summary"] = (
            response.css('div[data-testid="ContentHeaderDek"]::text').get()
            or response.css('meta[property="og:description"]::attr(content)').get()
        )

        # Зображення
        item["image_url"] = response.css('meta[property="og:image"]::attr(content)').get()

        # Автор
        authors = response.css('a[data-testid="byline-name"]::text').getall()
        item["author"] = ", ".join(authors) if authors else None

        # Дата публікації
        date_str = response.css('meta[property="article:published_time"]::attr(content)').get()
        if not date_str:
            date_str = response.css('time::attr(datetime)').get()

        if date_str:
            try:
                item["published_date"] = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
            except:
                item["published_date"] = None
        else:
            item["published_date"] = None

        # Категорія
        category = response.css('meta[property="article:section"]::attr(content)').get()
        item["category"] = category or "Technology"

        # Теги
        tags = response.css('meta[property="article:tag"]::attr(content), a[data-testid="TagCloudTag"]::text').getall()
        item["tags"] = [tag.strip() for tag in tags] if tags else []

        if item.get("title") and item.get("content"):
            yield item
