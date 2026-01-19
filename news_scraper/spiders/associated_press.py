import scrapy
from datetime import datetime
from news_scraper.items import NewsItem


class AssociatedPressSpider(scrapy.Spider):
    """Спайдер для Associated Press (AP News)"""

    name = "ap_news"
    allowed_domains = ["apnews.com"]
    start_urls = [
        "https://apnews.com/",
        "https://apnews.com/technology",
        "https://apnews.com/world-news",
    ]

    custom_settings = {
        "DOWNLOAD_DELAY": 2,
    }

    def parse(self, response):
        """Парсинг головної сторінки з новинами"""
        # Парсинг списку новин
        articles = response.css('div[class*="PagePromo"] a, div[class*="FeedCard"] a')

        seen_urls = set()
        for article in articles:
            article_url = article.css("::attr(href)").get()

            if article_url and article_url not in seen_urls:
                seen_urls.add(article_url)
                # Перетворюємо відносні URL в абсолютні
                article_url = response.urljoin(article_url)
                # Фільтруємо тільки статті
                if "/article/" in article_url:
                    yield scrapy.Request(article_url, callback=self.parse_article)

    def parse_article(self, response):
        """Парсинг окремої статті"""
        item = NewsItem()

        # Основна інформація
        item["title"] = (
            response.css('h1[class*="Page-headline"]::text').get()
            or response.css('meta[property="og:title"]::attr(content)').get()
        )
        item["url"] = response.url
        item["source"] = "Associated Press"
        item["language"] = "en"

        # Контент
        content_blocks = response.css(
            'div[class*="RichTextStoryBody"] p::text, '
            'div[class*="Article"] p::text'
        ).getall()
        item["content"] = " ".join(content_blocks).strip() if content_blocks else None

        # Короткий опис
        item["summary"] = response.css('meta[property="og:description"]::attr(content)').get()

        # Зображення
        item["image_url"] = response.css('meta[property="og:image"]::attr(content)').get()

        # Автор
        authors = response.css('div[class*="Page-authors"] a::text, span[class*="byline"]::text').getall()
        if authors:
            # Очищаємо від "By" та інших слів
            clean_authors = []
            for author in authors:
                author = author.replace("By ", "").replace("by ", "").strip()
                if author and len(author) > 2:
                    clean_authors.append(author)
            item["author"] = ", ".join(clean_authors) if clean_authors else None
        else:
            item["author"] = None

        # Дата публікації
        date_str = response.css('meta[property="article:published_time"]::attr(content)').get()
        if not date_str:
            date_str = response.css('span[data-key="timestamp"] bsp-timestamp::attr(data-timestamp)').get()

        if date_str:
            try:
                # AP використовує ISO 8601 формат
                item["published_date"] = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
            except:
                item["published_date"] = None
        else:
            item["published_date"] = None

        # Категорія
        category = response.css('meta[property="article:section"]::attr(content)').get()
        if not category:
            if "/technology" in response.url:
                category = "Technology"
            elif "/business" in response.url:
                category = "Business"
            elif "/world-news" in response.url:
                category = "World"
            else:
                category = "News"
        item["category"] = category

        # Теги
        tags = response.css('div[class*="TagCloud"] a::text, meta[property="article:tag"]::attr(content)').getall()
        item["tags"] = [tag.strip() for tag in tags] if tags else []

        if item.get("title") and item.get("content"):
            yield item
