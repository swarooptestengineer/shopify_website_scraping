#!/usr/bin/env python3
"""
Manish Malhotra Single Collection URL Extractor
Extract products from FL Couture World Collection Dubai Mens only
"""

import requests
import pandas as pd
import time
from datetime import datetime
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import re
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import random


class ManishMalhotraSingleCollectionExtractor:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        })
        self.base_url = "https://manishmalhotra.in"
        self.driver = None
        self.setup_selenium()

    def setup_selenium(self):
        """Setup Selenium WebDriver for JavaScript-heavy pages"""
        try:
            chrome_options = Options()
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-blink-features=AutomationControlled')
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            chrome_options.add_argument('--window-size=1920,1080')

            # Uncomment for headless mode (faster but may be detected)
            # chrome_options.add_argument('--headless')

            self.driver = webdriver.Chrome(options=chrome_options)
            self.driver.implicitly_wait(10)

            # Execute stealth script
            stealth_script = """
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined,
            });
            """
            self.driver.execute_script(stealth_script)

            print("  ✅ Selenium WebDriver initialized successfully")
            return True

        except Exception as e:
            print(f"  ⚠️ Warning: Selenium setup failed: {e}")
            print("  Continuing with requests-only approach")
            self.driver = None
            return False

    def get_page_content(self, url):
        """Get page content using Selenium or requests"""
        if self.driver:
            try:
                print(f"  🔍 Loading with Selenium: {url}")
                self.driver.get(url)
                time.sleep(5)  # Wait for page to load

                # Scroll to load lazy content
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(3)

                page_source = self.driver.page_source
                return BeautifulSoup(page_source, 'html.parser')

            except Exception as e:
                print(f"    ❌ Selenium failed: {e}")

        # Fallback to requests
        try:
            print(f"  🌐 Trying with requests: {url}")
            response = self.session.get(url, timeout=30)
            if response.status_code == 200:
                return BeautifulSoup(response.content, 'html.parser')
            else:
                print(f"    ❌ HTTP {response.status_code}")
        except Exception as e:
            print(f"    ❌ Requests failed: {e}")

        return None

    def get_products_from_collection(self, collection_url):
        """Get all products from the FL Couture collection"""
        all_product_urls = set()

        print(f"📦 Extracting products from collection...")
        print(f"🔗 URL: {collection_url}")

        # Handle pagination
        for page in range(1, 26):  # Max 25 pages
            if page == 1:
                # First page is the original URL
                url = collection_url
            else:
                # Try different pagination patterns
                pagination_patterns = [
                    f"{collection_url}?page={page}",
                    f"{collection_url}?paged={page}",
                    f"{collection_url}/page/{page}/",
                    f"{collection_url}?p={page}"
                ]

                # Test which pagination pattern works
                url = None
                for pattern in pagination_patterns:
                    if self.page_exists(pattern):
                        url = pattern
                        break

                if not url:
                    url = pagination_patterns[0]  # Default to first pattern

            print(f"  📄 Processing page {page}...")
            soup = self.get_page_content(url)

            if not soup:
                if page == 1:
                    print(f"    ❌ Error: Could not access collection page")
                    return []
                else:
                    print(f"    ⏹️ No more pages found after page {page - 1}")
                    break

            # Extract product URLs from this page
            page_products = self.extract_product_urls_from_soup(soup)

            if page_products:
                new_products = page_products - all_product_urls
                if new_products:
                    all_product_urls.update(page_products)
                    print(f"    ✅ Found {len(page_products)} products (Total: {len(all_product_urls)})")
                else:
                    print(f"    ⏹️ No new products found (end of pagination)")
                    break
            else:
                if page == 1:
                    print(f"    ❌ No products found on first page")
                    break
                else:
                    print(f"    ⏹️ No products found on page {page}")
                    break

            # Random delay to be respectful
            time.sleep(random.uniform(3, 5))

        return list(all_product_urls)

    def page_exists(self, url):
        """Quick check if a page exists"""
        try:
            response = self.session.head(url, timeout=10)
            return response.status_code == 200
        except:
            return False

    def extract_product_urls_from_soup(self, soup):
        """Extract product URLs from BeautifulSoup object"""
        product_urls = set()

        # Multiple strategies to find product links
        selectors = [
            'a[href*="/product/"]',
            '.product-item a',
            '.woocommerce-LoopProduct-link',
            '.product a',
            '.product-card a',
            '.product-wrapper a',
            '.item-product a',
            'a.product-link',
            '.products a[href*="/product/"]',
            '.shop-item a',
            '.product-thumb a',
            '.product-image a',
            '.wc-block-grid__product a'
        ]

        # Strategy 1: CSS selectors
        for selector in selectors:
            try:
                elements = soup.select(selector)
                for element in elements:
                    href = element.get('href', '')
                    if href:
                        full_url = urljoin(self.base_url, href)
                        if self.is_valid_product_url(full_url):
                            product_urls.add(full_url)
            except:
                continue

        # Strategy 2: Find all links and filter
        all_links = soup.find_all('a', href=True)
        for link in all_links:
            href = link.get('href', '')

            if '/product/' in href:
                if href.startswith('/'):
                    full_url = self.base_url + href
                elif href.startswith('http'):
                    full_url = href
                else:
                    full_url = urljoin(self.base_url, href)

                if self.is_valid_product_url(full_url):
                    product_urls.add(full_url)

        return product_urls

    def is_valid_product_url(self, url):
        """Check if URL is a valid Manish Malhotra product URL"""
        pattern = r'https://manishmalhotra\.in/product/[a-zA-Z0-9\-_%&]+'
        return bool(re.match(pattern, url))

    def save_results(self, product_urls):
        """Save results to CSV files"""
        if not product_urls:
            print("❌ No products found to save")
            return

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

        # Individual collection CSV
        collection_filename = f"FL_Couture_World_Collection_Dubai_Mens_{timestamp}.csv"

        # Prepare data
        data = []
        for i, url in enumerate(sorted(product_urls), 1):
            product_handle = url.split('/product/')[-1] if '/product/' in url else ''
            product_name = product_handle.replace('-', ' ').title() if product_handle else ''

            data.append({
                'serial_number': i,
                'product_url': url,
                'product_handle': product_handle,
                'product_name': product_name,
                'collection_name': 'FL Couture World Collection Dubai Mens',
                'collection_handle': 'fl-couture-world-collection-dubai-mens',
                'scraped_at': datetime.now().isoformat()
            })

        # Save to CSV
        df = pd.DataFrame(data)
        df.to_csv(collection_filename, index=False, encoding='utf-8-sig')

        print(f"✅ SUCCESS: Saved {len(product_urls)} products to: {collection_filename}")

        # Also create a simple master file
        master_filename = f"FL_Couture_Dubai_Mens_MASTER_{timestamp}.csv"
        master_data = []
        for i, url in enumerate(sorted(product_urls), 1):
            product_handle = url.split('/product/')[-1] if '/product/' in url else ''
            master_data.append({
                'serial_number': i,
                'product_url': url,
                'product_handle': product_handle,
                'category': 'fl_couture_dubai_mens',
                'scraped_at': datetime.now().isoformat()
            })

        master_df = pd.DataFrame(master_data)
        master_df.to_csv(master_filename, index=False, encoding='utf-8-sig')

        print(f"✅ Master file created: {master_filename}")

        return collection_filename, master_filename

    def print_summary(self, product_urls):
        """Print extraction summary"""
        print("\n" + "=" * 60)
        print("🎉 EXTRACTION COMPLETED!")
        print("=" * 60)
        print(f"Collection: FL Couture World Collection Dubai Mens")
        print(f"Total Products Found: {len(product_urls):,}")

        if product_urls:
            print(f"\n📋 Sample Products:")
            for i, url in enumerate(sorted(product_urls)[:5], 1):
                product_code = url.split('/')[-1]
                product_name = product_code.replace('-', ' ').title()
                print(f"  {i}. {product_name}")
                print(f"     {url}")

            if len(product_urls) > 5:
                print(f"  ... and {len(product_urls) - 5} more products")

        print("=" * 60)
        print("SUCCESS: Check the CSV files for complete product URLs!")

    def close(self):
        """Clean up resources"""
        if self.driver:
            self.driver.quit()

    def extract_collection(self):
        """Main extraction method"""
        collection_url = "https://manishmalhotra.in/collection/fl-couture-world-collection-dubai-mens"

        print("🚀 Manish Malhotra FL Couture World Collection Dubai Mens Extractor")
        print("=" * 70)
        print(f"Target Collection: {collection_url}")
        print()

        try:
            # Extract products
            product_urls = self.get_products_from_collection(collection_url)

            if product_urls:
                # Save results
                files = self.save_results(product_urls)

                # Print summary
                self.print_summary(product_urls)

                return len(product_urls)
            else:
                print("❌ No products found. This could be due to:")
                print("   1. Website blocking automated requests")
                print("   2. Collection page structure changed")
                print("   3. Network connectivity issues")
                print("   4. JavaScript rendering required")
                return 0

        except Exception as e:
            print(f"❌ Unexpected error: {e}")
            return 0


def main():
    extractor = ManishMalhotraSingleCollectionExtractor()
    try:
        product_count = extractor.extract_collection()
        if product_count > 0:
            print(f"\n🎉 Extraction successful! Found {product_count} products.")
        else:
            print(f"\n⚠️ No products extracted. Check the logs above for details.")
    finally:
        extractor.close()


if __name__ == "__main__":
    main()