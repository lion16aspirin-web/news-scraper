import scrapy


class NewsItem(scrapy.Item):
    """Структура даних для новини"""

    # Основна інформація
    title = scrapy.Field()
    url = scrapy.Field()
    source = scrapy.Field()
    category = scrapy.Field()

    # Контент
    content = scrapy.Field()
    summary = scrapy.Field()

    # Медіа
    image_url = scrapy.Field()
    image_urls = scrapy.Field()
    images = scrapy.Field()

    # Метадані
    author = scrapy.Field()
    published_date = scrapy.Field()
    scraped_date = scrapy.Field()

    # Додаткова інформація
    tags = scrapy.Field()
    language = scrapy.Field()
