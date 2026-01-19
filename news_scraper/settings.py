import os
from dotenv import load_dotenv

load_dotenv()

# Scrapy settings for news_scraper project
BOT_NAME = "news_scraper"

SPIDER_MODULES = ["news_scraper.spiders"]
NEWSPIDER_MODULE = "news_scraper.spiders"

# Crawl responsibly by identifying yourself (and your website) on the user-agent
USER_AGENT = os.getenv("USER_AGENT", "Mozilla/5.0 (compatible; NewsBot/1.0)")

# Obey robots.txt rules
ROBOTSTXT_OBEY = True

# Configure maximum concurrent requests performed by Scrapy
CONCURRENT_REQUESTS = int(os.getenv("CONCURRENT_REQUESTS", 16))

# Configure a delay for requests for the same website
DOWNLOAD_DELAY = int(os.getenv("DOWNLOAD_DELAY", 2))

# Disable cookies (enabled by default)
COOKIES_ENABLED = False

# Disable Telemetry
TELNETCONSOLE_ENABLED = False

# Override the default request headers
DEFAULT_REQUEST_HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "uk,en",
}

# Enable or disable spider middlewares
SPIDER_MIDDLEWARES = {
    "news_scraper.middlewares.NewsScraperSpiderMiddleware": 543,
}

# Enable or disable downloader middlewares
DOWNLOADER_MIDDLEWARES = {
    "news_scraper.middlewares.NewsScraperDownloaderMiddleware": 543,
}

# Enable or disable extensions
# EXTENSIONS = {
#    "scrapy.extensions.telnet.TelnetConsole": None,
# }

# Configure item pipelines
ITEM_PIPELINES = {
    "news_scraper.pipelines.DateProcessingPipeline": 100,
    "news_scraper.pipelines.DuplicatesPipeline": 200,
    "news_scraper.pipelines.DatabasePipeline": 300,
    "news_scraper.vector_pipeline.VectorDatabasePipeline": 400,  # Vector DB для RAG
}

# Database settings (PostgreSQL/MySQL для структурованих даних)
DB_TYPE = os.getenv("DB_TYPE", "postgresql")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", 5432))
DB_NAME = os.getenv("DB_NAME", "news_db")
DB_USER = os.getenv("DB_USER", "")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")

# Vector Database settings (для RAG агента)
VECTOR_DB_TYPE = os.getenv("VECTOR_DB_TYPE", "chromadb")  # chromadb, pinecone, qdrant
VECTOR_COLLECTION_NAME = os.getenv("VECTOR_COLLECTION_NAME", "news_collection")

# AutoThrottle settings
AUTOTHROTTLE_ENABLED = True
AUTOTHROTTLE_START_DELAY = 1
AUTOTHROTTLE_MAX_DELAY = 10
AUTOTHROTTLE_TARGET_CONCURRENCY = 1.0

# Enable showing throttling stats
AUTOTHROTTLE_DEBUG = False

# Enable and configure HTTP caching
HTTPCACHE_ENABLED = True
HTTPCACHE_EXPIRATION_SECS = 0
HTTPCACHE_DIR = "httpcache"
HTTPCACHE_IGNORE_HTTP_CODES = []
HTTPCACHE_STORAGE = "scrapy.extensions.httpcache.FilesystemCacheStorage"

# Set settings whose default value is deprecated
REQUEST_FINGERPRINTER_IMPLEMENTATION = "2.7"
TWISTED_REACTOR = "twisted.internet.asyncioreactor.AsyncioSelectorReactor"
FEED_EXPORT_ENCODING = "utf-8"
