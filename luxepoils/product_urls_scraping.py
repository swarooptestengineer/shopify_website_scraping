#!/usr/bin/env python3
"""
Luxepolis Single Product/Collection URL Extractor
Extract products from Luxepolis luxury designer fashion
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


class LuxepolisSingleExtractor:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        })
        self.base_url = "https://www.luxepolis.com"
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
                time.sleep(8)  # Wait longer for Luxepolis to load

                # Scroll to load lazy content
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(3)
                self.driver.execute_script("window.scrollTo(0, 0);")
                time.sleep(2)

                # Save debug page for inspection
                page_source = self.driver.page_source
                with open('luxepolis_debug_page.html', 'w', encoding='utf-8') as f:
                    f.write(page_source)
                print(f"  🐛 Debug page saved: luxepolis_debug_page.html")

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

    def detect_page_type(self, url, soup):
        """Detect if this is a product page or collection page"""
        if not soup:
            return 'unknown'

        # Check URL patterns
        if any(pattern in url.lower() for pattern in ['/product/', '/item/', 'gucci-guccissima']):
            return 'product'

        # Check for product page indicators in HTML
        product_indicators = [
            '.product-detail',
            '.product-info',
            '.product-price',
            '.add-to-cart',
            '.product-gallery',
            '[data-product-id]',
            '.single-product'
        ]

        for indicator in product_indicators:
            if soup.select(indicator):
                return 'product'

        # Check for collection page indicators
        collection_indicators = [
            '.product-grid',
            '.products-list',
            '.catalog',
            '.product-item',
            '.grid-item'
        ]

        for indicator in collection_indicators:
            if soup.select(indicator):
                return 'collection'

        return 'unknown'

    def get_products_from_page(self, target_url):
        """Get products from either a single product or collection page"""
        all_product_urls = set()

        print(f"📦 Extracting products from page...")
        print(f"🔗 URL: {target_url}")

        # Get the main page content
        soup = self.get_page_content(target_url)
        if not soup:
            print(f"    ❌ Error: Could not access page")
            return []

        # Detect page type
        page_type = self.detect_page_type(target_url, soup)
        print(f"  📄 Detected page type: {page_type}")

        if page_type == 'product':
            # This is a single product page
            if self.is_valid_product_url(target_url):
                all_product_urls.add(target_url)
                print(f"    ✅ Added single product URL: {target_url}")

            # Also look for related products on the same page
            related_products = self.extract_related_products(soup)
            if related_products:
                all_product_urls.update(related_products)
                print(f"    ✅ Found {len(related_products)} related products")

        elif page_type == 'collection' or page_type == 'unknown':
            # Handle as collection page with button-based pagination
            if self.driver:
                all_product_urls = self.handle_button_pagination(target_url)
            else:
                # Fallback to URL-based pagination if no Selenium
                all_product_urls = self.handle_url_pagination(target_url, soup)

        return list(all_product_urls)

    def handle_button_pagination(self, target_url):
        """Handle pagination using button clicks (for Luxepolis)"""
        all_product_urls = set()

        print(f"  🔄 Using button-based pagination...")

        # Load the first page (already loaded in driver)
        current_page = 1
        max_pages = 50  # Safety limit

        while current_page <= max_pages:
            print(f"  📄 Processing page {current_page}...")

            # Wait for page content to load
            time.sleep(3)

            # Get current page content
            page_source = self.driver.page_source
            soup = BeautifulSoup(page_source, 'html.parser')

            # Extract products from current page
            page_products = self.extract_product_urls_from_soup(soup)

            if page_products:
                new_products = page_products - all_product_urls
                if new_products:
                    all_product_urls.update(page_products)
                    print(f"    ✅ Found {len(page_products)} products (Total: {len(all_product_urls)})")
                else:
                    print(f"    ⏹️ No new products found (likely duplicate page)")
                    break
            else:
                if current_page == 1:
                    print(f"    ❌ No products found on first page")
                    break
                else:
                    print(f"    ⏹️ No products found on page {current_page}")
                    break

            # Look for next page button
            next_button_found = False

            try:
                # Method 1: Try clicking the right arrow (next button)
                next_arrow_selectors = [
                    'button i.lp--caret-right',
                    'i.lp--caret-right',
                    '.lp--caret-right',
                    'button:has(i.lp--caret-right)'
                ]

                for selector in next_arrow_selectors:
                    try:
                        next_button = self.driver.find_element(By.CSS_SELECTOR, selector)
                        if next_button and next_button.is_enabled() and next_button.is_displayed():
                            # Check if the next arrow is clickable (not disabled)
                            parent_button = next_button.find_element(By.XPATH,
                                                                     './parent::button') if next_button.tag_name != 'button' else next_button

                            if 'disabled' not in parent_button.get_attribute('class'):
                                print(f"    🔄 Clicking next page arrow...")
                                self.driver.execute_script("arguments[0].click();", parent_button)
                                next_button_found = True
                                break
                    except Exception as e:
                        continue

                # Method 2: Try clicking numbered pagination buttons
                if not next_button_found:
                    next_page_num = current_page + 1

                    # Look for pagination buttons with numbers
                    pagination_selectors = [
                        f'button:contains("{next_page_num}")',
                        f'[class*="pagination"] button:contains("{next_page_num}")',
                        f'.pagination button:contains("{next_page_num}")'
                    ]

                    # Since CSS :contains() doesn't work in Selenium, we'll find all buttons and check text
                    try:
                        pagination_buttons = self.driver.find_elements(By.CSS_SELECTOR, 'button')
                        for button in pagination_buttons:
                            if button.text.strip() == str(
                                    next_page_num) and button.is_enabled() and button.is_displayed():
                                print(f"    🔄 Clicking page {next_page_num} button...")
                                self.driver.execute_script("arguments[0].click();", button)
                                next_button_found = True
                                break
                    except Exception as e:
                        pass

                # Method 3: Try finding active page and clicking next one
                if not next_button_found:
                    try:
                        # Find currently active page button (might have gold background)
                        active_selectors = [
                            'button.bg--border-gold-1',
                            'button.color--gold',
                            'button[class*="active"]',
                            'button[class*="current"]'
                        ]

                        active_button = None
                        for selector in active_selectors:
                            try:
                                active_button = self.driver.find_element(By.CSS_SELECTOR, selector)
                                if active_button:
                                    break
                            except:
                                continue

                        if active_button:
                            # Find the next sibling button
                            next_sibling = self.driver.execute_script(
                                "return arguments[0].nextElementSibling;", active_button
                            )
                            if next_sibling and next_sibling.tag_name.lower() == 'button' and next_sibling.is_enabled():
                                print(f"    🔄 Clicking next sibling button...")
                                self.driver.execute_script("arguments[0].click();", next_sibling)
                                next_button_found = True
                    except Exception as e:
                        pass

            except Exception as e:
                print(f"    ⚠️ Error finding next button: {e}")

            if not next_button_found:
                print(f"    ⏹️ No more pages found (no next button)")
                break

            # Wait for new page to load
            time.sleep(random.uniform(4, 6))
            current_page += 1

        return all_product_urls

    def handle_url_pagination(self, target_url, initial_soup):
        """Fallback URL-based pagination when Selenium is not available"""
        all_product_urls = set()

        print(f"  🔄 Using URL-based pagination fallback...")

        for page in range(1, 26):  # Max 25 pages
            if page == 1:
                current_soup = initial_soup
            else:
                # Try different pagination patterns
                pagination_patterns = [
                    f"{target_url}?page={page}",
                    f"{target_url}?p={page}",
                    f"{target_url}/page/{page}/",
                    f"{target_url}&page={page}" if '?' in target_url else f"{target_url}?page={page}"
                ]

                current_soup = None
                for pattern in pagination_patterns:
                    if self.page_exists(pattern):
                        current_soup = self.get_page_content(pattern)
                        break

                if not current_soup:
                    print(f"    ⏹️ No more pages found after page {page - 1}")
                    break

            print(f"  📄 Processing page {page}...")

            # Extract product URLs from this page
            page_products = self.extract_product_urls_from_soup(current_soup)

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

        return all_product_urls

    def extract_related_products(self, soup):
        """Extract related/similar products from a product page"""
        related_urls = set()

        # Selectors for related products
        related_selectors = [
            '.related-products a',
            '.similar-products a',
            '.you-might-like a',
            '.recommended-products a',
            '.product-recommendations a',
            '[class*="related"] a[href*="/product"]',
            '[class*="similar"] a[href*="/product"]'
        ]

        for selector in related_selectors:
            try:
                elements = soup.select(selector)
                for element in elements:
                    href = element.get('href', '')
                    if href:
                        full_url = urljoin(self.base_url, href)
                        if self.is_valid_product_url(full_url):
                            related_urls.add(full_url)
            except:
                continue

        return related_urls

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

        # Multiple strategies to find product links (adapted for Luxepolis)
        selectors = [
            # Generic product patterns
            'a[href*="/product/"]',
            'a[href*="/item/"]',
            'a[href*="/p/"]',

            # Luxepolis specific patterns (guessed)
            'a[href*="/luxury-international-designer-brands"]',
            'a[href*="/fashion-for-men"]',
            'a[href*="/accessories"]',
            'a[href*="/belt"]',
            'a[href*="gucci"]',
            'a[href*="louis-vuitton"]',
            'a[href*="prada"]',
            'a[href*="hermes"]',

            # Common e-commerce selectors
            '.product-item a',
            '.product a',
            '.product-card a',
            '.product-wrapper a',
            '.item-product a',
            'a.product-link',
            '.shop-item a',
            '.product-thumb a',
            '.product-image a',
            '.catalog-item a',
            '.grid-item a',
            '.listing-item a',

            # Generic patterns
            '[class*="product"] a',
            '[data-product] a',
            '[data-item] a'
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

            if self.looks_like_product_url(href):
                if href.startswith('/'):
                    full_url = self.base_url + href
                elif href.startswith('http'):
                    full_url = href
                else:
                    full_url = urljoin(self.base_url, href)

                if self.is_valid_product_url(full_url):
                    product_urls.add(full_url)

        return product_urls

    def looks_like_product_url(self, href):
        """Check if href looks like a product URL"""
        if not href:
            return False

        # Product indicators
        product_indicators = [
            '/product/',
            '/item/',
            '/p/',
            'gucci-',
            'louis-vuitton-',
            'prada-',
            'hermes-',
            'belt-'
        ]

        return any(indicator in href.lower() for indicator in product_indicators)

    def is_valid_product_url(self, url):
        """Check if URL is a valid Luxepolis product URL"""
        if not url or not url.startswith('http'):
            return False

        # Must be from luxepolis domain
        if 'luxepolis.com' not in url:
            return False

        # Exclude non-product pages
        exclude_patterns = [
            r'/catalog/?$',
            r'/category/?$',
            r'/brand/?$',
            r'/search',
            r'/filter',
            r'/sort',
            r'/page/?$',
            r'/login',
            r'/register',
            r'/account',
            r'/cart',
            r'/checkout',
            r'/about',
            r'/contact'
        ]

        for pattern in exclude_patterns:
            if re.search(pattern, url, re.I):
                return False

        # Product URL patterns for Luxepolis
        valid_patterns = [
            r'/product/',
            r'/item/',
            r'/p/',
            r'/luxury-international-designer-brands.*/([\w-]+)$',  # Ends with product slug
            r'/fashion-for-men.*/([\w-]+)$',
            r'/accessories.*/([\w-]+)$',
            r'/belt.*/([\w-]+)$'
        ]

        for pattern in valid_patterns:
            if re.search(pattern, url, re.I):
                return True

        # If URL ends with a product-like slug
        if re.search(r'/[a-zA-Z0-9\-]+-[a-zA-Z0-9\-]+$', url):
            return True

        return False

    def save_results(self, product_urls, page_type='unknown'):
        """Save results to CSV files"""
        if not product_urls:
            print("❌ No products found to save")
            return

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

        # Individual collection CSV
        if page_type == 'product':
            collection_filename = f"Luxepolis_Single_Product_{timestamp}.csv"
            collection_name = 'Luxepolis Single Product'
        else:
            collection_filename = f"Luxepolis_Belt_Collection_{timestamp}.csv"
            collection_name = 'Luxepolis Belt Collection'

        # Prepare data
        data = []
        for i, url in enumerate(sorted(product_urls), 1):
            product_handle = self.extract_product_handle(url)
            product_name = self.extract_product_name(url)

            data.append({
                'serial_number': i,
                'product_url': url,
                'product_handle': product_handle,
                'product_name': product_name,
                'collection_name': collection_name,
                'website': 'Luxepolis',
                'page_type': page_type,
                'scraped_at': datetime.now().isoformat()
            })

        # Save to CSV
        df = pd.DataFrame(data)
        df.to_csv(collection_filename, index=False, encoding='utf-8-sig')

        print(f"✅ SUCCESS: Saved {len(product_urls)} products to: {collection_filename}")

        # Also create a simple master file
        master_filename = f"Luxepolis_MASTER_{timestamp}.csv"
        master_data = []
        for i, url in enumerate(sorted(product_urls), 1):
            product_handle = self.extract_product_handle(url)
            master_data.append({
                'serial_number': i,
                'product_url': url,
                'product_handle': product_handle,
                'category': 'luxepolis_fashion',
                'scraped_at': datetime.now().isoformat()
            })

        master_df = pd.DataFrame(master_data)
        master_df.to_csv(master_filename, index=False, encoding='utf-8-sig')

        print(f"✅ Master file created: {master_filename}")

        return collection_filename, master_filename

    def extract_product_handle(self, url):
        """Extract product handle/ID from URL"""
        # Get the last segment of URL
        if '/product/' in url:
            return url.split('/product/')[-1].split('?')[0]
        else:
            return url.split('/')[-1].split('?')[0]

    def extract_product_name(self, url):
        """Extract readable product name from URL"""
        handle = self.extract_product_handle(url)
        # Convert URL slug to readable name
        name = handle.replace('-', ' ').replace('_', ' ')
        name = ' '.join(word.capitalize() for word in name.split())
        return name

    def print_summary(self, product_urls, page_type='unknown'):
        """Print extraction summary"""
        print("\n" + "=" * 60)
        print("🎉 EXTRACTION COMPLETED!")
        print("=" * 60)

        if page_type == 'product':
            print(f"Page Type: Single Product Page")
        else:
            print(f"Page Type: Collection/Listing Page")

        print(f"Total Products Found: {len(product_urls):,}")

        if product_urls:
            print(f"\n📋 Sample Products:")
            for i, url in enumerate(sorted(product_urls)[:5], 1):
                product_name = self.extract_product_name(url)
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

    def extract_from_url(self, target_url):
        """Main extraction method"""
        print("🚀 Luxepolis Product/Collection Extractor")
        print("=" * 70)
        print(f"Target URL: {target_url}")
        print()

        try:
            # Extract products
            product_urls = self.get_products_from_page(target_url)

            if product_urls:
                # Detect page type for better labeling
                page_type = 'product' if len(product_urls) == 1 and target_url in product_urls else 'collection'

                # Save results
                files = self.save_results(product_urls, page_type)

                # Print summary
                self.print_summary(product_urls, page_type)

                return len(product_urls)
            else:
                print("❌ No products found. This could be due to:")
                print("   1. Website blocking automated requests")
                print("   2. Page structure changed")
                print("   3. Network connectivity issues")
                print("   4. JavaScript rendering required")
                print("   5. Login/authentication required")
                print("\n💡 Check the debug file: luxepolis_debug_page.html")
                return 0

        except Exception as e:
            print(f"❌ Unexpected error: {e}")
            return 0


def main():
    # Target URL - can be either a single product or collection page
    target_url = "https://www.luxepolis.com/catalog/luxury-international-designer-brands-fashion-for-men/accessories/belt"

    extractor = LuxepolisSingleExtractor()
    try:
        product_count = extractor.extract_from_url(target_url)
        if product_count > 0:
            print(f"\n🎉 Extraction successful! Found {product_count} products.")
        else:
            print(f"\n⚠️ No products extracted. Check the logs above for details.")
    finally:
        extractor.close()


if __name__ == "__main__":
    main()