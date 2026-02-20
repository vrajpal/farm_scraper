"""
Abstract base scraper with retry logic, error handling, and rate limiting.
All site-specific scrapers should inherit from this.
"""
import logging
import time
from abc import ABC, abstractmethod
from typing import List, Optional, TypeVar, Callable, Any
from functools import wraps
from datetime import datetime

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeout

from models.product import Product
from core.rate_limiter import RateLimiter, RateLimitConfig
from core.browser_manager import BrowserManager
from core.storage import StorageInterface, JSONStorage


# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


T = TypeVar('T')


def retry_on_failure(
    max_retries: int = 3,
    backoff_factor: float = 2.0,
    exceptions: tuple = (Exception, PlaywrightTimeout)
):
    """
    Decorator to retry a function with exponential backoff.
    
    Args:
        max_retries: Maximum number of retry attempts
        backoff_factor: Multiplier for delay between retries
        exceptions: Tuple of exceptions to catch and retry
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        def wrapper(*args, **kwargs) -> T:
            last_exception = None
            
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt < max_retries:
                        delay = backoff_factor ** attempt
                        logger.warning(
                            f"Attempt {attempt + 1}/{max_retries + 1} failed for {func.__name__}: {e}. "
                            f"Retrying in {delay:.1f}s..."
                        )
                        time.sleep(delay)
                    else:
                        logger.error(
                            f"All {max_retries + 1} attempts failed for {func.__name__}: {e}"
                        )
            
            raise last_exception
        return wrapper
    return decorator


class BaseScraper(ABC):
    """
    Abstract base class for all web scrapers.
    
    Provides:
    - Rate limiting per domain
    - Browser management with anti-bot measures
    - Retry logic with exponential backoff
    - Structured logging
    - Storage abstraction
    
    Subclasses must implement:
    - scrape() - Main scraping logic
    - parse_product() - Extract product data from a page
    """
    
    def __init__(
        self,
        storage: Optional[StorageInterface] = None,
        rate_limiter: Optional[RateLimiter] = None,
        headless: bool = True,
        proxy: Optional[dict] = None
    ):
        """
        Initialize the scraper.
        
        Args:
            storage: Storage backend (defaults to JSONStorage)
            rate_limiter: Rate limiter instance
            headless: Whether to run browser in headless mode
            proxy: Proxy configuration dict with 'server', 'username', 'password'
        """
        self.storage = storage or JSONStorage("./storage/products.jsonl")
        self.rate_limiter = rate_limiter or RateLimiter()
        self.headless = headless
        self.proxy = proxy
        
        # Will be initialized in context manager
        self._browser_manager: Optional[BrowserManager] = None
        self._page: Optional[Page] = None
        
        # Domain for rate limiting (set by subclass)
        self.domain: str = ""
        
        logger.info(f"Initialized {self.__class__.__name__} scraper")
    
    def __enter__(self):
        """Context manager entry - start browser."""
        self._browser_manager = BrowserManager(
            headless=self.headless,
            proxy=self.proxy
        )
        self._browser_manager.start()
        self._page = self._browser_manager.new_page()
        logger.info("Browser started")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - cleanup."""
        if self._browser_manager:
            self._browser_manager.close()
            logger.info("Browser closed")
    
    def _wait_for_rate_limit(self):
        """Apply rate limiting before making a request."""
        if self.domain:
            wait_time = self.rate_limiter.wait(self.domain)
            if wait_time > 0:
                logger.debug(f"Rate limited: waited {wait_time:.2f}s for {self.domain}")
    
    def _add_human_delay(self, min_seconds: float = 2.0, max_seconds: float = 4.0):
        """Add random delay to mimic human behavior."""
        delay = self._browser_manager.random_delay(min_seconds, max_seconds)
        logger.debug(f"Added human-like delay: {delay:.2f}s")
    
    @retry_on_failure(max_retries=3, backoff_factor=2.0)
    def navigate(self, url: str, wait_for_selector: Optional[str] = None):
        """
        Navigate to URL with rate limiting and retry logic.
        
        Args:
            url: URL to navigate to
            wait_for_selector: CSS selector to wait for after navigation
        """
        self._wait_for_rate_limit()
        
        logger.info(f"Navigating to: {url}")
        self._page.goto(url, wait_until="domcontentloaded")
        
        # Add human-like delay
        self._add_human_delay(1.5, 3.0)
        
        if wait_for_selector:
            logger.debug(f"Waiting for selector: {wait_for_selector}")
            self._page.wait_for_selector(wait_for_selector, timeout=10000)
        
        logger.info(f"Successfully loaded: {url}")
    
    def scroll_to_load(self, scroll_pause: float = 1.0, max_scrolls: int = 10):
        """
        Scroll down to load lazy-loaded content.
        
        Args:
            scroll_pause: Seconds to pause between scrolls
            max_scrolls: Maximum number of scroll actions
        """
        logger.info(f"Scrolling to load content (max {max_scrolls} scrolls)")
        
        for i in range(max_scrolls):
            # Get current scroll position
            previous_height = self._page.evaluate("document.body.scrollHeight")
            
            # Scroll down
            self._page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            time.sleep(scroll_pause)
            
            # Check if we've reached the bottom
            new_height = self._page.evaluate("document.body.scrollHeight")
            if new_height == previous_height:
                logger.info(f"Reached end of page after {i + 1} scrolls")
                break
        
        self._add_human_delay(1.0, 2.0)
    
    @abstractmethod
    def scrape(self, **kwargs) -> List[Product]:
        """
        Main scraping method. Must be implemented by subclasses.
        
        Returns:
            List of scraped Product objects
        """
        pass
    
    @abstractmethod
    def parse_product(self, element: Any) -> Optional[Product]:
        """
        Parse a single product from a page element.
        Must be implemented by subclasses.
        
        Args:
            element: Page element or URL containing product data
            
        Returns:
            Product object or None if parsing fails
        """
        pass
    
    def save_product(self, product: Product):
        """Save a single product to storage."""
        self.storage.save(product)
        logger.info(f"Saved product: {product.name[:50]}...")
    
    def save_products(self, products: List[Product]):
        """Save multiple products to storage."""
        if products:
            self.storage.save_many(products)
            logger.info(f"Saved {len(products)} products")
