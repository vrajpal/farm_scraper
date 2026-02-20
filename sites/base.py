"""
Base interface for site-specific scrapers.
Defines the contract that all site scrapers must follow.
"""
from abc import ABC, abstractmethod
from typing import List, Optional
from urllib.parse import urlparse

from models.product import Product


class SiteScraper(ABC):
    """
    Interface for site-specific scrapers.
    
    Each site scraper must:
    1. Define which URLs it can handle
    2. Implement the scraping logic
    3. Parse product data from pages
    """
    
    # Domain this scraper handles (e.g., "farmrio.com")
    domain: str = ""
    
    # Human-readable site name
    site_name: str = ""
    
    @classmethod
    def can_handle(cls, url: str) -> bool:
        """
        Check if this scraper can handle the given URL.
        
        Args:
            url: URL to check
            
        Returns:
            True if this scraper can handle the URL
        """
        if not cls.domain:
            return False
        parsed = urlparse(url)
        return cls.domain in parsed.netloc
    
    @abstractmethod
    def scrape_collection(self, collection_url: str, limit: Optional[int] = None) -> List[Product]:
        """
        Scrape products from a collection/category page.
        
        Args:
            collection_url: URL of the collection page
            limit: Maximum number of products to scrape (None for all)
            
        Returns:
            List of Product objects
        """
        pass
    
    @abstractmethod
    def scrape_product(self, product_url: str) -> Optional[Product]:
        """
        Scrape detailed information from a single product page.
        
        Args:
            product_url: URL of the product detail page
            
        Returns:
            Product object or None if scraping fails
        """
        pass
    
    def normalize_url(self, url: str) -> str:
        """
        Normalize a URL (add scheme, remove tracking params, etc.)
        
        Args:
            url: URL to normalize
            
        Returns:
            Normalized URL
        """
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        return url
