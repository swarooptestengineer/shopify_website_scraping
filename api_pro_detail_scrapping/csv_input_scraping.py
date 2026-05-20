import requests
import csv
import json
import pandas as pd
from urllib.parse import urlparse
import time
import os


class ShopifyProductScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })

    def extract_shop_domain(self, url):
        """Extract shop domain from Shopify URL"""
        parsed = urlparse(url)
        return parsed.netloc

    def get_product_by_id(self, shop_domain, product_id):
        """Get product details using product ID"""
        api_url = f"https://{shop_domain}/products/{product_id}.json"

        try:
            response = self.session.get(api_url, timeout=10)
            if response.status_code == 200:
                return response.json()
            else:
                print(f"Error: HTTP {response.status_code} for product {product_id}")
                return None
        except requests.exceptions.RequestException as e:
            print(f"Request failed for product {product_id}: {e}")
            return None

    def get_product_by_url(self, product_url):
        """Get product details from product URL"""
        try:
            # Extract shop domain
            shop_domain = self.extract_shop_domain(product_url)

            # Add .json to the URL to get JSON response
            if not product_url.endswith('.json'):
                json_url = product_url.rstrip('/') + '.json'
            else:
                json_url = product_url

            response = self.session.get(json_url, timeout=10)
            if response.status_code == 200:
                return response.json()
            else:
                print(f"Error: HTTP {response.status_code} for URL {product_url}")
                return None
        except requests.exceptions.RequestException as e:
            print(f"Request failed for URL {product_url}: {e}")
            return None

    def extract_product_data(self, product_json):
        """Extract relevant product data from JSON response"""
        if not product_json or 'product' not in product_json:
            return None

        product = product_json['product']

        # Extract basic product info
        product_data = {
            'id': product.get('id', ''),
            'title': product.get('title', ''),
            'handle': product.get('handle', ''),
            'description': product.get('body_html', '').replace('<p>', '').replace('</p>', '').replace('<br>', ' '),
            'vendor': product.get('vendor', ''),
            'product_type': product.get('product_type', ''),
            'created_at': product.get('created_at', ''),
            'updated_at': product.get('updated_at', ''),
            'published_at': product.get('published_at', ''),
            'status': product.get('status', ''),
            'tags': ', '.join(product.get('tags', [])) if product.get('tags') else '',
        }

        # Extract variant information
        variants = product.get('variants', [])
        if variants:
            # Get first variant details (you can modify this to get all variants)
            first_variant = variants[0]
            product_data.update({
                'variant_id': first_variant.get('id', ''),
                'price': first_variant.get('price', ''),
                'compare_at_price': first_variant.get('compare_at_price', ''),
                'sku': first_variant.get('sku', ''),
                'barcode': first_variant.get('barcode', ''),
                'inventory_quantity': first_variant.get('inventory_quantity', ''),
                'weight': first_variant.get('weight', ''),
                'weight_unit': first_variant.get('weight_unit', ''),
                'variant_title': first_variant.get('title', ''),
            })

        # Extract image URLs
        images = product.get('images', [])
        if images:
            product_data['image_urls'] = ', '.join([img.get('src', '') for img in images])
            product_data['featured_image'] = images[0].get('src', '') if images else ''
        else:
            product_data['image_urls'] = ''
            product_data['featured_image'] = ''

        # Extract options (like size, color, etc.)
        options = product.get('options', [])
        for i, option in enumerate(options[:3]):  # Limit to first 3 options
            product_data[f'option_{i + 1}_name'] = option.get('name', '')
            product_data[f'option_{i + 1}_values'] = ', '.join(option.get('values', []))

        return product_data

    def save_to_csv(self, products_data, filename='shopify_products.csv'):
        """Save product data to CSV file"""
        if not products_data:
            print("No data to save")
            return

        # Get all possible field names from all products
        fieldnames = set()
        for product in products_data:
            fieldnames.update(product.keys())

        fieldnames = sorted(list(fieldnames))

        with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(products_data)

        print(f"Data saved to {filename}")

    def read_csv_urls(self, csv_path, url_column='product_url'):
        """Read product URLs from CSV file"""
        try:
            df = pd.read_csv(csv_path)
            if url_column not in df.columns:
                print(f"Error: Column '{url_column}' not found in CSV file")
                print(f"Available columns: {list(df.columns)}")
                return None, None

            # Get URLs and original data
            urls = df[url_column].dropna().tolist()
            original_data = df.to_dict('records')

            print(f"Found {len(urls)} product URLs in the CSV file")
            return urls, original_data

        except FileNotFoundError:
            print(f"Error: CSV file '{csv_path}' not found")
            return None, None
        except Exception as e:
            print(f"Error reading CSV file: {e}")
            return None, None

    def merge_with_original_data(self, scraped_data, original_data, url_column='product_url'):
        """Merge scraped data with original CSV data"""
        merged_data = []

        # Create a mapping of URLs to scraped data
        scraped_dict = {}
        for item in scraped_data:
            # Try to match by product handle or ID
            for orig in original_data:
                orig_url = orig.get(url_column, '')
                if orig_url and (item.get('handle', '') in orig_url or str(item.get('id', '')) in orig_url):
                    scraped_dict[orig_url] = item
                    break

        # Merge data
        for orig_row in original_data:
            url = orig_row.get(url_column, '')
            merged_row = orig_row.copy()  # Start with original data

            # Add scraped data if available
            if url in scraped_dict:
                # Add prefix to scraped columns to avoid conflicts
                scraped_item = scraped_dict[url]
                for key, value in scraped_item.items():
                    prefixed_key = f"scraped_{key}"
                    merged_row[prefixed_key] = value
                merged_row['scraping_status'] = 'Success'
            else:
                merged_row['scraping_status'] = 'Failed'

            merged_data.append(merged_row)

        return merged_data

    def scrape_from_csv(self, csv_path, url_column='product_url', output_file=None):
        """NEW METHOD: Scrape products from CSV file"""
        # Read URLs from CSV
        urls, original_data = self.read_csv_urls(csv_path, url_column)
        if not urls:
            return

        # Generate output filename if not provided
        if not output_file:
            base_name = os.path.splitext(os.path.basename(csv_path))[0]
            output_file = f"{base_name}_scraped.csv"

        print(f"Starting to scrape {len(urls)} products...")
        scraped_products = []

        for i, url in enumerate(urls, 1):
            print(f"Processing {i}/{len(urls)}: {url}")

            # Skip empty or invalid URLs
            if not url or not isinstance(url, str):
                print(f"Skipping invalid URL: {url}")
                continue

            product_json = self.get_product_by_url(url)
            if product_json:
                product_data = self.extract_product_data(product_json)
                if product_data:
                    product_data['source_url'] = url  # Add source URL for reference
                    scraped_products.append(product_data)
                    print(f"✓ Successfully scraped: {product_data.get('title', 'Unknown')}")
                else:
                    print(f"✗ Failed to extract data from: {url}")
            else:
                print(f"✗ Failed to fetch data from: {url}")

            # Be respectful with requests
            time.sleep(1)

        print(f"\nScraping completed. Successfully scraped {len(scraped_products)} out of {len(urls)} products.")

        # Merge with original data and save
        if original_data:
            print("Merging with original CSV data...")
            merged_data = self.merge_with_original_data(scraped_products, original_data, url_column)
            self.save_to_csv(merged_data, output_file)
        else:
            # Save only scraped data if original data not available
            self.save_to_csv(scraped_products, output_file)

        print(f"Results saved to: {output_file}")

        # Print summary
        success_count = len(scraped_products)
        failed_count = len(urls) - success_count
        print(f"\nSummary:")
        print(f"✓ Successful: {success_count}")
        print(f"✗ Failed: {failed_count}")
        print(f"📊 Success rate: {(success_count / len(urls) * 100):.1f}%")

    def scrape_products(self, shop_domain=None, product_ids=None, product_urls=None,
                        output_file='shopify_products.csv'):
        """ORIGINAL METHOD: Main method to scrape products"""
        products_data = []

        if product_urls:
            print("Scraping products from URLs...")
            for url in product_urls:
                print(f"Processing: {url}")
                product_json = self.get_product_by_url(url)
                if product_json:
                    product_data = self.extract_product_data(product_json)
                    if product_data:
                        products_data.append(product_data)
                time.sleep(1)  # Be respectful with requests

        elif shop_domain and product_ids:
            print(f"Scraping products from {shop_domain}...")
            for product_id in product_ids:
                print(f"Processing product ID: {product_id}")
                product_json = self.get_product_by_id(shop_domain, product_id)
                if product_json:
                    product_data = self.extract_product_data(product_json)
                    if product_data:
                        products_data.append(product_data)
                time.sleep(1)  # Be respectful with requests

        else:
            print("Please provide either product URLs or shop domain with product IDs")
            return

        if products_data:
            self.save_to_csv(products_data, output_file)
            print(f"Successfully scraped {len(products_data)} products")
        else:
            print("No products were scraped successfully")


