#!/usr/bin/env python3
"""
Manish Malhotra Multi-Collection URL Extractor
Extract products from multiple FL Couture Men's collections with duplicate removal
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


class ManishMalhotraMultiCollectionExtractor:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        })
        self.base_url = "https://manishmalhotra.in"
        self.driver = None
        self.all_product_urls = set()  # Global set to track all products across collections
        self.collection_data = {}  # Track which products belong to which collections
        self.setup_selenium()

        # Define all collections to scrape
        self.collections = [
            {
                'url': 'https://manishmalhotra.in/collection/fl-couture-world-collection-dubai-mens',
                'name': 'FL Couture World Collection Dubai Mens',
                'handle': 'fl-couture-world-collection-dubai-mens'
            },
            {
                'url': 'https://manishmalhotra.in/collection/fl-couture-summer-24-men',
                'name': 'FL Couture Summer 24 Men',
                'handle': 'fl-couture-summer-24-men'
            },
            {
                'url': 'https://manishmalhotra.in/collection/fl-couture-men-khaab-bridal-couture-22',
                'name': 'FL Couture Men Khaab Bridal Couture 22',
                'handle': 'fl-couture-men-khaab-bridal-couture-22'
            },
            {
                'url': 'https://manishmalhotra.in/collection/fl-couture-evara-2024-collection-mens',
                'name': 'FL Couture Evara 2024 Collection Mens',
                'handle': 'fl-couture-evara-2024-collection-mens'
            },
            {
                'url': 'https://manishmalhotra.in/collection/fl-couture-men-fashion-soiree-22',
                'name': 'FL Couture Men Fashion Soiree 22',
                'handle': 'fl-couture-men-fashion-soiree-22'
            },
            {
                'url': 'https://manishmalhotra.in/collection/fl-bridal-couture-men-2023-24',
                'name': 'FL Bridal Couture Men 2023-24',
                'handle': 'fl-bridal-couture-men-2023-24'
            },
            {
                'url': 'https://manishmalhotra.in/collection/fl-couture-men-mijwan-22',
                'name': 'FL Couture Men Mijwan 22',
                'handle': 'fl-couture-men-mijwan-22'
            },
            {
                'url': 'https://manishmalhotra.in/collection/fl-couture-khaab-menswear-22',
                'name': 'FL Couture Khaab Menswear 22',
                'handle': 'fl-couture-khaab-menswear-22'
            },
            {
                'url': 'https://manishmalhotra.in/collection/fl-couture-men-nooraniyat-21',
                'name': 'FL Couture Men Nooraniyat 21',
                'handle': 'fl-couture-men-nooraniyat-21'
            },
            {
                'url': 'https://manishmalhotra.in/collection/fl-couture-men-ruhaaniyat-20',
                'name': 'FL Couture Men Ruhaaniyat 20',
                'handle': 'fl-couture-men-ruhaaniyat-20'
            },
            {
                'url': 'https://manishmalhotra.in/collection/fl-couture-men-taban-20',
                'name': 'FL Couture Men Taban 20',
                'handle': 'fl-couture-men-taban-20'
            },
            {
                'url': 'https://manishmalhotra.in/collection/fl-couture-men-view-all',
                'name': 'FL Couture Men View All',
                'handle': 'fl-couture-men-view-all'
            }
        ]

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

            # Add arguments to handle infinite scroll better
            chrome_options.add_argument('--disable-extensions')
            chrome_options.add_argument('--disable-plugins')
            chrome_options.add_argument('--disable-images')  # Faster loading

            # Uncomment for headless mode (faster but may be detected)
            # chrome_options.add_argument('--headless')

            self.driver = webdriver.Chrome(options=chrome_options)
            self.driver.implicitly_wait(10)

            # Set longer page load timeout for heavy pages
            self.driver.set_page_load_timeout(60)

            # Execute stealth script
            stealth_script = """
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined,
            });

            // Override other detection methods
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5],
            });

            Object.defineProperty(navigator, 'languages', {
                get: () => ['en-US', 'en'],
            });

            // Remove webdriver property
            delete navigator.__proto__.webdriver;
            """
            self.driver.execute_script(stealth_script)

            print("  ✅ Selenium WebDriver initialized successfully for infinite scroll")
            return True

        except Exception as e:
            print(f"  ⚠️ Warning: Selenium setup failed: {e}")
            print("  ⚠️ CRITICAL: Infinite scroll requires Selenium. Install ChromeDriver!")
            print("  Continuing with requests-only approach (will miss many products)")
            self.driver = None
            return False

    def get_page_content(self, url):
        """Get page content using Selenium or requests"""
        if self.driver:
            try:
                print(f"    🔍 Loading with Selenium: {url}")
                self.driver.get(url)
                time.sleep(5)  # Wait for page to load

                # Scroll to load lazy content
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(3)

                page_source = self.driver.page_source
                return BeautifulSoup(page_source, 'html.parser')

            except Exception as e:
                print(f"      ❌ Selenium failed: {e}")

        # Fallback to requests
        try:
            print(f"    🌐 Trying with requests: {url}")
            response = self.session.get(url, timeout=30)
            if response.status_code == 200:
                return BeautifulSoup(response.content, 'html.parser')
            else:
                print(f"      ❌ HTTP {response.status_code}")
        except Exception as e:
            print(f"      ❌ Requests failed: {e}")

        return None

    def get_products_from_collection(self, collection):
        """Get all products from a single collection with infinite scroll handling"""
        collection_url = collection['url']
        collection_name = collection['name']
        collection_handle = collection['handle']

        collection_product_urls = set()

        print(f"📦 Extracting products from: {collection_name}")
        print(f"🔗 URL: {collection_url}")

        if self.driver:
            # Use Selenium for infinite scroll
            collection_product_urls = self.get_products_with_infinite_scroll(collection_url)
        else:
            # Fallback to requests (will only get first page)
            print("    ⚠️ Using requests fallback - may only get first page")
            soup = self.get_page_content(collection_url)
            if soup:
                collection_product_urls = self.extract_product_urls_from_soup(soup)

        # Track which collection each product belongs to
        for product_url in collection_product_urls:
            if product_url not in self.collection_data:
                self.collection_data[product_url] = []
            self.collection_data[product_url].append({
                'collection_name': collection_name,
                'collection_handle': collection_handle,
                'collection_url': collection_url
            })

        print(f"  ✅ Collection '{collection_name}' completed: {len(collection_product_urls)} products")
        return collection_product_urls

    def get_products_with_infinite_scroll(self, url):
        """Handle infinite scrolling to load all products"""
        print(f"    🔄 Loading page with infinite scroll handling...")

        try:
            self.driver.get(url)
            time.sleep(5)  # Initial page load

            all_products = set()
            last_height = 0
            scroll_attempts = 0
            max_scroll_attempts = 50  # Prevent infinite loops
            no_new_products_count = 0

            while scroll_attempts < max_scroll_attempts and no_new_products_count < 2:  # Reduced from 3 to 2
                # Get current products before scrolling
                current_soup = BeautifulSoup(self.driver.page_source, 'html.parser')
                current_products = self.extract_product_urls_from_soup(current_soup)

                products_before = len(all_products)
                all_products.update(current_products)
                products_after = len(all_products)
                new_products_found = products_after - products_before

                if new_products_found > 0:
                    print(
                        f"      📈 Scroll {scroll_attempts + 1}: Found {new_products_found} new products (Total: {len(all_products)})")
                    no_new_products_count = 0
                else:
                    no_new_products_count += 1
                    print(f"      ⏸️ Scroll {scroll_attempts + 1}: No new products found ({no_new_products_count}/2)")

                # Scroll down to trigger loading
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(2)  # Reduced from 3 to 2 seconds

                # Check if page height changed (indicates new content loaded)
                new_height = self.driver.execute_script("return document.body.scrollHeight")
                if new_height == last_height:
                    # Try scrolling a bit more and waiting longer
                    self.driver.execute_script("window.scrollBy(0, 1000);")
                    time.sleep(3)  # Reduced from 5 to 3 seconds

                    # Check again
                    final_height = self.driver.execute_script("return document.body.scrollHeight")
                    if final_height == last_height and no_new_products_count == 0:
                        # Only check for Load More buttons on first failed attempt
                        print(f"      ⏹️ Page height unchanged, checking for 'Load More' buttons...")

                        # Look for "Load More" or similar buttons (simplified list)
                        load_more_selectors = [
                            'button[class*="load-more"]',
                            'button[class*="loadmore"]',
                            'a[class*="load-more"]',
                            '.load-more',
                            '.loadmore',
                            '[data-action*="load"]'
                        ]

                        button_clicked = False
                        for selector in load_more_selectors:
                            try:
                                elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                                for element in elements:
                                    if element.is_displayed() and element.is_enabled():
                                        print(f"        🔘 Clicking load more button: {selector}")
                                        self.driver.execute_script("arguments[0].click();", element)
                                        time.sleep(3)
                                        button_clicked = True
                                        break
                                if button_clicked:
                                    break
                            except:
                                continue

                        if button_clicked:
                            no_new_products_count = 0  # Reset counter if button was clicked
                        else:
                            print(f"        ❌ No load more buttons found")
                    elif final_height == last_height:
                        # Second failed attempt - no more checking
                        print(f"      ✅ Reached end of content after {scroll_attempts + 1} scrolls")
                        break

                last_height = new_height
                scroll_attempts += 1

                # Smaller delay between scrolls
                time.sleep(random.uniform(0.5, 1))

            # Final check for any remaining products
            final_soup = BeautifulSoup(self.driver.page_source, 'html.parser')
            final_products = self.extract_product_urls_from_soup(final_soup)
            all_products.update(final_products)

            print(f"    ✅ Infinite scroll completed: {len(all_products)} total products found")
            return all_products

        except Exception as e:
            print(f"    ❌ Error during infinite scroll: {e}")
            # Try to get whatever products we can from current page
            try:
                current_soup = BeautifulSoup(self.driver.page_source, 'html.parser')
                fallback_products = self.extract_product_urls_from_soup(current_soup)
                print(f"    ⚠️ Fallback: Retrieved {len(fallback_products)} products from current page")
                return fallback_products
            except:
                return set()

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

    def save_results(self):
        """Save results to CSV files"""
        if not self.all_product_urls:
            print("❌ No products found to save")
            return

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

        # Comprehensive CSV with all product details
        comprehensive_filename = f"Manish_Malhotra_All_Collections_{timestamp}.csv"

        # Prepare comprehensive data
        comprehensive_data = []
        for i, product_url in enumerate(sorted(self.all_product_urls), 1):
            product_handle = product_url.split('/product/')[-1] if '/product/' in product_url else ''
            product_name = product_handle.replace('-', ' ').title() if product_handle else ''

            # Get all collections this product belongs to
            collections_info = self.collection_data.get(product_url, [])
            collections_names = '; '.join([c['collection_name'] for c in collections_info])
            collections_handles = '; '.join([c['collection_handle'] for c in collections_info])

            comprehensive_data.append({
                'serial_number': i,
                'product_url': product_url,
                'product_handle': product_handle,
                'product_name': product_name,
                'collections_found_in': collections_names,
                'collection_handles': collections_handles,
                'duplicate_count': len(collections_info),
                'scraped_at': datetime.now().isoformat()
            })

        # Save comprehensive CSV
        comprehensive_df = pd.DataFrame(comprehensive_data)
        comprehensive_df.to_csv(comprehensive_filename, index=False, encoding='utf-8-sig')

        # Simple master file with unique products only
        master_filename = f"Manish_Malhotra_Unique_Products_MASTER_{timestamp}.csv"
        master_data = []
        for i, product_url in enumerate(sorted(self.all_product_urls), 1):
            product_handle = product_url.split('/product/')[-1] if '/product/' in product_url else ''
            master_data.append({
                'serial_number': i,
                'product_url': product_url,
                'product_handle': product_handle,
                'scraped_at': datetime.now().isoformat()
            })

        master_df = pd.DataFrame(master_data)
        master_df.to_csv(master_filename, index=False, encoding='utf-8-sig')

        # Create individual collection files
        collection_files = []
        for collection in self.collections:
            collection_handle = collection['handle']
            collection_name = collection['name']

            # Filter products for this collection
            collection_products = []
            for product_url in self.all_product_urls:
                collections_info = self.collection_data.get(product_url, [])
                if any(c['collection_handle'] == collection_handle for c in collections_info):
                    collection_products.append(product_url)

            if collection_products:
                collection_filename = f"{collection_handle}_{timestamp}.csv"
                collection_data = []

                for i, product_url in enumerate(sorted(collection_products), 1):
                    product_handle = product_url.split('/product/')[-1] if '/product/' in product_url else ''
                    product_name = product_handle.replace('-', ' ').title() if product_handle else ''

                    collection_data.append({
                        'serial_number': i,
                        'product_url': product_url,
                        'product_handle': product_handle,
                        'product_name': product_name,
                        'collection_name': collection_name,
                        'collection_handle': collection_handle,
                        'scraped_at': datetime.now().isoformat()
                    })

                collection_df = pd.DataFrame(collection_data)
                collection_df.to_csv(collection_filename, index=False, encoding='utf-8-sig')
                collection_files.append((collection_filename, len(collection_products)))

        print(f"\n✅ SUCCESS: Saved results to multiple files:")
        print(f"  📊 Comprehensive file: {comprehensive_filename} ({len(self.all_product_urls)} unique products)")
        print(f"  📋 Master file: {master_filename} ({len(self.all_product_urls)} unique products)")

        if collection_files:
            print(f"  📁 Individual collection files:")
            for filename, count in collection_files:
                print(f"    - {filename} ({count} products)")

        return comprehensive_filename, master_filename, collection_files

    def print_summary(self):
        """Print extraction summary"""
        print("\n" + "=" * 80)
        print("🎉 MULTI-COLLECTION EXTRACTION COMPLETED!")
        print("=" * 80)
        print(f"Total Collections Scraped: {len(self.collections)}")
        print(f"Total Unique Products Found: {len(self.all_product_urls):,}")

        # Count duplicates
        duplicate_products = 0
        total_occurrences = 0
        for product_url, collections_info in self.collection_data.items():
            occurrence_count = len(collections_info)
            total_occurrences += occurrence_count
            if occurrence_count > 1:
                duplicate_products += 1

        print(f"Products appearing in multiple collections: {duplicate_products}")
        print(f"Total product occurrences across all collections: {total_occurrences}")
        print(f"Duplicates removed: {total_occurrences - len(self.all_product_urls)}")

        if self.all_product_urls:
            print(f"\n📋 Sample Products:")
            for i, product_url in enumerate(sorted(list(self.all_product_urls))[:5], 1):
                product_code = product_url.split('/')[-1]
                product_name = product_code.replace('-', ' ').title()
                collections_count = len(self.collection_data.get(product_url, []))
                print(f"  {i}. {product_name}")
                print(f"     URL: {product_url}")
                print(f"     Found in {collections_count} collection(s)")

            if len(self.all_product_urls) > 5:
                print(f"  ... and {len(self.all_product_urls) - 5} more products")

        # Collection summary
        print(f"\n📊 Collection Summary:")
        for collection in self.collections:
            collection_handle = collection['handle']
            collection_name = collection['name']

            # Count products in this collection
            collection_products = sum(1 for product_url in self.all_product_urls
                                      if any(c['collection_handle'] == collection_handle
                                             for c in self.collection_data.get(product_url, [])))

            print(f"  - {collection_name}: {collection_products} products")

        print("=" * 80)
        print("SUCCESS: Check the CSV files for complete product URLs!")

    def close(self):
        """Clean up resources"""
        if self.driver:
            self.driver.quit()

    def extract_all_collections(self):
        """Main extraction method for all collections"""
        print("🚀 Manish Malhotra Multi-Collection Extractor")
        print("=" * 80)
        print(f"Target Collections: {len(self.collections)}")
        print()

        try:
            # Extract products from each collection
            for i, collection in enumerate(self.collections, 1):
                print(f"\n🔄 Processing Collection {i}/{len(self.collections)}")
                print("-" * 50)

                collection_products = self.get_products_from_collection(collection)

                # Add to global set (automatically handles duplicates)
                before_count = len(self.all_product_urls)
                self.all_product_urls.update(collection_products)
                after_count = len(self.all_product_urls)
                new_unique_products = after_count - before_count

                print(f"  📈 Global Stats: {len(collection_products)} from this collection, "
                      f"{new_unique_products} new unique products, "
                      f"{len(self.all_product_urls)} total unique")

                # Delay between collections
                time.sleep(random.uniform(3, 6))

            if self.all_product_urls:
                # Save results
                files = self.save_results()

                # Print summary
                self.print_summary()

                return len(self.all_product_urls)
            else:
                print("❌ No products found from any collection. This could be due to:")
                print("   1. Website blocking automated requests")
                print("   2. Collection page structure changed")
                print("   3. Network connectivity issues")
                print("   4. JavaScript rendering required")
                return 0

        except Exception as e:
            print(f"❌ Unexpected error: {e}")
            import traceback
            traceback.print_exc()
            return 0


def main():
    extractor = ManishMalhotraMultiCollectionExtractor()
    try:
        product_count = extractor.extract_all_collections()
        if product_count > 0:
            print(f"\n🎉 Extraction successful! Found {product_count} unique products across all collections.")
        else:
            print(f"\n⚠️ No products extracted. Check the logs above for details.")
    finally:
        extractor.close()


if __name__ == "__main__":
    main()