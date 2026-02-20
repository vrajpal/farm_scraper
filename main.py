#!/usr/bin/env python3
"""
Main CLI entry point for the web scraper.
Run with: python main.py --site farmrio --limit 20
"""
import argparse
import logging
import sys
from pathlib import Path

# Add the project root to Python path
sys.path.insert(0, str(Path(__file__).parent))

from sites.registry import get_registry
from core.storage import JSONStorage


def setup_logging(verbose: bool = False):
    """Configure logging level and format."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )


def list_available_sites():
    """Display all registered scrapers."""
    registry = get_registry()
    scrapers = registry.list_scrapers()
    
    print("\nAvailable site scrapers:")
    print("-" * 60)
    for scraper in scrapers:
        print(f"  {scraper['name']:<20} | {scraper['domain']:<30}")
    print()


def scrape_site(site_name: str, url: str = None, limit: int = 20, headless: bool = True, output: str = None):
    """
    Scrape a specific site.
    
    Args:
        site_name: Name of the site to scrape (e.g., "farmrio")
        url: Optional specific URL to scrape (defaults to site's default)
        limit: Maximum number of products to scrape
        headless: Run browser in headless mode
        output: Output file path
    """
    registry = get_registry()
    
    # Find the scraper
    scraper_class = registry.get_scraper_by_name(site_name)
    if not scraper_class:
        print(f"Error: No scraper found for '{site_name}'")
        print("\nAvailable sites:")
        list_available_sites()
        sys.exit(1)
    
    # Set up storage
    if not output:
        output = f"./storage/{site_name}_products.jsonl"
    storage = JSONStorage(output)
    
    print(f"\n🚀 Starting scrape for: {scraper_class.site_name}")
    print(f"   Limit: {limit} products")
    print(f"   Output: {output}")
    print(f"   Headless: {headless}")
    print("-" * 60)
    
    # Determine URL to scrape
    if not url:
        # Default URLs for known sites
        if site_name.lower() in ['farmrio', 'farm rio']:
            url = "https://farmrio.com/collections/sale"
        else:
            print(f"Error: No default URL for {site_name}. Please provide a URL with --url")
            sys.exit(1)
    
    # Run the scraper
    try:
        with scraper_class(storage=storage, headless=headless) as scraper:
            products = scraper.scrape_collection(url, limit=limit)
            
            print("\n" + "=" * 60)
            print(f"✅ Scraping complete!")
            print(f"   Total products scraped: {len(products)}")
            print(f"   Saved to: {output}")
            print("=" * 60)
            
            # Show sample of first product
            if products:
                print("\n📦 Sample product (first item):")
                print("-" * 60)
                product = products[0]
                print(f"   Name: {product.name}")
                print(f"   SKU: {product.sku}")
                print(f"   Price: ${product.current_price}", end="")
                if product.original_price:
                    print(f" (was ${product.original_price}, {product.calculate_discount():.0f}% off)")
                else:
                    print()
                print(f"   Sizes: {', '.join(product.available_sizes) if product.available_sizes else 'N/A'}")
                print(f"   URL: {product.url}")
                print("-" * 60)
    
    except KeyboardInterrupt:
        print("\n\n⚠️  Scrape interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error during scraping: {e}")
        logging.exception("Scraping failed")
        sys.exit(1)


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Web scraper for e-commerce product data",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Scrape Farm Rio sale collection (first 20 products)
  python main.py --site farmrio
  
  # Scrape with custom limit
  python main.py --site farmrio --limit 50
  
  # Run with visible browser (for debugging)
  python main.py --site farmrio --no-headless
  
  # List all available scrapers
  python main.py --list
        """
    )
    
    parser.add_argument(
        '--site',
        type=str,
        help='Site to scrape (e.g., farmrio)'
    )
    
    parser.add_argument(
        '--url',
        type=str,
        help='Specific URL to scrape (optional)'
    )
    
    parser.add_argument(
        '--limit',
        type=int,
        default=20,
        help='Maximum number of products to scrape (default: 20)'
    )
    
    parser.add_argument(
        '--output',
        type=str,
        help='Output file path (default: ./storage/{site}_products.jsonl)'
    )
    
    parser.add_argument(
        '--no-headless',
        action='store_true',
        help='Show browser window (useful for debugging)'
    )
    
    parser.add_argument(
        '--list',
        action='store_true',
        help='List all available site scrapers'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose logging'
    )
    
    args = parser.parse_args()
    
    # Set up logging
    setup_logging(args.verbose)
    
    # Handle list command
    if args.list:
        list_available_sites()
        return
    
    # Validate arguments
    if not args.site:
        parser.print_help()
        print("\n❌ Error: --site is required (unless using --list)")
        sys.exit(1)
    
    # Run scraper
    scrape_site(
        site_name=args.site,
        url=args.url,
        limit=args.limit,
        headless=not args.no_headless,
        output=args.output
    )


if __name__ == "__main__":
    main()
