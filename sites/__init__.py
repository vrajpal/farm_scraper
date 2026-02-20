"""
Sites module for scraper implementations.
"""
from sites.base import SiteScraper
from sites.farmrio import FarmRioScraper
from sites.registry import ScraperRegistry, get_registry

__all__ = [
    "SiteScraper",
    "FarmRioScraper", 
    "ScraperRegistry",
    "get_registry"
]
