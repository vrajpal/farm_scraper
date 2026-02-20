"""
Core module with scraping infrastructure.
"""
from core.base_scraper import BaseScraper, retry_on_failure
from core.browser_manager import BrowserManager
from core.rate_limiter import RateLimiter, RateLimitConfig, TokenBucket
from core.storage import StorageInterface, JSONStorage, PostgresStorage

__all__ = [
    "BaseScraper",
    "retry_on_failure",
    "BrowserManager",
    "RateLimiter",
    "RateLimitConfig",
    "TokenBucket",
    "StorageInterface",
    "JSONStorage",
    "PostgresStorage"
]
