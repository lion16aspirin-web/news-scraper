import scrapy
import feedparser
from datetime import datetime
from news_scraper.items import NewsItem
import pytz


class RSSSpider(scrapy.Spider):
    """Універсальний спайдер для RSS feeds"""

    name = "rss_feed"

    # Список RSS feeds для парсингу
    # Можна додати будь-які RSS стрічки
    RSS_FEEDS = [
        # Українські джерела
        "https://www.pravda.com.ua/rss/",
        "https://news.liga.net/xml/news.xml",
        "https://24tv.ua/rss/all.xml",
        # Міжнародні технологічні
        "https://techcrunch.com/feed/",
        "https://www.wired.com/feed/rss",
        "https://feeds.bbci.co.uk/news/technology/rss.xml",
        # Можна додати більше RSS feeds тут
    ]

    def start_requests(self):
        """Генерація запитів до RSS feeds"""
        for feed_url in self.RSS_FEEDS:
            yield scrapy.Request(
                feed_url,
                callback=self.parse_rss,
                meta={"feed_url": feed_url},
                dont_filter=True,
            )

    def parse_rss(self, response):
        """Парсинг RSS стрічки"""
        feed_url = response.meta.get("feed_url")

        try:
            # Парсинг RSS використовуючи feedparser
            feed = feedparser.parse(response.text)

            # Визначаємо джерело з назви feed
            source = feed.feed.get("title", self.extract_domain(feed_url))

            # Парсинг кожного запису в RSS
            for entry in feed.entries:
                item = NewsItem()

                # Основна інформація
                item["title"] = entry.get("title", "")
                item["url"] = entry.get("link", "")
                item["source"] = source

                # Контент
                # RSS може містити summary, description або content
                content = None
                if hasattr(entry, "content") and entry.content:
                    content = entry.content[0].get("value", "")
                elif hasattr(entry, "description"):
                    content = entry.get("description", "")
                elif hasattr(entry, "summary"):
                    content = entry.get("summary", "")

                # Очищаємо HTML теги якщо є
                if content:
                    item["content"] = self.clean_html(content)
                else:
                    item["content"] = None

                # Короткий опис
                item["summary"] = entry.get("summary", "")

                # Зображення
                image_url = None
                if hasattr(entry, "media_content") and entry.media_content:
                    image_url = entry.media_content[0].get("url")
                elif hasattr(entry, "media_thumbnail") and entry.media_thumbnail:
                    image_url = entry.media_thumbnail[0].get("url")
                elif hasattr(entry, "enclosures") and entry.enclosures:
                    for enclosure in entry.enclosures:
                        if "image" in enclosure.get("type", ""):
                            image_url = enclosure.get("href")
                            break
                item["image_url"] = image_url

                # Автор
                item["author"] = entry.get("author", None)

                # Дата публікації
                published_date = None
                if hasattr(entry, "published_parsed") and entry.published_parsed:
                    try:
                        published_date = datetime(*entry.published_parsed[:6], tzinfo=pytz.UTC)
                    except:
                        pass
                elif hasattr(entry, "updated_parsed") and entry.updated_parsed:
                    try:
                        published_date = datetime(*entry.updated_parsed[:6], tzinfo=pytz.UTC)
                    except:
                        pass
                item["published_date"] = published_date

                # Категорія та теги
                categories = []
                if hasattr(entry, "tags"):
                    categories = [tag.get("term", "") for tag in entry.tags]

                item["category"] = categories[0] if categories else None
                item["tags"] = categories

                # Визначаємо мову
                item["language"] = self.detect_language(source)

                if item.get("title") and item.get("url"):
                    yield item

        except Exception as e:
            self.logger.error(f"Error parsing RSS feed {feed_url}: {e}")

    def extract_domain(self, url):
        """Витягування домену з URL"""
        try:
            from urllib.parse import urlparse

            parsed = urlparse(url)
            domain = parsed.netloc.replace("www.", "")
            return domain.split(".")[0].capitalize()
        except:
            return "Unknown"

    def clean_html(self, text):
        """Очищення HTML тегів з тексту"""
        try:
            from scrapy.utils.markup import remove_tags

            return remove_tags(text).strip()
        except:
            return text

    def detect_language(self, source):
        """Визначення мови на основі джерела"""
        ukrainian_sources = ["Pravda", "Liga", "24tv"]
        for ukr_source in ukrainian_sources:
            if ukr_source.lower() in source.lower():
                return "uk"
        return "en"
