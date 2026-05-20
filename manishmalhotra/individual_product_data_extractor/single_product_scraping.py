#!/usr/bin/env python3
"""
Clean Image Scraper - No Duplicates
Extract product data with clean, unique images only
"""

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import pandas as pd
from datetime import datetime


class CleanProductScraper:
    def __init__(self):
        self.driver = None
        self.setup_driver()

    def setup_driver(self):
        """Setup Chrome driver"""
        chrome_options = Options()
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--window-size=1920,1080')

        # Uncomment for headless mode
        # chrome_options.add_argument('--headless')

        self.driver = webdriver.Chrome(options=chrome_options)
        self.driver.implicitly_wait(10)
        print("✅ Chrome driver initialized")

    def scrape_product(self, url):
        """Scrape product data from URL"""
        print(f"🔍 Loading: {url}")

        # Load the page
        self.driver.get(url)
        time.sleep(8)  # Wait for page to load

        # Scroll to load content
        self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(3)

        # Extract data using the selectors
        product_data = {}

        # 1. Extract Title
        try:
            title_element = self.driver.find_element(By.CSS_SELECTOR, "h2.product-title")
            product_data['title'] = title_element.text.strip()
            print(f"✅ Title: {product_data['title']}")
        except:
            product_data['title'] = ""
            print("❌ Title not found")

        # 2. Extract Description
        try:
            desc_element = self.driver.find_element(By.CSS_SELECTOR, ".product-discript p")
            product_data['description'] = desc_element.text.strip()
            print(f"✅ Description: {product_data['description'][:50]}...")
        except:
            product_data['description'] = ""
            print("❌ Description not found")

        # 3. Extract CLEAN Images (No Duplicates, No Icons)
        try:
            print("🔍 Searching for product images...")

            # Get all image elements that might be product images
            all_img_elements = self.driver.find_elements(By.CSS_SELECTOR, "img")

            # Track unique images
            unique_images = []
            seen_patterns = set()

            for img in all_img_elements:
                src = img.get_attribute('src')
                if not src:
                    continue

                # Skip non-product images
                skip_keywords = ['wishlist', 'icon', 'svg', 'logo', 'arrow', 'button']
                if any(keyword in src.lower() for keyword in skip_keywords):
                    continue

                # Only process product images (containing the product code)
                if 'MMN-SHW' not in src:
                    continue

                # Convert relative URLs to absolute
                if src.startswith('/'):
                    src = 'https://manishmalhotra.in' + src

                # Extract the unique image pattern (remove size variations)
                # Pattern: MMN-SHW-69400-PT-SH_C-S-1, MMN-SHW-69400-PT-SH_C-S-2, etc.
                import re
                pattern_match = re.search(r'(MMN-SHW-[^/]+\.jpg)', src)
                if pattern_match:
                    image_pattern = pattern_match.group(1)

                    # Skip if we already have this image pattern
                    if image_pattern in seen_patterns:
                        continue

                    # Prefer full-size images (w:1000) over thumbnails (w:80)
                    if 't.resize(w:80)' in src:
                        # Convert to full size
                        full_size_src = src.replace('t.resize(w:80)', 't.resize(w:1000)')
                        unique_images.append(full_size_src)
                    elif 't.resize(w:1000)' in src:
                        # Already full size
                        unique_images.append(src)
                    else:
                        # No resize parameter, use as is
                        unique_images.append(src)

                    seen_patterns.add(image_pattern)

            # Sort images by filename to ensure consistent order
            unique_images.sort()

            product_data['images'] = unique_images
            product_data['images_count'] = len(unique_images)

            print(f"✅ Found {len(unique_images)} unique product images:")
            for i, img in enumerate(unique_images, 1):
                print(f"   {i}. {img}")

        except Exception as e:
            product_data['images'] = []
            product_data['images_count'] = 0
            print(f"❌ Images not found: {e}")

        # 4. Extract Price
        try:
            price_element = self.driver.find_element(By.CSS_SELECTOR, "div.price-pdp")
            price_text = price_element.text.strip()
            # Clean up price text
            price_lines = [line.strip() for line in price_text.split('\n') if line.strip()]
            product_data['price'] = ' '.join(price_lines)
            print(f"✅ Price: {product_data['price']}")
        except:
            product_data['price'] = ""
            print("❌ Price not found")

        # 5. Extract Size
        try:
            size_element = self.driver.find_element(By.CSS_SELECTOR, "ul.size_ul")
            size_text = size_element.text.strip()
            # Clean up size text
            sizes = [size.strip() for size in size_text.split('\n') if size.strip()]
            product_data['size'] = ', '.join(sizes)
            print(f"✅ Size: {product_data['size']}")
        except:
            product_data['size'] = ""
            print("❌ Size not found")

        # Add URL and timestamp
        product_data['url'] = url
        product_data['scraped_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        return product_data

    def save_to_csv(self, data, filename='clean_product_data.csv'):
        """Save data to CSV file"""
        # Handle multiple images for CSV
        csv_data = data.copy()

        if 'images' in csv_data and isinstance(csv_data['images'], list):
            # Join all image URLs with | separator for CSV
            csv_data['all_images'] = ' | '.join(csv_data['images'])
            csv_data['first_image'] = csv_data['images'][0] if csv_data['images'] else ""
            # Keep the list for now, pandas will handle it

        df = pd.DataFrame([csv_data])
        df.to_csv(filename, index=False, encoding='utf-8-sig')
        print(f"💾 Data saved to: {filename}")

        # Also save a detailed images CSV
        if 'images' in data and data['images']:
            images_filename = filename.replace('.csv', '_images.csv')
            images_data = []
            for i, img_url in enumerate(data['images'], 1):
                images_data.append({
                    'image_number': i,
                    'image_url': img_url,
                    'product_url': data.get('url', ''),
                    'scraped_at': data.get('scraped_at', '')
                })

            images_df = pd.DataFrame(images_data)
            images_df.to_csv(images_filename, index=False, encoding='utf-8-sig')
            print(f"💾 Images data saved to: {images_filename}")

    def close(self):
        """Close the driver"""
        if self.driver:
            self.driver.quit()
            print("🔄 Browser closed")


def main():
    """Main function"""
    # Product URL to scrape
    url = "https://manishmalhotra.in/product/light-gold-silk-jacket-set-MMN-SHW-69400-PT-SH_C-S"

    # Initialize scraper
    scraper = CleanProductScraper()

    try:
        # Scrape the product
        product_data = scraper.scrape_product(url)

        # Print results
        print("\n" + "=" * 60)
        print("📦 CLEAN SCRAPED DATA")
        print("=" * 60)
        print(f"TITLE: {product_data['title']}")
        print(f"DESCRIPTION: {product_data['description'][:100]}...")
        print(f"PRICE: {product_data['price']}")
        print(f"SIZE: {product_data['size']}")
        print(f"IMAGES ({product_data['images_count']} unique):")
        for i, img in enumerate(product_data['images'], 1):
            print(f"   {i}. {img}")
        print("=" * 60)

        # Save to CSV
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"clean_manish_malhotra_{timestamp}.csv"
        scraper.save_to_csv(product_data, filename)

        print(f"🎉 Clean scraping completed! Only {product_data['images_count']} unique images extracted.")

    except Exception as e:
        print(f"❌ Error: {e}")

    finally:
        scraper.close()


if __name__ == "__main__":
    main()