"""Amazon store scraper."""

from amazon_store_scraper.config.settings import DEFAULT_SETTINGS
from amazon_store_scraper.crawler.batch_crawler import enrich_records_by_asin

__all__ = ["DEFAULT_SETTINGS", "enrich_records_by_asin"]
