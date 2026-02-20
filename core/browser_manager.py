"""
Browser manager with anti-bot protection using Playwright.
Handles browser context creation, stealth measures, and cleanup.
"""
import logging
import random
from typing import Optional, Dict, Any
from playwright.sync_api import sync_playwright, Browser, BrowserContext, Page
from playwright_stealth import Stealth


logger = logging.getLogger(__name__)


# Common desktop viewport sizes to rotate through
VIEWPORT_SIZES = [
    {"width": 1920, "height": 1080},
    {"width": 1366, "height": 768},
    {"width": 1440, "height": 900},
    {"width": 1536, "height": 864},
    {"width": 1280, "height": 720},
]

# Common user agents (Chrome on different OS)
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
]


class BrowserManager:
    """
    Manages Playwright browser instances with anti-detection measures.
    
    Usage:
        with BrowserManager(headless=False) as manager:
            page = manager.new_page()
            page.goto("https://example.com")
    """
    
    def __init__(
        self,
        headless: bool = True,
        proxy: Optional[Dict[str, str]] = None,
        viewport: Optional[Dict[str, int]] = None,
        user_agent: Optional[str] = None
    ):
        self.headless = headless
        self.proxy = proxy
        self.viewport = viewport or random.choice(VIEWPORT_SIZES)
        self.user_agent = user_agent or random.choice(USER_AGENTS)
        
        self._playwright = None
        self._browser: Optional[Browser] = None
        self._context: Optional[BrowserContext] = None
        self._page: Optional[Page] = None
    
    def __enter__(self):
        """Context manager entry - initialize browser."""
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - cleanup browser."""
        self.close()
    
    def start(self):
        """Initialize the Playwright browser."""
        self._playwright = sync_playwright().start()

        # Additional args to help avoid detection (Chromium only)
        chromium_args = [
            "--disable-blink-features=AutomationControlled",
            "--disable-dev-shm-usage",
            "--no-sandbox",
        ]

        # Try chromium first, fallback to firefox if dependencies missing
        try:
            browser_args = {
                "headless": self.headless,
                "args": chromium_args
            }
            if self.proxy:
                browser_args["proxy"] = self.proxy
            self._browser = self._playwright.chromium.launch(**browser_args)
        except Exception as e:
            logger.warning(f"Chromium failed to launch: {e}. Trying Firefox...")
            browser_args = {
                "headless": self.headless
            }
            if self.proxy:
                browser_args["proxy"] = self.proxy
            self._browser = self._playwright.firefox.launch(**browser_args)
        
        # Create context with randomized fingerprint
        context_options = {
            "viewport": self.viewport,
            "user_agent": self.user_agent,
            "locale": "en-US",
            "timezone_id": "America/New_York",
            "color_scheme": "light",
            "reduced_motion": "no-preference",
        }
        
        self._context = self._browser.new_context(**context_options)
        
        # Add anti-detection scripts
        self._context.add_init_script("""
            // Override navigator.webdriver
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
            
            // Override permissions
            const originalQuery = window.navigator.permissions.query;
            window.navigator.permissions.query = (parameters) => (
                parameters.name === 'notifications' ?
                    Promise.resolve({ state: Notification.permission }) :
                    originalQuery(parameters)
            );
        """)
    
    def new_page(self) -> Page:
        """Create a new page with stealth measures applied."""
        if not self._context:
            raise RuntimeError("Browser not started. Call start() or use context manager.")
        
        page = self._context.new_page()
        
        # Apply playwright-stealth to avoid detection
        stealth = Stealth()
        stealth.apply_stealth_sync(page)
        
        # Set default timeout
        page.set_default_timeout(30000)  # 30 seconds
        
        return page
    
    def close(self):
        """Clean up browser resources."""
        if self._context:
            self._context.close()
            self._context = None
        
        if self._browser:
            self._browser.close()
            self._browser = None
        
        if self._playwright:
            self._playwright.stop()
            self._playwright = None
    
    def random_delay(self, min_seconds: float = 1.0, max_seconds: float = 3.0):
        """Add a random delay to mimic human behavior."""
        import time
        delay = random.uniform(min_seconds, max_seconds)
        time.sleep(delay)
        return delay
    
    def human_like_scroll(self, page: Page, scroll_amount: int = 300):
        """Perform a human-like scroll on the page."""
        import random
        # Scroll in smaller increments with random delays
        for _ in range(random.randint(2, 4)):
            page.mouse.wheel(0, scroll_amount // 3)
            self.random_delay(0.3, 0.8)
