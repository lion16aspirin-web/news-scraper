import scrapy
from datetime import datetime
from news_scraper.items import NewsItem


class ReutersSpider(scrapy.Spider):
    """Спайдер для Reuters"""

    name = "reuters"
    allowed_domains = ["reuters.com"]
    start_urls = [
        "https://www.reuters.com/world/",
        "https://www.reuters.com/technology/",
        "https://www.reuters.com/business/",
    ]

    custom_settings = {
        "DOWNLOAD_DELAY": 2,
    }

    def parse(self, response):
        """Парсинг головної сторінки з новинами"""
        # Парсинг списку новин
        articles = response.css('a[data-testid="Heading"]')

        for article in articles:
            article_url = article.css("::attr(href)").get()

            if article_url:
                # Перетворюємо відносні URL в абсолютні
                article_url = response.urljoin(article_url)
                yield scrapy.Request(article_url, callback=self.parse_article)

    def parse_article(self, response):
        """Парсинг окремої статті"""
        item = NewsItem()

        # Основна інформація
        item["title"] = (
            response.css('h1[data-testid="Heading"]::text').get()
            or response.css('meta[property="og:title"]::attr(content)').get()
        )
        item["url"] = response.url
        item["source"] = "Reuters"
        item["language"] = "en"

        # Контент
        content_blocks = response.css(
            'div[data-testid="paragraph-0"] p::text, '
            'div[data-testid*="paragraph"] p::text'
        ).getall()
        item["content"] = " ".join(content_blocks).strip() if content_blocks else None

        # Короткий опис
        item["summary"] = response.css('meta[property="og:description"]::attr(content)').get()

        # Зображення
        item["image_url"] = response.css('meta[property="og:image"]::attr(content)').get()

        # Автор
        authors = response.css('a[data-testid="AuthorName"]::text').getall()
        item["author"] = ", ".join(authors) if authors else None

        # Дата публікації
        date_str = response.css('time::attr(datetime)').get()
        if date_str:
            try:
                item["published_date"] = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
            except:
                item["published_date"] = None
        else:
            item["published_date"] = None

        # Категорія з URL
        url_path = response.url
        if "/technology/" in url_path:
            item["category"] = "Technology"
        elif "/business/" in url_path:
            item["category"] = "Business"
        elif "/world/" in url_path:
            item["category"] = "World"
        else:
            item["category"] = "News"

        # Теги
        tags = response.css('meta[name="keywords"]::attr(content)').get()
        if tags:
            item["tags"] = [tag.strip() for tag in tags.split(",")]
        else:
            item["tags"] = []

        if item.get("title") and item.get("content"):
            yield item
