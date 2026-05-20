import requests
import json
import pandas as pd
import sqlite3
import time
from datetime import datetime
import os


class WestsideProductScraper:
    def __init__(self, store_url="https://westside.com"):
        self.store_url = store_url.rstrip('/')
        self.products = []
        self.collections = []
        self.db_name = 'westside_products.db'
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })

    def setup_database(self):
        """Create SQLite database and tables"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        # Collections table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS collections (
                id INTEGER PRIMARY KEY,
                handle TEXT UNIQUE,
                title TEXT,
                description TEXT,
                products_count INTEGER,
                image_url TEXT,
                updated_at TEXT,
                scraped_at TEXT
            )
        ''')

        # Products table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY,
                title TEXT,
                handle TEXT UNIQUE,
                body_html TEXT,
                vendor TEXT,
                product_type TEXT,
                tags TEXT,
                created_at TEXT,
                updated_at TEXT,
                scraped_at TEXT
            )
        ''')

        # Variants table (for different sizes, colors, etc.)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS variants (
                id INTEGER PRIMARY KEY,
                product_id INTEGER,
                title TEXT,
                price REAL,
                compare_at_price REAL,
                sku TEXT,
                position INTEGER,
                inventory_quantity INTEGER,
                available BOOLEAN,
                option1 TEXT,
                option2 TEXT,
                option3 TEXT,
                weight REAL,
                FOREIGN KEY (product_id) REFERENCES products (id)
            )
        ''')

        # Images table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS images (
                id INTEGER PRIMARY KEY,
                product_id INTEGER,
                src TEXT,
                alt_text TEXT,
                position INTEGER,
                width INTEGER,
                height INTEGER,
                FOREIGN KEY (product_id) REFERENCES products (id)
            )
        ''')

        conn.commit()
        conn.close()
        print("✅ Database setup complete")

    def get_collections(self):
        """Scrape all collections from Westside"""
        try:
            print("🔍 Fetching collections...")
            url = f"{self.store_url}/collections.json"
            response = self.session.get(url, timeout=30)

            if response.status_code == 200:
                data = response.json()
                self.collections = data.get('collections', [])
                print(f"✅ Found {len(self.collections)} collections")
                self.save_collections_to_db()
                return self.collections
            else:
                print(f"❌ Failed to fetch collections: {response.status_code}")
                return []

        except Exception as e:
            print(f"❌ Error fetching collections: {e}")
            return []

    def get_all_products(self):
        """Scrape all products with pagination"""
        print("🔍 Starting product scraping...")
        all_products = []
        page = 1

        while True:
            try:
                url = f"{self.store_url}/products.json?limit=250&page={page}"
                print(f"📄 Fetching page {page}...")

                response = self.session.get(url, timeout=30)

                if response.status_code != 200:
                    print(f"⚠️ Failed to fetch page {page}: {response.status_code}")
                    break

                data = response.json()
                products = data.get('products', [])

                if not products:
                    print(f"✅ No more products found. Stopped at page {page}")
                    break

                all_products.extend(products)
                print(f"✅ Page {page}: Found {len(products)} products (Total: {len(all_products)})")
                page += 1

                # Be respectful with rate limiting
                time.sleep(1)

            except Exception as e:
                print(f"❌ Error on page {page}: {e}")
                break

        self.products = all_products
        print(f"🎉 Scraping complete! Total products: {len(all_products)}")
        return all_products

    def get_products_by_collection(self, collection_handle):
        """Get products from a specific collection"""
        try:
            url = f"{self.store_url}/collections/{collection_handle}/products.json"
            response = self.session.get(url, timeout=30)

            if response.status_code == 200:
                data = response.json()
                return data.get('products', [])
            else:
                print(f"Failed to fetch collection {collection_handle}: {response.status_code}")
                return []

        except Exception as e:
            print(f"Error fetching collection {collection_handle}: {e}")
            return []

    def save_collections_to_db(self):
        """Save collections to database"""
        if not self.collections:
            return

        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        for collection in self.collections:
            cursor.execute('''
                INSERT OR REPLACE INTO collections 
                (id, handle, title, description, products_count, image_url, updated_at, scraped_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                collection['id'],
                collection['handle'],
                collection['title'],
                collection.get('body_html', ''),
                collection.get('products_count', 0),
                collection.get('image', {}).get('src', '') if collection.get('image') else '',
                collection.get('updated_at'),
                datetime.now().isoformat()
            ))

        conn.commit()
        conn.close()
        print(f"💾 Saved {len(self.collections)} collections to database")

    def save_products_to_db(self):
        """Save all products, variants, and images to database"""
        if not self.products:
            return

        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        for product in self.products:
            # Save product
            cursor.execute('''
                INSERT OR REPLACE INTO products 
                (id, title, handle, body_html, vendor, product_type, tags, created_at, updated_at, scraped_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                product['id'],
                product['title'],
                product['handle'],
                product.get('body_html', ''),
                product.get('vendor', ''),
                product.get('product_type', ''),
                ', '.join(product.get('tags', [])),
                product.get('created_at'),
                product.get('updated_at'),
                datetime.now().isoformat()
            ))

            # Save variants
            for variant in product.get('variants', []):
                cursor.execute('''
                    INSERT OR REPLACE INTO variants 
                    (id, product_id, title, price, compare_at_price, sku, position, 
                     inventory_quantity, available, option1, option2, option3, weight)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    variant['id'],
                    product['id'],
                    variant['title'],
                    float(variant.get('price', 0)),
                    float(variant.get('compare_at_price', 0)) if variant.get('compare_at_price') else None,
                    variant.get('sku', ''),
                    variant.get('position', 0),
                    variant.get('inventory_quantity', 0),
                    variant.get('available', False),
                    variant.get('option1'),
                    variant.get('option2'),
                    variant.get('option3'),
                    float(variant.get('weight', 0)) if variant.get('weight') else None
                ))

            # Save images
            for i, image in enumerate(product.get('images', [])):
                cursor.execute('''
                    INSERT OR REPLACE INTO images 
                    (id, product_id, src, alt_text, position, width, height)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (
                    image.get('id', f"{product['id']}_{i}"),
                    product['id'],
                    image['src'],
                    image.get('alt'),
                    image.get('position', i),
                    image.get('width'),
                    image.get('height')
                ))

        conn.commit()
        conn.close()
        print(f"💾 Saved {len(self.products)} products to database")

    def export_to_csv(self):
        """Export data to CSV files"""
        conn = sqlite3.connect(self.db_name)

        # Export products with main variant info
        query = '''
        SELECT 
            p.id,
            p.title,
            p.handle,
            p.vendor,
            p.product_type,
            p.tags,
            v.price,
            v.compare_at_price,
            v.sku,
            v.available,
            v.inventory_quantity,
            p.created_at,
            p.updated_at
        FROM products p
        LEFT JOIN variants v ON p.id = v.product_id AND v.position = 1
        '''

        products_df = pd.read_sql_query(query, conn)
        products_df.to_csv('westside_products.csv', index=False)

        # Export all variants
        variants_df = pd.read_sql_query("SELECT * FROM variants", conn)
        variants_df.to_csv('westside_variants.csv', index=False)

        # Export collections
        collections_df = pd.read_sql_query("SELECT * FROM collections", conn)
        collections_df.to_csv('westside_collections.csv', index=False)

        # Export images
        images_df = pd.read_sql_query("SELECT * FROM images", conn)
        images_df.to_csv('westside_images.csv', index=False)

        conn.close()
        print("📊 Data exported to CSV files:")
        print("  - westside_products.csv")
        print("  - westside_variants.csv")
        print("  - westside_collections.csv")
        print("  - westside_images.csv")

    def get_summary_stats(self):
        """Print summary statistics"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        # Product count
        cursor.execute("SELECT COUNT(*) FROM products")
        product_count = cursor.fetchone()[0]

        # Variant count
        cursor.execute("SELECT COUNT(*) FROM variants")
        variant_count = cursor.fetchone()[0]

        # Collection count
        cursor.execute("SELECT COUNT(*) FROM collections")
        collection_count = cursor.fetchone()[0]

        # Top categories
        cursor.execute("""
            SELECT product_type, COUNT(*) as count 
            FROM products 
            WHERE product_type != '' 
            GROUP BY product_type 
            ORDER BY count DESC 
            LIMIT 10
        """)
        top_categories = cursor.fetchall()

        # Price range
        cursor.execute("SELECT MIN(price), MAX(price), AVG(price) FROM variants WHERE price > 0")
        price_stats = cursor.fetchone()

        conn.close()

        print("\n" + "=" * 50)
        print("📊 WESTSIDE SCRAPING SUMMARY")
        print("=" * 50)
        print(f"🛍️  Total Products: {product_count:,}")
        print(f"🎯 Total Variants: {variant_count:,}")
        print(f"📁 Total Collections: {collection_count}")
        print(f"💰 Price Range: ₹{price_stats[0]:.2f} - ₹{price_stats[1]:.2f}")
        print(f"💰 Average Price: ₹{price_stats[2]:.2f}")

        print(f"\n🏷️  Top Categories:")
        for category, count in top_categories:
            print(f"   • {category}: {count} products")
        print("=" * 50)

    def run_full_scrape(self):
        """Run complete scraping process"""
        print("🚀 Starting Westside product scraping...")

        # Setup database
        self.setup_database()

        # Get collections
        self.get_collections()

        # Get all products
        self.get_all_products()

        # Save to database
        self.save_products_to_db()

        # Export to CSV
        self.export_to_csv()

        # Show summary
        self.get_summary_stats()

        print("✅ Scraping completed successfully!")


# Main execution
if __name__ == "__main__":
    scraper = WestsideProductScraper()
    scraper.run_full_scrape()