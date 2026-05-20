#!/usr/bin/env python3

import requests
import json
import pandas as pd
from datetime import datetime

def get_product_from_api(product_handle):
    """Get product data using Shopify API"""
    
    url = f"https://www.westside.com/products/{product_handle}.json"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    
    try:
        print(f"Fetching product data from API...")
        print(f"URL: {url}")
        
        response = requests.get(url, headers=headers, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            product = data.get('product', {})
            
            print(f"SUCCESS! Product data retrieved")
            return product
        else:
            print(f"API request failed: HTTP {response.status_code}")
            return None
            
    except Exception as e:
        print(f"Error: {e}")
        return None

def format_product_data(product):
    """Format and structure the product data"""
    
    if not product:
        return None
    
    # Basic product info
    formatted = {
        'id': product.get('id'),
        'title': product.get('title', ''),
        'handle': product.get('handle', ''),
        'body_html': product.get('body_html', ''),
        'vendor': product.get('vendor', ''),
        'product_type': product.get('product_type', ''),
        'created_at': product.get('created_at', ''),
        'updated_at': product.get('updated_at', ''),
        'published_at': product.get('published_at', ''),
        'status': product.get('status', ''),
        'tags': ', '.join(product.get('tags', [])),
        'options': product.get('options', []),
        'variants': product.get('variants', []),
        'images': product.get('images', []),
        'image': product.get('image', {}),
    }
    
    return formatted

def save_to_csv(product_data, filename=None):
    """Save product data to CSV"""
    
    if not filename:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"westside_product_api_{timestamp}.csv"
    
    # Prepare main product data
    main_data = {
        'product_id': product_data.get('id'),
        'product_title': product_data.get('title'),
        'product_handle': product_data.get('handle'),
        'vendor': product_data.get('vendor'),
        'product_type': product_data.get('product_type'),
        'description': product_data.get('body_html', '').replace('<p>', '').replace('</p>', '').replace('<br>', ' ').strip(),
        'tags': product_data.get('tags'),
        'status': product_data.get('status'),
        'created_at': product_data.get('created_at'),
        'updated_at': product_data.get('updated_at'),
        'published_at': product_data.get('published_at'),
    }
    
    # Add variant information (first variant for main data)
    variants = product_data.get('variants', [])
    if variants:
        main_variant = variants[0]
        main_data.update({
            'price': main_variant.get('price'),
            'compare_at_price': main_variant.get('compare_at_price'),
            'sku': main_variant.get('sku'),
            'inventory_quantity': main_variant.get('inventory_quantity'),
            'weight': main_variant.get('weight'),
            'option1': main_variant.get('option1'),
            'option2': main_variant.get('option2'),
            'option3': main_variant.get('option3'),
            'available': main_variant.get('available'),
        })
    
    # Add image information
    images = product_data.get('images', [])
    if images:
        main_data['main_image_url'] = images[0].get('src', '')
        main_data['total_images'] = len(images)
        main_data['all_image_urls'] = ' | '.join([img.get('src', '') for img in images])
    
    # Create DataFrame and save
    df = pd.DataFrame([main_data])
    df.to_csv(filename, index=False, encoding='utf-8-sig')
    
    print(f"Product data saved to: {filename}")
    return filename

def display_product_info(product):
    """Display structured product information"""
    
    print("\n" + "=" * 60)
    print("COMPLETE PRODUCT DATA EXTRACTION")
    print("=" * 60)
    
    # Basic Info
    print(f"Product ID: {product.get('id')}")
    print(f"Title: {product.get('title')}")
    print(f"Handle: {product.get('handle')}")
    print(f"Vendor: {product.get('vendor')}")
    print(f"Product Type: {product.get('product_type')}")
    print(f"Status: {product.get('status')}")
    
    # Description
    description = product.get('body_html', '')
    if description:
        # Clean HTML tags for display
        clean_desc = description.replace('<p>', '').replace('</p>', '').replace('<br>', ' ').strip()
        print(f"\nDescription:")
        print(f"{clean_desc[:300]}..." if len(clean_desc) > 300 else clean_desc)
    
    # Tags
    tags = product.get('tags', [])
    if tags:
        print(f"\nTags: {', '.join(tags[:10])}" + ("..." if len(tags) > 10 else ""))
    
    # Variants
    variants = product.get('variants', [])
    print(f"\nVariants: {len(variants)} total")
    if variants:
        print("First variant details:")
        v = variants[0]
        print(f"  Price: Rs.{v.get('price', 0)}")
        print(f"  Compare at Price: Rs.{v.get('compare_at_price') or 'N/A'}")
        print(f"  SKU: {v.get('sku', 'N/A')}")
        print(f"  Available: {v.get('available', 'N/A')}")
        print(f"  Inventory: {v.get('inventory_quantity', 'N/A')}")
        print(f"  Weight: {v.get('weight', 'N/A')} grams")
        print(f"  Options: {v.get('option1', '')} {v.get('option2', '')} {v.get('option3', '')}".strip())
    
    # Images
    images = product.get('images', [])
    print(f"\nImages: {len(images)} total")
    if images:
        print("Image URLs:")
        for i, img in enumerate(images[:5], 1):
            print(f"  {i}. {img.get('src', '')}")
        if len(images) > 5:
            print(f"  ... and {len(images) - 5} more images")
    
    # Options
    options = product.get('options', [])
    if options:
        print(f"\nProduct Options:")
        for i, option in enumerate(options, 1):
            print(f"  {i}. {option.get('name', '')}: {', '.join(option.get('values', []))}")
    
    # Timestamps
    print(f"\nTimestamps:")
    print(f"  Created: {product.get('created_at', 'N/A')}")
    print(f"  Updated: {product.get('updated_at', 'N/A')}")
    print(f"  Published: {product.get('published_at', 'N/A')}")
    
    print("=" * 60)

def main():
    # Extract handle from the URL
    url = "https://www.westside.com/products/eta-indigo-floral-embroidered-relaxed-fit-shirt-301032450"
    handle = "eta-indigo-floral-embroidered-relaxed-fit-shirt-301032450"
    
    print("Westside Product API Data Extractor")
    print("=" * 50)
    print(f"Target URL: {url}")
    print(f"Product Handle: {handle}")
    
    # Get product data from API
    product_data = get_product_from_api(handle)
    
    if product_data:
        # Format the data
        formatted_data = format_product_data(product_data)
        
        # Display detailed information
        display_product_info(formatted_data)
        
        # Save to CSV
        filename = save_to_csv(formatted_data)
        
        print(f"\nSUCCESS!")
        print(f"Complete product data extracted and saved to: {filename}")
        
    else:
        print("\nFAILED to retrieve product data from API")

if __name__ == "__main__":
    main()