"""
Farm Rio scraper implementation.
Handles the specific structure of farmrio.com product pages.
"""
import re
import logging
from typing import List, Optional
from urllib.parse import urljoin, urlparse

from playwright.sync_api import Page, Locator, TimeoutError as PlaywrightTimeout

from models.product import Product
from core.base_scraper import BaseScraper
from sites.base import SiteScraper


logger = logging.getLogger(__name__)


class FarmRioScraper(BaseScraper, SiteScraper):
    """
    Scraper for Farm Rio (farmrio.com).
    
    Handles:
    - Sale collection pages
    - Product detail pages with size/fabric/care info
    - Dynamic content loading
    
    Note: Farm Rio uses Shopify, so selectors are based on common
    Shopify class names and structure. May need adjustment if they
    change their theme.
    """
    
    domain = "farmrio.com"
    site_name = "Farm Rio"
    
    # CSS Selectors for Farm Rio (updated for current site structure)
    SELECTORS = {
        # Collection page selectors
        "product_grid": ".product-grid, .grid--uniform, [data-section-type='collection'], .collection-grid",
        "product_card": ".product-card, .grid__item, .product-item, [data-test-id='collection-product-card']",
        "product_link": "a[href*='/products/']",
        "product_name": ".product-card__title, .product-title, h3, .grid-view-item__title",
        "product_price": ".price, .product-price, .money",
        "product_original_price": ".price__compare, .compare-price, .was-price",

        # Product detail page selectors - more comprehensive for Farm Rio
        "product_title": "h1.product__title, h1[data-testid='product-title'], .product-single__title, h1.product-title, h1, [data-product-title]",
        "product_price_current": "[data-test-id='sale-price'], .price-item--sale, .price--sale, .price__sale, .product-price--sale",
        "product_price_original": "[data-test-id='sale-compare_at_price'], .price-item--regular, .price__compare, .compare-price, .was-price, .price--compare",
        "size_options": ".product-form__input--size input[data-test-id^='variant-input-']",
        "size_labels": ".product-form__input--size [data-test-id^='variant-label-']",
        "fabric_section": ".composition-content",
        "care_section": ".care-content",
        "sku": ".product__sku, .product-sku, [data-sku], .variant-sku, [data-testid='product-sku']",
        "product_image": ".product__media-image, .product__media img, img[srcset*='farmrio.com'], img[src*='farmrio.com'], .product__image img, .product-single__media img, [data-media-id] img, .product-gallery__image img",
    }
    
    # Social media domains to exclude from product URLs
    EXCLUDED_DOMAINS = [
        'facebook.com', 'fb.com',
        'twitter.com', 'x.com',
        'instagram.com',
        'pinterest.com',
        'linkedin.com',
        'tiktok.com',
        'snapchat.com',
        'youtube.com',
        'whatsapp.com',
    ]
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Set domain for rate limiting
        self.domain = self.__class__.domain
        # Configure rate limits for Farm Rio
        from core.rate_limiter import RateLimitConfig
        self.rate_limiter.set_domain_config(
            self.domain,
            RateLimitConfig(
                requests_per_minute=10,  # Conservative: 10 req/min
                burst_size=3,
                min_delay=3.0,  # At least 3 seconds between requests
                max_delay=6.0   # Up to 6 seconds for human-like behavior
            )
        )
    
    def scrape_collection(self, collection_url: str, limit: Optional[int] = 20) -> List[Product]:
        """
        Scrape products from a Farm Rio collection page.
        
        Args:
            collection_url: URL of the collection (e.g., /collections/sale)
            limit: Maximum number of products to scrape
            
        Returns:
            List of Product objects
        """
        logger.info(f"Starting to scrape Farm Rio collection: {collection_url}")
        
        products = []
        product_urls = []
        
        try:
            # Navigate to collection page
            self.navigate(collection_url)
            
            # Wait for page to be ready (use load event instead of networkidle)
            self._page.wait_for_load_state("load", timeout=60000)
            self._add_human_delay(3.0, 5.0)
            
            # Scroll to load all products (handles infinite scroll)
            self._scroll_to_load_all()
            
            # Extract product URLs from the page
            product_urls = self._extract_product_urls()
            logger.info(f"Found {len(product_urls)} product URLs on collection page")
            
            if not product_urls:
                logger.warning("No product URLs found. The site structure may have changed or selectors need updating.")
                return products
            
            # Apply limit if specified
            if limit and len(product_urls) > limit:
                product_urls = product_urls[:limit]
                logger.info(f"Limited to first {limit} products")
            
            # Scrape each product detail page
            for i, product_url in enumerate(product_urls, 1):
                logger.info(f"Scraping product {i}/{len(product_urls)}: {product_url}")
                
                try:
                    product = self.scrape_product(product_url)
                    if product:
                        products.append(product)
                        self.save_product(product)
                        logger.info(f"✓ Successfully scraped: {product.name[:60]}...")
                    else:
                        logger.warning(f"✗ Failed to parse product: {product_url}")
                
                except Exception as e:
                    logger.error(f"Error scraping product {product_url}: {e}")
                    continue
                
                # Add delay between products (except after last one)
                if i < len(product_urls):
                    self._add_human_delay(3.0, 5.0)
        
        except Exception as e:
            logger.error(f"Error scraping collection: {e}")
        
        logger.info(f"Completed scraping {len(products)} products from Farm Rio")
        return products
    
    def scrape_product(self, product_url: str) -> Optional[Product]:
        """
        Scrape detailed product information from a product page.
        
        Args:
            product_url: URL of the product detail page
            
        Returns:
            Product object or None if scraping fails
        """
        try:
            # Navigate to product page (no body wait, use load state instead)
            self.navigate(product_url)
            # Wait for page load with longer timeout
            self._page.wait_for_load_state("load", timeout=60000)
            self._add_human_delay(2.0, 4.0)
            
            # Extract all product data
            name = self._extract_name()
            if not name:
                logger.warning(f"Could not extract product name from {product_url}")
                return None
            
            sku = self._extract_sku()
            current_price = self._extract_current_price()
            original_price = self._extract_original_price()
            sizes = self._extract_sizes()
            fabric = self._extract_fabric_composition()
            care = self._extract_care_instructions()
            image_url = self._extract_product_image()
            
            return Product(
                name=name,
                sku=sku or "",
                url=product_url,
                image_url=image_url,
                original_price=original_price,
                current_price=current_price or 0.0,
                available_sizes=sizes,
                fabric_composition=fabric,
                care_instructions=care,
                source_site=self.site_name
            )
        
        except Exception as e:
            logger.error(f"Error in scrape_product for {product_url}: {e}")
            return None
    
    def _is_valid_product_url(self, url: str) -> bool:
        """Check if URL is a valid product URL (not social media)."""
        url_lower = url.lower()
        return not any(domain in url_lower for domain in self.EXCLUDED_DOMAINS)
    
    def _extract_product_urls(self) -> List[str]:
        """Extract all product URLs from the current collection page."""
        urls = []
        
        try:
            # Find all product links directly (no wait needed, page is already loaded)
            links = self._page.locator(self.SELECTORS["product_link"]).all()
            page_url = self._page.url
            
            logger.info(f"Found {len(links)} raw product links on page")
            
            for link in links:
                try:
                    href = link.get_attribute("href")
                    if href:
                        # Normalize URL
                        full_url = urljoin(page_url, href)
                        # Remove query params and anchors
                        parsed = urlparse(full_url)
                        clean_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
                        
                        # Filter out social media URLs
                        if not self._is_valid_product_url(clean_url):
                            logger.debug(f"Skipping social media URL: {clean_url}")
                            continue
                        
                        # Avoid duplicates
                        if clean_url not in urls:
                            urls.append(clean_url)
                except Exception as e:
                    logger.debug(f"Error processing link: {e}")
                    continue
        
        except Exception as e:
            logger.error(f"Error extracting product URLs: {e}")
        
        return urls
    
    def _scroll_to_load_all(self):
        """Scroll down to load all lazy-loaded products."""
        logger.info("Scrolling to load all products...")
        
        previous_count = 0
        scroll_attempts = 0
        max_attempts = 20
        
        while scroll_attempts < max_attempts:
            # Scroll to bottom
            try:
                self._page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            except Exception as e:
                logger.debug(f"Scroll error (may be normal): {e}")
                break
            self._add_human_delay(1.0, 2.0)
            
            # Count current products
            try:
                # Use count() which is more efficient than all() for just counting
                current_count = self._page.locator(self.SELECTORS["product_card"]).count()
            except Exception as e:
                logger.debug(f"Error counting products: {e}")
                current_count = previous_count  # Keep previous count on error
            
            # Check if new products were loaded
            if current_count > previous_count:
                previous_count = current_count
                scroll_attempts = 0  # Reset counter
                logger.debug(f"Loaded {current_count} products so far...")
            else:
                scroll_attempts += 1
        
        logger.info(f"Finished scrolling. Found {previous_count} products total.")
    
    def _extract_name(self) -> Optional[str]:
        """Extract product name from the page with multiple fallback strategies."""
        try:
            # Strategy 1: Try CSS selectors
            name_elem = self._page.locator(self.SELECTORS["product_title"]).first
            if name_elem.count() > 0:
                name = name_elem.text_content()
                if name and name.strip():
                    return name.strip()
        except Exception as e:
            logger.debug(f"Selector strategy failed: {e}")
        
        try:
            # Strategy 2: Try any h1 element
            h1_elem = self._page.locator("h1").first
            if h1_elem.count() > 0:
                name = h1_elem.text_content()
                if name and name.strip():
                    return name.strip()
        except:
            pass
        
        try:
            # Strategy 3: Extract from page title
            page_title = self._page.title()
            # Remove site name (e.g., " | Farm Rio")
            if " | " in page_title:
                return page_title.split(" | ")[0].strip()
            return page_title.strip()
        except:
            pass
        
        return None
    
    def _extract_sku(self) -> Optional[str]:
        """Extract product SKU from the page."""
        try:
            # Try to find SKU element
            sku_elem = self._page.locator(self.SELECTORS["sku"]).first
            if sku_elem.is_visible():
                return sku_elem.text_content().strip()
            
            # Alternative: extract from URL
            url = self._page.url
            match = re.search(r'/products/([^/?]+)', url)
            if match:
                return match.group(1)
        except:
            pass
        return None
    
    def _extract_current_price(self) -> Optional[float]:
        """Extract current/sale price from the page."""
        try:
            # Strategy 1: Try data attribute directly (cleanest)
            price_elem = self._page.locator("[data-test-id='sale-price']").first
            if price_elem.count() > 0:
                price = price_elem.get_attribute("data-test-sale-price")
                if price:
                    return float(price)
            
            # Strategy 2: Try sale price selectors
            for selector in self.SELECTORS["product_price_current"].split(", "):
                try:
                    price_elem = self._page.locator(selector).first
                    if price_elem.count() > 0:
                        price_text = price_elem.text_content()
                        if price_text:
                            price = self._parse_price(price_text.strip())
                            if price and price < 10000:
                                return price
                except:
                    continue
            
            # Strategy 3: Fallback to regular price selectors
            for selector in self.SELECTORS["product_price"].split(", "):
                try:
                    price_elem = self._page.locator(selector).first
                    if price_elem.count() > 0:
                        price_text = price_elem.text_content()
                        if price_text:
                            price = self._parse_price(price_text.strip())
                            if price and price < 10000:
                                return price
                except:
                    continue
        except Exception as e:
            logger.debug(f"Error extracting current price: {e}")
        return None
    
    def _extract_original_price(self) -> Optional[float]:
        """Extract original/compare-at price if product is on sale."""
        try:
            # Strategy 1: Try data attribute directly
            price_elem = self._page.locator("[data-test-id='sale-compare_at_price']").first
            if price_elem.count() > 0:
                price = price_elem.get_attribute("data-test-sale-compare_at_price")
                if price:
                    return float(price)
            
            # Strategy 2: Try regular selectors
            for selector in self.SELECTORS["product_price_original"].split(", "):
                try:
                    price_elem = self._page.locator(selector).first
                    if price_elem.count() > 0:
                        price_text = price_elem.text_content()
                        if price_text:
                            price = self._parse_price(price_text.strip())
                            if price and price < 10000:
                                return price
                except:
                    continue
        except Exception as e:
            logger.debug(f"Error extracting original price: {e}")
        return None
    
    def _extract_sizes(self) -> List[str]:
        """Extract available sizes from the page."""
        sizes = []
        try:
            # Try to find size inputs
            size_inputs = self._page.locator(self.SELECTORS["size_options"]).all()
            for input_elem in size_inputs:
                size_val = input_elem.get_attribute("value") or input_elem.input_value()
                if size_val and size_val not in sizes:
                    sizes.append(size_val)
            
            # Alternative: try size labels
            if not sizes:
                size_labels = self._page.locator(self.SELECTORS["size_labels"]).all()
                for label in size_labels:
                    size_text = label.text_content().strip()
                    if size_text and size_text not in sizes:
                        sizes.append(size_text)
        except:
            pass
        return sizes
    
    def _extract_fabric_composition(self) -> Optional[str]:
        """Extract fabric/material composition from product page."""
        try:
            fabric_elem = self._page.locator(self.SELECTORS["fabric_section"]).first
            if fabric_elem.count() > 0:
                text = fabric_elem.text_content()
                if text:
                    return text.strip()
        except Exception as e:
            logger.debug(f"Error extracting fabric composition: {e}")
        return None
    
    def _extract_care_instructions(self) -> List[str]:
        """Extract care/washing instructions from product page."""
        try:
            care_elem = self._page.locator(self.SELECTORS["care_section"]).first
            if care_elem.count() > 0:
                text = care_elem.text_content()
                if text:
                    # Split by common delimiters and clean up
                    instructions = [s.strip() for s in re.split(r'[;,]', text) if s.strip()]
                    return instructions[:10]  # Limit to 10 instructions
        except Exception as e:
            logger.debug(f"Error extracting care instructions: {e}")
        return []

    def _extract_product_image(self) -> Optional[str]:
        """Extract product image URL from the page."""
        try:
            # Try the primary media image first (most reliable)
            try:
                img_elem = self._page.locator(".product__media-image").first
                if img_elem.count() > 0:
                    # Try srcset first for higher resolution
                    srcset = img_elem.get_attribute("srcset")
                    if srcset:
                        # Parse srcset to get the largest image
                        # Format: "url1 size1, url2 size2, url3 size3"
                        sources = [s.strip() for s in srcset.split(",")]
                        if sources:
                            # Get the last (usually largest) image
                            largest = sources[-1].split(" ")[0]
                            if largest:
                                # Handle protocol-relative URLs (//domain.com/path)
                                if largest.startswith("//"):
                                    largest = "https:" + largest
                                return urljoin(self._page.url, largest)

                    # Fallback to src attribute
                    src = img_elem.get_attribute("src")
                    if src:
                        # Handle protocol-relative URLs
                        if src.startswith("//"):
                            src = "https:" + src
                        return urljoin(self._page.url, src)
            except:
                pass

            # Try other selectors if primary fails
            for selector in self.SELECTORS["product_image"].split(", "):
                if ".product__media-image" in selector:
                    continue  # Already tried above
                try:
                    img_elem = self._page.locator(selector).first
                    if img_elem.count() > 0:
                        # Try srcset first (usually contains higher resolution image)
                        srcset = img_elem.get_attribute("srcset")
                        if srcset:
                            sources = [s.strip() for s in srcset.split(",")]
                            if sources:
                                largest = sources[-1].split(" ")[0]
                                if largest:
                                    if largest.startswith("//"):
                                        largest = "https:" + largest
                                    return urljoin(self._page.url, largest)

                        # Fallback to src attribute
                        src = img_elem.get_attribute("src")
                        if src:
                            if src.startswith("//"):
                                src = "https:" + src
                            return urljoin(self._page.url, src)

                        # Try data-src for lazy-loaded images
                        data_src = img_elem.get_attribute("data-src")
                        if data_src:
                            if data_src.startswith("//"):
                                data_src = "https:" + data_src
                            return urljoin(self._page.url, data_src)
                except:
                    continue
        except Exception as e:
            logger.debug(f"Error extracting product image: {e}")
        return None

    def _parse_price(self, price_text: str) -> Optional[float]:
        """Parse price text to float, handling various formats."""
        if not price_text:
            return None
        
        # Remove currency symbols and whitespace
        price_text = re.sub(r'[^\d.,]', '', price_text)
        
        # Handle different decimal/thousands separators
        if ',' in price_text and '.' in price_text:
            # Format: 1.234,56 (European) or 1,234.56 (US)
            if price_text.rfind(',') > price_text.rfind('.'):
                price_text = price_text.replace('.', '').replace(',', '.')
            else:
                price_text = price_text.replace(',', '')
        elif ',' in price_text:
            # Could be decimal separator (US: $10,99) or thousands (US: $1,000)
            parts = price_text.split(',')
            if len(parts[-1]) == 2:  # Likely decimal
                price_text = price_text.replace(',', '.')
            else:
                price_text = price_text.replace(',', '')
        
        try:
            return float(price_text) if price_text else None
        except ValueError:
            return None
    
    # Abstract method implementations required by BaseScraper
    
    def scrape(self, **kwargs) -> List[Product]:
        """
        Main scraping method required by BaseScraper.
        Delegates to scrape_collection with default URL.
        
        Args:
            **kwargs: Optional arguments (url, limit)
            
        Returns:
            List of Product objects
        """
        url = kwargs.get('url', 'https://farmrio.com/collections/sale')
        limit = kwargs.get('limit', 20)
        return self.scrape_collection(url, limit=limit)
    
    def parse_product(self, element) -> Optional[Product]:
        """
        Parse a product from an element (required by BaseScraper).
        For Farm Rio, we use scrape_product() with URLs instead.
        
        Args:
            element: A page element or URL string
            
        Returns:
            Product object or None
        """
        # If element is a string (URL), use scrape_product
        if isinstance(element, str):
            return self.scrape_product(element)
        
        # Otherwise, try to extract URL from element
        try:
            if hasattr(element, 'get_attribute'):
                url = element.get_attribute('href')
                if url:
                    return self.scrape_product(url)
        except Exception as e:
            logger.warning(f"Failed to parse product from element: {e}")
        
        return None
