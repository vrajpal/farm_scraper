# E-Commerce Web Scraper

A modular, extensible web scraper built with Python and Playwright. Designed to scrape product data from e-commerce sites with anti-bot protection and rate limiting.

## Features

- **Anti-bot protection**: Playwright with stealth plugins, randomized fingerprints
- **Rate limiting**: Token bucket algorithm per domain
- **Retry logic**: Exponential backoff for failed requests
- **Extensible**: Easy to add new sites via the scraper registry
- **Storage abstraction**: JSON Lines now, PostgreSQL ready
- **Human-like behavior**: Random delays, scrolling patterns

## Installation

```bash
# Install Python dependencies
pip install -r requirements.txt

# Install Playwright browsers
playwright install chromium
```

## Usage

### Quick Start - Scrape Farm Rio

```bash
# Scrape first 20 products from Farm Rio sale collection
python main.py --site farmrio

# Scrape 50 products with visible browser (for debugging)
python main.py --site farmrio --limit 50 --no-headless

# Custom output file
python main.py --site farmrio --limit 20 --output ./my_data.jsonl
```

### List Available Sites

```bash
python main.py --list
```

### Available Options

- `--site`: Site to scrape (e.g., `farmrio`)
- `--url`: Specific URL to scrape (optional)
- `--limit`: Maximum products to scrape (default: 20)
- `--output`: Output file path (default: `./storage/{site}_products.jsonl`)
- `--no-headless`: Show browser window for debugging
- `--list`: Show all available scrapers
- `--verbose`: Enable debug logging

## Data Fields

Each scraped product includes:

- `name`: Product name/title
- `sku`: Product SKU/identifier
- `url`: Product detail page URL
- `original_price`: Original price before sale (if on sale)
- `current_price`: Current price
- `available_sizes`: List of available sizes
- `fabric_composition`: Material/fabric details
- `care_instructions`: Washing/care instructions
- `scraped_at`: Timestamp of scraping
- `source_site`: Source website identifier

## Output Format

Products are saved as **JSON Lines** (one JSON object per line):

```json
{"name": "Floral Dress", "sku": "DRS-001", "url": "https://...", "current_price": 89.99, ...}
{"name": "Summer Top", "sku": "TOP-002", "url": "https://...", "current_price": 45.00, ...}
```

Benefits of JSON Lines:
- Append-only: Fast writes
- Line-oriented: Easy to process with Unix tools (`grep`, `jq`, etc.)
- Streaming: Can process large files without loading into memory

## Project Structure

```
farm_scraper/
├── core/                      # Infrastructure
│   ├── base_scraper.py       # Abstract base with retry/rate limiting
│   ├── browser_manager.py    # Playwright with anti-bot measures
│   ├── rate_limiter.py       # Token bucket rate limiting
│   └── storage.py            # Storage abstraction (JSON/PostgreSQL)
├── models/
│   └── product.py            # Product dataclass with validation
├── sites/                     # Site-specific scrapers
│   ├── base.py               # SiteScraper interface
│   ├── farmrio.py            # Farm Rio implementation
│   └── registry.py           # Dynamic scraper discovery
├── storage/                   # Output directory
│   └── farmrio_products.jsonl
├── main.py                    # CLI entry point
└── requirements.txt
```

## Adding a New Site

To add support for a new e-commerce site:

1. Create a new file in `sites/` (e.g., `sites/mysite.py`)
2. Inherit from `BaseScraper` and `SiteScraper`
3. Implement required methods:
   - `scrape_collection()`: Scrape product listings
   - `scrape_product()`: Scrape individual product details
4. Define CSS selectors for your site's HTML structure
5. Register in `sites/registry.py`

Example:

```python
from core.base_scraper import BaseScraper
from sites.base import SiteScraper

class MySiteScraper(BaseScraper, SiteScraper):
    domain = "mysite.com"
    site_name = "My Site"
    
    def scrape_collection(self, collection_url, limit=None):
        # Implementation
        pass
    
    def scrape_product(self, product_url):
        # Implementation
        pass
```

## Architecture

### Rate Limiting

Uses token bucket algorithm per domain to:
- Prevent overwhelming target servers
- Avoid bot detection
- Respect robots.txt (implemented per site)

Default settings (configurable per site):
- 10 requests per minute
- 3-6 second delays between requests

### Anti-Bot Measures

- Randomized user agents and viewport sizes
- Playwright stealth plugins
- Human-like delays and scrolling
- Session persistence

### Retry Logic

Exponential backoff for transient failures:
- 3 retry attempts by default
- 2x backoff multiplier
- Catches timeouts and network errors

## Storage

### Current: JSON Lines

Fast, simple, append-only storage. Good for:
- Development and testing
- Small to medium datasets
- Easy data inspection

### Future: PostgreSQL

Ready to implement by:
1. Creating `PostgresStorage` class implementing `StorageInterface`
2. Swapping storage in `main.py`

Schema would include:
- Indexed SKU field
- JSONB for sizes and care instructions
- Timestamp fields for tracking

## Development

### Running Tests

```bash
# Install test dependencies
pip install pytest pytest-asyncio

# Run tests
pytest tests/
```

### Debugging

Run with visible browser:
```bash
python main.py --site farmrio --no-headless --verbose
```

Check logs:
```bash
python main.py --site farmrio --verbose 2>&1 | tee scrape.log
```

## Troubleshooting

### Bot Detection

If you hit CAPTCHA or blocks:
1. Increase delays in rate limiter config
2. Use residential proxies
3. Run in headed mode to solve CAPTCHA manually
4. Check if site requires login

### Missing Data

If certain fields are missing:
1. Check site HTML structure hasn't changed
2. Update CSS selectors in site scraper
3. Run with `--verbose` to see parsing errors

### Playwright Issues

```bash
# Reinstall browsers
playwright install --force chromium

# Check Playwright version
playwright --version
```

## License

MIT License - See LICENSE file for details.
