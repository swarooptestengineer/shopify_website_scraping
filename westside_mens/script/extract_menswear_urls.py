#!/usr/bin/env python3
"""
Westside Menswear URL Extractor
Simple script to extract product URLs from all menswear collections
"""

import requests
import pandas as pd
import time
from datetime import datetime
import os

class MenswearURLExtractor:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        })
        self.base_url = "https://www.westside.com"

    def extract_collection_handle(self, collection_url):
        """Extract collection handle from URL"""
        if '/collections/' in collection_url:
            handle = collection_url.split('/collections/')[-1].split('?')[0].split('#')[0].rstrip('/')
            return handle
        return None

    def get_products_from_collection(self, collection_handle):
        """Get all products from a collection using API"""
        all_products = []
        page = 1
        
        print(f"  Fetching products from '{collection_handle}'...")
        
        while True:
            try:
                url = f"{self.base_url}/collections/{collection_handle}/products.json?limit=250&page={page}"
                response = self.session.get(url, timeout=30)
                
                if response.status_code != 200:
                    break
                
                data = response.json()
                products = data.get('products', [])
                
                if not products:
                    break
                
                all_products.extend(products)
                print(f"    Page {page}: {len(products)} products (Total: {len(all_products)})")
                page += 1
                time.sleep(1)  # Be respectful
                
            except Exception as e:
                print(f"    Error: {e}")
                break
        
        return all_products

    def extract_urls_from_products(self, products):
        """Convert products to URLs"""
        urls = []
        for product in products:
            handle = product.get('handle')
            if handle:
                url = f"{self.base_url}/products/{handle}"
                urls.append(url)
        return urls

    def save_collection_csv(self, urls, collection_name, collection_handle):
        """Save URLs to a properly named CSV file"""
        if not urls:
            print(f"    No URLs to save for {collection_name}")
            return None

        # Create clean filename
        clean_name = collection_name.replace(' ', '_').replace('&', 'and').replace('/', '_')
        filename = f"{clean_name}.csv"

        # Prepare data
        data = []
        for i, url in enumerate(urls, 1):
            product_handle = url.split('/products/')[-1] if '/products/' in url else ''
            data.append({
                'serial_number': i,
                'product_url': url,
                'product_handle': product_handle,
                'collection_name': collection_name,
                'collection_handle': collection_handle,
                'scraped_at': datetime.now().isoformat()
            })

        # Save to CSV
        df = pd.DataFrame(data)
        df.to_csv(filename, index=False, encoding='utf-8-sig')
        
        print(f"    SUCCESS: Saved {len(urls)} URLs to: {filename}")
        return filename

    def process_all_collections(self):
        """Process all menswear collections"""
        
        # Define all collections with clean names
        collections = [
            ("https://www.westside.com/collections/view-all-menswear", "All_Menswear"),
            ("https://www.westside.com/collections/casual-shirts-for-men", "Casual_Shirts_Men"),
            ("https://www.westside.com/collections/t-shirts-for-men", "T_Shirts_Men"),
            ("https://www.westside.com/collections/polo-t-shirts-for-men", "Polo_T_Shirts_Men"),
            ("https://www.westside.com/collections/sweatshirts-for-men", "Sweatshirts_Men"),
            ("https://www.westside.com/collections/men-jeans", "Men_Jeans"),
            ("https://www.westside.com/collections/casual-trousers-chinos-for-men", "Casual_Trousers_Chinos_Men"),
            ("https://www.westside.com/collections/blazers-and-jackets-for-men", "Blazers_Jackets_Men"),
            ("https://www.westside.com/collections/formal-shirts-for-men", "Formal_Shirts_Men"),
            ("https://www.westside.com/collections/formal-trousers-for-men", "Formal_Trousers_Men"),
            ("https://www.westside.com/collections/joggers-shorts-for-men", "Joggers_Shorts_Men"),
            ("https://www.westside.com/collections/loungewear-sleepwear-for-men", "Loungewear_Sleepwear_Men"),
            ("https://www.westside.com/collections/mens-underwear", "Mens_Underwear"),
            ("https://www.westside.com/collections/trending-now-man", "Trending_Now_Men"),
            ("https://www.westside.com/collections/ethnic-wear-for-man", "Ethnic_Wear_Men"),
            ("https://www.westside.com/collections/new-in-mens-footwear", "New_Mens_Footwear"),
            ("https://www.westside.com/collections/shoes-for-men", "Shoes_Men"),
            ("https://www.westside.com/collections/casual-shoes-for-men", "Casual_Shoes_Men"),
            ("https://www.westside.com/collections/formal-shoes-for-men", "Formal_Shoes_Men"),
            ("https://www.westside.com/collections/sneakers-for-men-online", "Sneakers_Men"),
            ("https://www.westside.com/collections/flip-flop-slides-clog-for-men", "Flip_Flop_Slides_Men")
        ]

        print("Westside Menswear URL Extractor")
        print("=" * 60)
        print(f"Processing {len(collections)} collections...")
        print()

        results = []
        all_unique_urls = set()
        
        for i, (url, name) in enumerate(collections, 1):
            print(f"[{i:2d}/{len(collections)}] Processing: {name}")
            
            # Extract collection handle
            collection_handle = self.extract_collection_handle(url)
            
            if not collection_handle:
                print(f"    X Could not extract handle from URL")
                results.append({
                    'collection_name': name,
                    'collection_handle': 'ERROR',
                    'total_products': 0,
                    'unique_products': 0,
                    'duplicate_products': 0,
                    'status': 'FAILED'
                })
                continue
            
            try:
                # Get products
                products = self.get_products_from_collection(collection_handle)
                
                if not products:
                    print(f"    X No products found")
                    results.append({
                        'collection_name': name,
                        'collection_handle': collection_handle,
                        'total_products': 0,
                        'unique_products': 0,
                        'duplicate_products': 0,
                        'status': 'NO_PRODUCTS'
                    })
                    continue
                
                # Convert to URLs
                urls = self.extract_urls_from_products(products)
                
                # Track duplicates vs unique URLs
                unique_urls_for_this_collection = []
                duplicates_count = 0
                
                for url in urls:
                    if url not in all_unique_urls:
                        all_unique_urls.add(url)
                        unique_urls_for_this_collection.append(url)
                    else:
                        duplicates_count += 1
                
                # Save individual collection CSV
                filename = self.save_collection_csv(urls, name, collection_handle)
                
                results.append({
                    'collection_name': name,
                    'collection_handle': collection_handle,
                    'total_products': len(urls),
                    'unique_products': len(unique_urls_for_this_collection),
                    'duplicate_products': duplicates_count,
                    'csv_file': filename,
                    'status': 'SUCCESS'
                })
                
            except Exception as e:
                print(f"    X Error: {e}")
                results.append({
                    'collection_name': name,
                    'collection_handle': collection_handle,
                    'total_products': 0,
                    'unique_products': 0,
                    'duplicate_products': 0,
                    'status': f'ERROR: {e}'
                })
            
            print()
        
        # Create master consolidated file
        print("Creating consolidated file...")
        self.create_master_file(all_unique_urls)
        
        # Create summary report
        self.create_summary_report(results)
        
        return results, len(all_unique_urls)

    def create_master_file(self, all_urls):
        """Create master file with all unique URLs"""
        if not all_urls:
            return
        
        filename = "../ALL_MENSWEAR_PRODUCTS.csv"
        
        data = []
        for i, url in enumerate(sorted(all_urls), 1):
            product_handle = url.split('/products/')[-1] if '/products/' in url else ''
            data.append({
                'serial_number': i,
                'product_url': url,
                'product_handle': product_handle,
                'category': 'menswear',
                'scraped_at': datetime.now().isoformat()
            })
        
        df = pd.DataFrame(data)
        df.to_csv(filename, index=False, encoding='utf-8-sig')
        
        print(f"SUCCESS: Master file created: {filename} ({len(all_urls)} unique products)")

    def create_summary_report(self, results):
        """Create processing summary"""
        filename = "../PROCESSING_SUMMARY.csv"
        
        df = pd.DataFrame(results)
        df.to_csv(filename, index=False, encoding='utf-8-sig')
        
        # Print summary
        print("\n" + "=" * 60)
        print("PROCESSING SUMMARY")
        print("=" * 60)
        
        successful = len([r for r in results if r['status'] == 'SUCCESS'])
        total_products = sum(r['total_products'] for r in results if r['status'] == 'SUCCESS')
        total_unique = sum(r['unique_products'] for r in results if r['status'] == 'SUCCESS')
        total_duplicates = sum(r['duplicate_products'] for r in results if r['status'] == 'SUCCESS')
        
        print(f"Collections Processed: {len(results)}")
        print(f"Successful: {successful}")
        print(f"Total Products Found: {total_products:,}")
        print(f"Unique Products: {total_unique:,}")
        print(f"Duplicate Products: {total_duplicates:,}")
        
        print(f"\nFiles Created:")
        print(f"- ALL_MENSWEAR_PRODUCTS.csv - Master file with all unique products")
        print(f"- PROCESSING_SUMMARY.csv - Processing details (includes duplicate counts)")
        
        success_results = [r for r in results if r['status'] == 'SUCCESS']
        success_results.sort(key=lambda x: x['total_products'], reverse=True)
        
        print(f"\nTop Collections:")
        for i, result in enumerate(success_results[:10], 1):
            unique = result['unique_products']
            duplicates = result['duplicate_products']
            total = result['total_products']
            print(f"{i:2d}. {result['collection_name']}: {total:,} products ({unique:,} unique, {duplicates:,} duplicates)")
        
        print("=" * 60)
        print("SUCCESS: All done! Check the CSV files for your product URLs.")


def main():
    extractor = MenswearURLExtractor()
    results, unique_count = extractor.process_all_collections()
    print(f"\nExtraction completed! {unique_count:,} unique products found.")


if __name__ == "__main__":
    main()