"""
Site registry for dynamic scraper discovery.
Automatically finds and registers all available site scrapers.
"""
import logging
from typing import List, Type, Optional
from urllib.parse import urlparse

from sites.base import SiteScraper
from sites.farmrio import FarmRioScraper


logger = logging.getLogger(__name__)


class ScraperRegistry:
    """
    Registry that manages all available site scrapers.
    
    Usage:
        registry = ScraperRegistry()
        scraper_class = registry.get_scraper_for_url("https://farmrio.com/collections/sale")
        scraper = scraper_class()
    """
    
    def __init__(self):
        self._scrapers: List[Type[SiteScraper]] = []
        self._register_builtin_scrapers()
    
    def _register_builtin_scrapers(self):
        """Register all built-in scrapers."""
        # Add new scrapers here as they're implemented
        self.register(FarmRioScraper)
        logger.info(f"Registered {len(self._scrapers)} scrapers")
    
    def register(self, scraper_class: Type[SiteScraper]):
        """
        Register a new scraper class.
        
        Args:
            scraper_class: Class that implements SiteScraper interface
        """
        if not issubclass(scraper_class, SiteScraper):
            raise ValueError(f"Scraper must implement SiteScraper interface: {scraper_class}")
        
        if scraper_class not in self._scrapers:
            self._scrapers.append(scraper_class)
            logger.info(f"Registered scraper: {scraper_class.site_name or scraper_class.__name__}")
    
    def get_scraper_for_url(self, url: str) -> Optional[Type[SiteScraper]]:
        """
        Find the appropriate scraper for a given URL.
        
        Args:
            url: URL to scrape
            
        Returns:
            Scraper class or None if no scraper can handle the URL
        """
        for scraper_class in self._scrapers:
            if scraper_class.can_handle(url):
                return scraper_class
        
        logger.warning(f"No scraper found for URL: {url}")
        return None
    
    def get_scraper_by_name(self, name: str) -> Optional[Type[SiteScraper]]:
        """
        Find a scraper by its site name or class name.
        
        Args:
            name: Site name (e.g., "Farm Rio") or class name (e.g., "farmrio")
            
        Returns:
            Scraper class or None if not found
        """
        name_lower = name.lower().replace(' ', '')
        
        for scraper_class in self._scrapers:
            # Check site name
            if scraper_class.site_name and scraper_class.site_name.lower().replace(' ', '') == name_lower:
                return scraper_class
            # Check class name
            if scraper_class.__name__.lower() == name_lower:
                return scraper_class
            # Check domain
            if scraper_class.domain and scraper_class.domain.lower() == name_lower:
                return scraper_class
        
        logger.warning(f"No scraper found with name: {name}")
        return None
    
    def list_scrapers(self) -> List[dict]:
        """
        Get a list of all registered scrapers.
        
        Returns:
            List of dicts with scraper info (name, domain, class)
        """
        return [
            {
                "name": scraper.site_name or scraper.__name__,
                "domain": scraper.domain,
                "class": scraper.__name__
            }
            for scraper in self._scrapers
        ]
    
    def __len__(self) -> int:
        """Return number of registered scrapers."""
        return len(self._scrapers)


# Singleton instance for global access
_registry = None


def get_registry() -> ScraperRegistry:
    """Get the global scraper registry (singleton)."""
    global _registry
    if _registry is None:
        _registry = ScraperRegistry()
    return _registry
