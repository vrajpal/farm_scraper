#!/usr/bin/env python3
"""
Example usage of the scraper as a Python library.
Shows how to use the scraper programmatically instead of via CLI.
"""
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from sites.farmrio import FarmRioScraper
from core.storage import JSONStorage


def scrape_farmrio_example():
    """
    Example: Scrape Farm Rio products programmatically.
    """
    # Set up storage
    storage = JSONStorage("./storage/example_products.jsonl")
    
    # Initialize scraper with visible browser for debugging
    with FarmRioScraper(storage=storage, headless=False) as scraper:
        # Scrape the sale collection
        products = scraper.scrape_collection(
            collection_url="https://farmrio.com/collections/sale",
            limit=5  # Just 5 products for demo
        )
        
        # Process the results
        print(f"\nScraped {len(products)} products:")
        print("=" * 60)
        
        for i, product in enumerate(products, 1):
            print(f"\n{i}. {product.name}")
            print(f"   SKU: {product.sku}")
            print(f"   Price: ${product.current_price}", end="")
            if product.original_price:
                discount = product.calculate_discount()
                print(f" (was ${product.original_price}, {discount:.0f}% off)")
            else:
                print()
            print(f"   Sizes: {', '.join(product.available_sizes) or 'N/A'}")
            print(f"   Fabric: {product.fabric_composition or 'N/A'}")
            print(f"   URL: {product.url}")


def scrape_single_product_example():
    """
    Example: Scrape a single product by URL.
    """
    storage = JSONStorage("./storage/single_product.jsonl")
    
    with FarmRioScraper(storage=storage, headless=True) as scraper:
        # Scrape a specific product
        product_url = "https://farmrio.com/products/example-product"
        product = scraper.scrape_product(product_url)
        
        if product:
            print(f"\nScraped product:")
            print(f"Name: {product.name}")
            print(f"Price: ${product.current_price}")
            print(f"Sizes: {product.available_sizes}")
        else:
            print("Failed to scrape product")


def read_saved_products():
    """
    Example: Read and process previously saved products.
    """
    storage = JSONStorage("./storage/farmrio_products.jsonl")
    
    print("\nPreviously saved products:")
    print("=" * 60)
    
    for i, product in enumerate(storage.get_all(), 1):
        print(f"{i}. {product.name} - ${product.current_price}")
    
    print(f"\nTotal: {storage.get_count()} products")


if __name__ == "__main__":
    # Run the example
    print("🚀 Starting example scraper...")
    print("Make sure you have installed requirements:")
    print("  pip install -r requirements.txt")
    print("  playwright install chromium")
    print()
    
    try:
        scrape_farmrio_example()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
