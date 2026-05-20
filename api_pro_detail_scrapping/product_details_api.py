import requests
import csv
import json
from urllib.parse import urlparse
import time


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

    def scrape_products(self, shop_domain=None, product_ids=None, product_urls=None,
                        output_file='shopify_products.csv'):
        """Main method to scrape products"""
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

    # Method 1: Using product URLs (recommended)
    product_urls = [
        "https://shop-domain.myshopify.com/products/product-handle",
        # Add more product URLs here
    ]

    # Method 2: Using shop domain and product IDs
    shop_domain = "shop-domain.myshopify.com"
    product_ids = ["123456789", "987654321"]  # Replace with actual product IDs

    # Choose one method:

    # Option 1: Scrape from URLs
    # scraper.scrape_products(product_urls=product_urls, output_file='products_from_urls.csv')

    # Option 2: Scrape from product IDs
    # scraper.scrape_products(shop_domain=shop_domain, product_ids=product_ids, output_file='products_from_ids.csv')

    # Example with single product URL
    single_url = "https://www.westside.com/products/eta-indigo-floral-embroidered-relaxed-fit-shirt-301032450"
    scraper.scrape_products(product_urls=[single_url], output_file='single_product.csv')