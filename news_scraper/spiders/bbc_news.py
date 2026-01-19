import scrapy
from datetime import datetime
from news_scraper.items import NewsItem


class BBCNewsSpider(scrapy.Spider):
    """Спайдер для BBC News"""

    name = "bbc_news"
    allowed_domains = ["bbc.com"]
    start_urls = [
        "https://www.bbc.com/news",
        "https://www.bbc.com/news/world",
        "https://www.bbc.com/news/technology",
    ]

    custom_settings = {
        "DOWNLOAD_DELAY": 2,
    }

    def parse(self, response):
        """Парсинг головної сторінки з новинами"""
        # Парсинг списку новин - BBC використовує різні структури
        articles = response.css('a[data-testid="internal-link"]')

        for article in articles:
            article_url = article.css("::attr(href)").get()

            if article_url and "/news/" in article_url:
                # Перетворюємо відносні URL в абсолютні
                article_url = response.urljoin(article_url)
                # Уникаємо дублікатів та індексних сторінок
                if article_url.count("/") > 5:
                    yield scrapy.Request(article_url, callback=self.parse_article)

    def parse_article(self, response):
        """Парсинг окремої статті"""
        item = NewsItem()

        # Основна інформація
        item["title"] = (
            response.css('h1[id="main-heading"]::text').get()
            or response.css('meta[property="og:title"]::attr(content)').get()
        )
        item["url"] = response.url
        item["source"] = "BBC News"
        item["language"] = "en"

        # Контент
        content_blocks = response.css(
            'article[data-component="text-block"] p::text, '
            'div[data-component="text-block"] p::text'
        ).getall()
        item["content"] = " ".join(content_blocks).strip() if content_blocks else None

        # Короткий опис
        item["summary"] = response.css('meta[property="og:description"]::attr(content)').get()

        # Зображення
        item["image_url"] = response.css('meta[property="og:image"]::attr(content)').get()

        # Автор
        item["author"] = response.css('div[class*="Author"] span::text').get()

        # Дата публікації
        date_str = response.css('meta[property="article:published_time"]::attr(content)').get()
        if date_str:
            try:
                item["published_date"] = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
            except:
                item["published_date"] = None
        else:
            item["published_date"] = None

        # Категорія
        if "/technology" in response.url:
            item["category"] = "Technology"
        elif "/business" in response.url:
            item["category"] = "Business"
        elif "/world" in response.url:
            item["category"] = "World"
        else:
            item["category"] = "News"

        # Теги
        tags = response.css('meta[property="article:tag"]::attr(content)').getall()
        item["tags"] = tags if tags else []

        if item.get("title") and item.get("content"):
            yield item
