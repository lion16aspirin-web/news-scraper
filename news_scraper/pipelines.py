from datetime import datetime
import pytz
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from itemadapter import ItemAdapter

Base = declarative_base()


class NewsArticle(Base):
    """SQLAlchemy модель для новин"""

    __tablename__ = "news_articles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(500), nullable=False)
    url = Column(String(1000), unique=True, nullable=False)
    source = Column(String(100), nullable=False)
    category = Column(String(100))
    content = Column(Text)
    summary = Column(Text)
    image_url = Column(String(1000))
    author = Column(String(200))
    published_date = Column(DateTime)
    scraped_date = Column(DateTime, nullable=False)
    tags = Column(Text)  # JSON string
    language = Column(String(10))


class DateProcessingPipeline:
    """Обробка дат перед збереженням"""

    def process_item(self, item, spider):
        adapter = ItemAdapter(item)

        # Додаємо час скрапінгу
        adapter["scraped_date"] = datetime.now(pytz.UTC)

        # Конвертуємо теги в строку якщо є
        if adapter.get("tags") and isinstance(adapter["tags"], list):
            adapter["tags"] = ",".join(adapter["tags"])

        return item


class DuplicatesPipeline:
    """Фільтрація дублікатів по URL"""

    def __init__(self):
        self.urls_seen = set()

    def process_item(self, item, spider):
        adapter = ItemAdapter(item)
        url = adapter["url"]

        if url in self.urls_seen:
            spider.logger.info(f"Duplicate item found: {url}")
            return None
        else:
            self.urls_seen.add(url)
            return item


class DatabasePipeline:
    """Збереження новин в базу даних (PostgreSQL або MySQL)"""

    def __init__(self, db_type, db_host, db_port, db_name, db_user, db_password):
        self.db_type = db_type
        self.db_host = db_host
        self.db_port = db_port
        self.db_name = db_name
        self.db_user = db_user
        self.db_password = db_password
        self.engine = None
        self.Session = None

    @classmethod
    def from_crawler(cls, crawler):
        return cls(
            db_type=crawler.settings.get("DB_TYPE"),
            db_host=crawler.settings.get("DB_HOST"),
            db_port=crawler.settings.get("DB_PORT"),
            db_name=crawler.settings.get("DB_NAME"),
            db_user=crawler.settings.get("DB_USER"),
            db_password=crawler.settings.get("DB_PASSWORD"),
        )

    def open_spider(self, spider):
        """Підключення до бази даних при старті спайдера"""
        if self.db_type == "postgresql":
            connection_string = f"postgresql://{self.db_user}:{self.db_password}@{self.db_host}:{self.db_port}/{self.db_name}"
        elif self.db_type == "mysql":
            connection_string = f"mysql+mysqlconnector://{self.db_user}:{self.db_password}@{self.db_host}:{self.db_port}/{self.db_name}"
        else:
            spider.logger.error(f"Unsupported database type: {self.db_type}")
            return

        try:
            self.engine = create_engine(connection_string, echo=False)
            Base.metadata.create_all(self.engine)
            self.Session = sessionmaker(bind=self.engine)
            spider.logger.info(f"Connected to {self.db_type} database: {self.db_name}")
        except Exception as e:
            spider.logger.error(f"Database connection error: {e}")
            raise

    def close_spider(self, spider):
        """Закриття з'єднання з БД"""
        if self.engine:
            self.engine.dispose()
            spider.logger.info("Database connection closed")

    def process_item(self, item, spider):
        """Збереження новини в БД"""
        if not self.Session:
            spider.logger.warning("Database session not initialized")
            return item

        session = self.Session()
        adapter = ItemAdapter(item)

        try:
            # Перевіряємо чи існує стаття з таким URL
            existing = (
                session.query(NewsArticle)
                .filter_by(url=adapter.get("url"))
                .first()
            )

            if existing:
                spider.logger.info(f"Article already exists in DB: {adapter.get('url')}")
                session.close()
                return item

            # Створюємо новий запис
            article = NewsArticle(
                title=adapter.get("title", ""),
                url=adapter.get("url", ""),
                source=adapter.get("source", ""),
                category=adapter.get("category"),
                content=adapter.get("content"),
                summary=adapter.get("summary"),
                image_url=adapter.get("image_url"),
                author=adapter.get("author"),
                published_date=adapter.get("published_date"),
                scraped_date=adapter.get("scraped_date"),
                tags=adapter.get("tags"),
                language=adapter.get("language"),
            )

            session.add(article)
            session.commit()
            spider.logger.info(f"Saved to database: {adapter.get('title')}")

        except Exception as e:
            session.rollback()
            spider.logger.error(f"Error saving to database: {e}")
        finally:
            session.close()

        return item
