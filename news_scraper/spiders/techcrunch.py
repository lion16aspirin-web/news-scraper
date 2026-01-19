import scrapy
from datetime import datetime
from news_scraper.items import NewsItem


class TechCrunchSpider(scrapy.Spider):
    """Спайдер для TechCrunch"""

    name = "techcrunch"
    allowed_domains = ["techcrunch.com"]
    start_urls = [
        "https://techcrunch.com/",
        "https://techcrunch.com/category/startups/",
        "https://techcrunch.com/category/artificial-intelligence/",
    ]

    custom_settings = {
        "DOWNLOAD_DELAY": 2,
    }

    def parse(self, response):
        """Парсинг головної сторінки з новинами"""
        # Парсинг списку новин
        articles = response.css('h2.wp-block-post-title a, h3.wp-block-post-title a')

        for article in articles:
            article_url = article.css("::attr(href)").get()

            if article_url:
                article_url = response.urljoin(article_url)
                yield scrapy.Request(article_url, callback=self.parse_article)

    def parse_article(self, response):
        """Парсинг окремої статті"""
        item = NewsItem()

        # Основна інформація
        item["title"] = (
            response.css('h1.wp-block-post-title::text').get()
            or response.css('meta[property="og:title"]::attr(content)').get()
        )
        item["url"] = response.url
        item["source"] = "TechCrunch"
        item["language"] = "en"

        # Контент
        content_blocks = response.css(
            'div.article-content p::text, '
            'div.entry-content p::text'
        ).getall()
        item["content"] = " ".join(content_blocks).strip() if content_blocks else None

        # Короткий опис
        item["summary"] = response.css('meta[property="og:description"]::attr(content)').get()

        # Зображення
        item["image_url"] = response.css('meta[property="og:image"]::attr(content)').get()

        # Автор
        item["author"] = response.css('a[rel="author"]::text').get()

        # Дата публікації
        date_str = response.css('meta[property="article:published_time"]::attr(content)').get()
        if not date_str:
            date_str = response.css('time.wp-block-post-date::attr(datetime)').get()

        if date_str:
            try:
                item["published_date"] = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
            except:
                item["published_date"] = None
        else:
            item["published_date"] = None

        # Категорія
        item["category"] = "Technology"

        # Теги
        tags = response.css('a[rel="tag"]::text, meta[property="article:tag"]::attr(content)').getall()
        item["tags"] = [tag.strip() for tag in tags] if tags else []

        if item.get("title") and item.get("content"):
            yield item