# Usage Examples
if __name__ == "__main__":
    scraper = ShopifyProductScraper()

    # NEW METHOD: Scrape from CSV file (RECOMMENDED)
    csv_file_path = r"D:\swaroop_Windows\shopify_website_scrapping\westside_mens\data\ALL_MENSWEAR_PRODUCTS.csv"
    scraper.scrape_from_csv(
        csv_path=csv_file_path,
        url_column='product_url',  # Name of column containing URLs
        output_file='scraped_results.csv'  # Optional: custom output filename
    )

    # ORIGINAL METHODS (still work exactly the same):

    # Method 1: Using product URLs (recommended)
    # product_urls = [
    #     "https://shop-domain.myshopify.com/products/product-handle",
    # ]
    # scraper.scrape_products(product_urls=product_urls, output_file='products_from_urls.csv')

    # Method 2: Using shop domain and product IDs
    # shop_domain = "shop-domain.myshopify.com"
    # product_ids = ["123456789", "987654321"]
    # scraper.scrape_products(shop_domain=shop_domain, product_ids=product_ids, output_file='products_from_ids.csv')

    # Example with single product URL
    # single_url = "https://www.westside.com/products/eta-indigo-floral-embroidered-relaxed-fit-shirt-301032450"
    # scraper.scrape_products(product_urls=[single_url], output_file='single_product.csv')