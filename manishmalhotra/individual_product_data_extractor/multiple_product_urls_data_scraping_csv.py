#!/usr/bin/env python3
"""
Enhanced Manish Malhotra Batch Product Scraper
Improved image extraction with multiple fallback strategies
"""

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import pandas as pd
from datetime import datetime
import os
import re


class EnhancedManishMalhotraScraper:
    def __init__(self):
        self.driver = None
        self.setup_driver()

    def setup_driver(self):
        """Setup Chrome driver with enhanced options"""
        chrome_options = Options()
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)

        # Uncomment for headless mode
        # chrome_options.add_argument('--headless')

        self.driver = webdriver.Chrome(options=chrome_options)
        self.driver.implicitly_wait(10)
        print("✅ Enhanced Chrome driver initialized")

    def wait_for_images_to_load(self, timeout=15):
        """Wait for images to load completely"""
        try:
            # Wait for image containers to be present
            WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "img"))
            )

            # Additional wait for dynamic content
            time.sleep(3)

            # Scroll to trigger lazy loading
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)
            self.driver.execute_script("window.scrollTo(0, 0);")
            time.sleep(2)

            # Try to click on image sliders to load more images
            try:
                slider_elements = self.driver.find_elements(By.CSS_SELECTOR,
                                                            ".slick-slide, .thumbnail-crousal img, .image_slider_div img")
                for i, element in enumerate(slider_elements[:5]):  # Click first 5 thumbnails
                    try:
                        self.driver.execute_script("arguments[0].click();", element)
                        time.sleep(1)
                    except:
                        continue
            except:
                pass

            print("✅ Images loading completed")
            return True
        except Exception as e:
            print(f"⚠️ Image loading timeout: {e}")
            return False

    def extract_images_comprehensive(self):
        """Focused image extraction using thumbnail carousel"""
        all_unique_images = []
        seen_patterns = set()

        print("🔍 Starting focused image extraction from thumbnail carousel...")

        # Primary Strategy: Focus on thumbnail carousel which contains actual product images
        try:
            thumbnail_images = self.driver.find_elements(By.CSS_SELECTOR, ".thumbnail-crousal img")
            print(f"📍 Found {len(thumbnail_images)} images in .thumbnail-crousal img")

            if thumbnail_images:
                print("📋 Processing thumbnail carousel images:")
                for i, img in enumerate(thumbnail_images, 1):
                    src = img.get_attribute('src')
                    print(f"   Thumbnail {i}: {src}")

                    if src and self.is_valid_product_image_simple(src):
                        pattern = self.extract_image_pattern(src)
                        if pattern and pattern not in seen_patterns:
                            processed_src = self.process_image_url(src)
                            all_unique_images.append(processed_src)
                            seen_patterns.add(pattern)
                            print(f"   ✅ Added: {pattern}")
                        else:
                            print(f"   ⚠️ Duplicate pattern: {pattern}")
                    else:
                        print(f"   ❌ Invalid image: {src}")
            else:
                print("❌ No thumbnail images found")
        except Exception as e:
            print(f"❌ Thumbnail extraction failed: {e}")

        # Fallback Strategy: Look in page source for image URLs if thumbnails failed
        if not all_unique_images:
            print("🔍 Fallback: Searching page source for image URLs...")
            try:
                page_source = self.driver.page_source
                # Updated regex patterns for webp and multiple domains - excluding banner images
                image_patterns = [
                    r'https://cdn\.pixelspray\.io/[^"\']*manish-product[^"\']*MM[N]?-[^"\']*\.webp',
                    r'https://cdn\.pixelbin\.io/[^"\']*Manish_1[^"\']*MM[N]?-[^"\']*\.jpg',
                    r'https://cdn\.pixelbin\.io/[^"\']*Manish_1[^"\']*\d+_C-ENQ[^"\']*\.jpg'
                ]

                source_images = []
                for pattern in image_patterns:
                    found = re.findall(pattern, page_source, re.IGNORECASE)
                    source_images.extend(found)

                # Remove duplicates
                source_images = list(set(source_images))

                print(f"📍 Found {len(source_images)} images in page source")

                if source_images:
                    print("📋 Sample from page source:")
                    for i, src in enumerate(source_images[:5]):
                        print(f"   Source {i + 1}: {src}")

                for src in source_images:
                    if self.is_valid_product_image_simple(src):
                        pattern = self.extract_image_pattern(src)
                        if pattern and pattern not in seen_patterns:
                            processed_src = self.process_image_url(src)
                            all_unique_images.append(processed_src)
                            seen_patterns.add(pattern)
                            print(f"   ✅ Added from source: {pattern}")
            except Exception as e:
                print(f"❌ Page source search failed: {e}")

        # Remove duplicates and sort
        final_images = list(dict.fromkeys(all_unique_images))  # Preserves order
        final_images.sort()

        print(f"🎯 Final unique images extracted: {len(final_images)}")
        if final_images:
            print("📋 Final image list:")
            for i, img in enumerate(final_images, 1):
                print(f"   {i}. {img}")

        return final_images

    def is_valid_product_image_simple(self, src):
        """Simplified validation for product images - updated to exclude banner images"""
        if not src:
            print(f"   ❌ Empty src")
            return False

        src_lower = src.lower()

        # Skip obvious unwanted images
        skip_keywords = ['wishlist', 'icon', 'svg', 'logo', 'arrow', 'button', 'banner', 'manish-banner']
        if any(keyword in src_lower for keyword in skip_keywords):
            print(f"   ❌ Contains skip keyword: {src[:80]}...")
            return False

        # Must contain MM- or MMN- (product code pattern)
        if not ('mm-' in src_lower or 'mmn-' in src_lower):
            print(f"   ❌ No MM-/MMN- pattern: {src[:80]}...")
            return False

        # Must be image file (webp, JPG, or JPEG)
        if not (src_lower.endswith('.webp') or src_lower.endswith('.jpg') or src_lower.endswith('.jpeg')):
            print(f"   ❌ Not webp/JPG/JPEG: {src[:80]}...")
            return False

        # Must be from expected domains
        valid_domains = ['cdn.pixelspray.io', 'cdn.pixelbin.io', 'manishmalhotra.in']
        if not any(domain in src_lower for domain in valid_domains):
            print(f"   ❌ Not from expected domain: {src[:80]}...")
            return False

        # Must be actual product images, not banner images
        if 'manish-product' not in src_lower and '/manish_1/' not in src_lower:
            print(f"   ❌ Not a product image path: {src[:80]}...")
            return False

        print(f"   ✅ Valid image: {src[:80]}...")
        return True

    def extract_image_pattern(self, src):
        """Extract unique pattern from image URL - including image number for uniqueness"""
        try:
            # Extract the full filename including image number for uniqueness
            # Examples: MM-SHW-28160_C-ENQ_1_9389, MM-SHW-28160_C-ENQ_2_7486
            pattern_match = re.search(r'(MM[N]?-[^/]+_\d+_\d+)', src, re.IGNORECASE)
            if pattern_match:
                return pattern_match.group(1).upper()

            # Fallback: Extract just product code with image number
            pattern_match = re.search(r'(MM[N]?-[^/]+_\d+)', src, re.IGNORECASE)
            if pattern_match:
                return pattern_match.group(1).upper()

            # Last fallback: Extract product code only
            pattern_match = re.search(r'(MM[N]?-[^/]+)', src, re.IGNORECASE)
            if pattern_match:
                return pattern_match.group(1).upper()
        except:
            pass
        return None

    def process_image_url(self, src):
        """Process image URL to get highest quality version - updated for pixelspray"""
        # Convert relative URLs to absolute
        if src.startswith('/'):
            src = 'https://manishmalhotra.in' + src

        # Handle pixelspray CDN optimization
        if 'cdn.pixelspray.io' in src:
            # Convert to highest quality version - change resize parameter
            if 't.resize(w:80)' in src:
                src = src.replace('t.resize(w:80)', 't.resize(w:2500)')
            elif 't.resize(w:1000)' in src:
                src = src.replace('t.resize(w:1000)', 't.resize(w:2500)')
            # Keep webp format as is - it's modern and efficient

        # Handle pixelbin CDN optimization (fallback)
        elif 'cdn.pixelbin.io' in src:
            if 't.resize(w:80)' in src:
                src = src.replace('t.resize(w:80)', 't.resize(w:2500)')
            elif 't.resize(w:1000)' in src:
                src = src.replace('t.resize(w:1000)', 't.resize(w:2500)')
            elif 't.resize(w:' not in src and '/Manish_1/' in src:
                src = src.replace('/Manish_1/', '/t.resize(w:2500)/Manish_1/')

        return src

    def scrape_single_product(self, url):
        """Enhanced single product scraping"""
        print(f"🔍 Loading: {url}")

        try:
            # Load the page
            self.driver.get(url)

            # Wait for page to load completely
            time.sleep(8)

            # Wait for images to load
            self.wait_for_images_to_load()

            product_data = {}

            # 1. Extract Title
            try:
                title_selectors = [
                    "h2.product-title",
                    "h1.product-title",
                    ".product-title",
                    "#pdp-page-product-pdp-heading h2",
                    ".product-pdp-heding h2",
                    "h1",
                    "h2"
                ]

                title_found = False
                for selector in title_selectors:
                    try:
                        title_element = self.driver.find_element(By.CSS_SELECTOR, selector)
                        if title_element.text.strip():
                            product_data['title'] = title_element.text.strip()
                            print(f"✅ Title: {product_data['title']}")
                            title_found = True
                            break
                    except:
                        continue

                if not title_found:
                    product_data['title'] = ""
                    print("❌ Title not found")
            except Exception as e:
                product_data['title'] = ""
                print(f"❌ Title extraction error: {e}")

            # 2. Extract Description
            try:
                desc_selectors = [
                    ".product-discript p",
                    "p.product-discript p",
                    ".product-description p",
                    ".product-discript",
                    ".product-description"
                ]

                desc_found = False
                for selector in desc_selectors:
                    try:
                        desc_element = self.driver.find_element(By.CSS_SELECTOR, selector)
                        if desc_element.text.strip():
                            product_data['description'] = desc_element.text.strip()
                            print(f"✅ Description: {product_data['description'][:50]}...")
                            desc_found = True
                            break
                    except:
                        continue

                if not desc_found:
                    product_data['description'] = ""
                    print("❌ Description not found")
            except Exception as e:
                product_data['description'] = ""
                print(f"❌ Description extraction error: {e}")

            # 3. Extract Images (Enhanced)
            try:
                images = self.extract_images_comprehensive()
                product_data['images'] = images
                product_data['images_count'] = len(images)
                print(f"✅ Successfully extracted {len(images)} unique product images")

                # Debug: Show first few images
                for i, img_url in enumerate(images[:3], 1):
                    print(f"   {i}. {img_url}")

            except Exception as e:
                product_data['images'] = []
                product_data['images_count'] = 0
                print(f"❌ Enhanced images extraction failed: {e}")

            # 4. Extract Price
            try:
                price_selectors = [
                    "div.price-pdp",
                    ".price-pdp",
                    ".product-price",
                    ".price"
                ]

                price_found = False
                for selector in price_selectors:
                    try:
                        price_element = self.driver.find_element(By.CSS_SELECTOR, selector)
                        if price_element.text.strip():
                            price_text = price_element.text.strip()
                            price_lines = [line.strip() for line in price_text.split('\n') if line.strip()]
                            product_data['price'] = ' '.join(price_lines)
                            print(f"✅ Price: {product_data['price']}")
                            price_found = True
                            break
                    except:
                        continue

                if not price_found:
                    product_data['price'] = ""
                    print("❌ Price not found")
            except Exception as e:
                product_data['price'] = ""
                print(f"❌ Price extraction error: {e}")

            # 5. Extract Size
            try:
                size_selectors = [
                    "ul.size_ul",
                    ".size_ul",
                    ".size-options",
                    ".product-size"
                ]

                size_found = False
                for selector in size_selectors:
                    try:
                        size_element = self.driver.find_element(By.CSS_SELECTOR, selector)
                        if size_element.text.strip():
                            size_text = size_element.text.strip()
                            sizes = [size.strip() for size in size_text.split('\n') if size.strip()]
                            product_data['size'] = ', '.join(sizes)
                            print(f"✅ Size: {product_data['size']}")
                            size_found = True
                            break
                    except:
                        continue

                if not size_found:
                    product_data['size'] = ""
                    print("❌ Size not found")
            except Exception as e:
                product_data['size'] = ""
                print(f"❌ Size extraction error: {e}")

            # Add metadata
            product_data['url'] = url
            product_data['scraped_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

            return product_data

        except Exception as e:
            print(f"❌ Error scraping {url}: {e}")
            return None

    def process_csv_file(self, csv_file_path, url_column='product_url'):
        """Process all URLs from CSV file"""
        try:
            # Check if file exists
            if not os.path.exists(csv_file_path):
                print(f"❌ File not found: {csv_file_path}")
                return None

            # Read CSV
            df = pd.read_csv(csv_file_path)
            print(f"📂 Loaded CSV: {csv_file_path}")
            print(f"📊 Total rows: {len(df)}")
            print(f"📋 Columns: {list(df.columns)}")

            # Check URL column
            if url_column not in df.columns:
                print(f"❌ Column '{url_column}' not found!")
                print(f"Available columns: {list(df.columns)}")
                return None

            # Get unique URLs
            product_urls = df[url_column].dropna().unique().tolist()
            print(f"🔗 Found {len(product_urls)} unique product URLs")

            # Show first few URLs for verification
            print(f"📋 First 3 URLs to process:")
            for i, url in enumerate(product_urls[:3], 1):
                print(f"   {i}. {url}")

            # Process each URL
            all_results = []
            successful = 0
            failed = 0

            for i, url in enumerate(product_urls, 1):
                print(f"\n{'=' * 80}")
                print(f"🚀 Processing {i}/{len(product_urls)}")
                print(f"URL: {url}")
                print(f"{'=' * 80}")

                result = self.scrape_single_product(url)

                if result and result.get('title'):
                    all_results.append(result)
                    successful += 1
                    print(f"✅ Product {i} completed successfully")
                    print(f"   Title: {result.get('title', 'N/A')}")
                    print(f"   Images: {result.get('images_count', 0)}")
                    print(f"   Total products collected so far: {len(all_results)}")
                else:
                    failed += 1
                    print(f"❌ Product {i} failed - no data extracted")

                # Delay between requests
                if i < len(product_urls):
                    print(f"⏱️ Waiting 5 seconds before next product...")
                    time.sleep(5)

            print(f"\n{'=' * 80}")
            print(f"🎉 BATCH PROCESSING COMPLETED!")
            print(f"{'=' * 80}")
            print(f"📊 Total URLs processed: {len(product_urls)}")
            print(f"✅ Successful scrapes: {successful}")
            print(f"❌ Failed scrapes: {failed}")
            print(f"📦 Products in results list: {len(all_results)}")

            return all_results

        except Exception as e:
            print(f"❌ Error processing CSV: {e}")
            import traceback
            traceback.print_exc()
            return None

    def save_results(self, results):
        """Save results to multiple files"""
        if not results:
            print("❌ No results to save")
            return

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

        print(f"\n💾 Saving {len(results)} products to CSV files...")

        # 1. Main products CSV
        main_csv = f"manish_malhotra_products_enhanced_{timestamp}.csv"
        csv_data = []

        for i, product in enumerate(results, 1):
            # Join images with separator for CSV
            all_images = ' | '.join(product.get('images', []))
            first_image = product.get('images', [''])[0] if product.get('images') else ''

            csv_row = {
                'serial_number': i,
                'title': product.get('title', ''),
                'description': product.get('description', ''),
                'price': product.get('price', ''),
                'size': product.get('size', ''),
                'images_count': product.get('images_count', 0),
                'first_image': first_image,
                'all_images': all_images,
                'url': product.get('url', ''),
                'scraped_at': product.get('scraped_at', '')
            }
            csv_data.append(csv_row)
            print(f"   Added product {i}: {product.get('title', 'No title')[:30]}...")

        # Save all products to CSV
        df = pd.DataFrame(csv_data)
        df.to_csv(main_csv, index=False, encoding='utf-8-sig')
        print(f"💾 Enhanced results saved: {main_csv} ({len(csv_data)} products)")

        # 2. Images catalog CSV
        images_csv = f"manish_malhotra_images_enhanced_{timestamp}.csv"
        images_data = []

        for product in results:
            if product.get('images'):
                for i, img_url in enumerate(product['images'], 1):
                    images_data.append({
                        'product_title': product.get('title', ''),
                        'product_url': product.get('url', ''),
                        'image_number': i,
                        'image_url': img_url,
                        'scraped_at': product.get('scraped_at', '')
                    })

        if images_data:
            images_df = pd.DataFrame(images_data)
            images_df.to_csv(images_csv, index=False, encoding='utf-8-sig')
            print(f"💾 Enhanced images catalog saved: {images_csv} ({len(images_data)} images)")

        # 3. Summary with detailed stats
        summary_csv = f"manish_malhotra_summary_enhanced_{timestamp}.csv"
        summary_data = []

        for i, product in enumerate(results, 1):
            summary_data.append({
                'serial_number': i,
                'title': product.get('title', ''),
                'url': product.get('url', ''),
                'images_count': product.get('images_count', 0),
                'price': product.get('price', ''),
                'has_description': 'Yes' if product.get('description') else 'No',
                'has_size': 'Yes' if product.get('size') else 'No',
                'status': 'Success' if product.get('title') else 'Failed',
                'scraped_at': product.get('scraped_at', '')
            })

        summary_df = pd.DataFrame(summary_data)
        summary_df.to_csv(summary_csv, index=False, encoding='utf-8-sig')
        print(f"💾 Enhanced summary saved: {summary_csv} ({len(summary_data)} products)")

        # 4. Enhanced statistics
        total_images = sum(p.get('images_count', 0) for p in results)
        avg_images = total_images / len(results) if results else 0
        products_with_images = sum(1 for p in results if p.get('images_count', 0) > 0)
        products_without_images = len(results) - products_with_images

        print(f"\n📊 ENHANCED FINAL STATISTICS:")
        print(f"   Products scraped: {len(results)}")
        print(f"   Products with images: {products_with_images}")
        print(f"   Products without images: {products_without_images}")
        print(f"   Total images extracted: {total_images}")
        print(f"   Average images per product: {avg_images:.1f}")
        print(f"   Image extraction success rate: {(products_with_images / len(results) * 100):.1f}%")

        return {
            'main_csv': main_csv,
            'images_csv': images_csv,
            'summary_csv': summary_csv,
            'total_products': len(results),
            'total_images': total_images,
            'success_rate': (products_with_images / len(results) * 100) if results else 0
        }

    def close(self):
        """Close browser"""
        if self.driver:
            self.driver.quit()
            print("🔄 Browser closed")


def main():
    """Main function - Configure your settings here"""

    # ========================================
    # 📝 CONFIGURE YOUR SETTINGS HERE
    # ========================================

    # 1. Your CSV file path (CHANGE THIS)
    CSV_FILE_PATH = "D:\\swaroop_Windows\\shopify_website_scrapping\\manishmalhotra\\product_urls_scrappers\\Manish_Malhotra_Unique_Products_MASTER_20250822_152338.csv"

    # 2. Column name containing product URLs (CHANGE IF NEEDED)
    URL_COLUMN_NAME = "product_url"

    # ========================================

    print("🚀 Enhanced Manish Malhotra Batch Product Scraper")
    print("=" * 60)
    print(f"📂 CSV File: {CSV_FILE_PATH}")
    print(f"📋 URL Column: {URL_COLUMN_NAME}")
    print("=" * 60)

    # Initialize enhanced scraper
    scraper = EnhancedManishMalhotraScraper()

    try:
        # Process all products
        results = scraper.process_csv_file(CSV_FILE_PATH, URL_COLUMN_NAME)

        if results:
            # Save results
            output_info = scraper.save_results(results)
            print(f"\n🎉 Enhanced scraping completed successfully!")
            print(f"📁 Main file: {output_info['main_csv']}")
            print(f"📊 Success rate: {output_info['success_rate']:.1f}%")
        else:
            print("❌ No results obtained")

    except KeyboardInterrupt:
        print("\n⏹️ Stopped by user")
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        scraper.close()


if __name__ == "__main__":
    main()