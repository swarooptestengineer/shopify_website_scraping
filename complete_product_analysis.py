#!/usr/bin/env python3

import requests
import json
import pandas as pd
from datetime import datetime

def get_complete_product_analysis(product_handle):
    """Get complete product analysis including all variants and structured data"""
    
    url = f"https://www.westside.com/products/{product_handle}.json"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            product = data.get('product', {})
            return product
        else:
            return None
            
    except Exception as e:
        print(f"Error: {e}")
        return None

def create_comprehensive_csvs(product):
    """Create multiple CSV files with different aspects of the product"""
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # 1. Main Product Information
    main_info = {
        'product_id': product.get('id'),
        'title': product.get('title'),
        'handle': product.get('handle'),
        'vendor': product.get('vendor'),
        'product_type': product.get('product_type'),
        'created_at': product.get('created_at'),
        'updated_at': product.get('updated_at'),
        'published_at': product.get('published_at'),
        'status': product.get('status', 'active'),
        'total_variants': len(product.get('variants', [])),
        'total_images': len(product.get('images', [])),
        'total_options': len(product.get('options', [])),
    }
    
    # Clean description
    desc = product.get('body_html', '')
    main_info['description'] = desc.replace('<p>', '').replace('</p>', '').replace('<br>', ' ').strip()
    
    # Tags processing
    tags = product.get('tags', [])
    main_info['tags'] = ', '.join(tags) if tags else ''
    main_info['total_tags'] = len(tags)
    
    df_main = pd.DataFrame([main_info])
    main_file = f"product_main_info_{timestamp}.csv"
    df_main.to_csv(main_file, index=False, encoding='utf-8-sig')
    
    # 2. All Variants Information
    variants_data = []
    for i, variant in enumerate(product.get('variants', []), 1):
        variant_info = {
            'variant_number': i,
            'variant_id': variant.get('id'),
            'product_id': product.get('id'),
            'title': variant.get('title'),
            'price': variant.get('price'),
            'compare_at_price': variant.get('compare_at_price'),
            'sku': variant.get('sku'),
            'position': variant.get('position'),
            'inventory_policy': variant.get('inventory_policy'),
            'inventory_quantity': variant.get('inventory_quantity'),
            'inventory_management': variant.get('inventory_management'),
            'fulfillment_service': variant.get('fulfillment_service'),
            'weight': variant.get('weight'),
            'weight_unit': variant.get('weight_unit'),
            'requires_shipping': variant.get('requires_shipping'),
            'taxable': variant.get('taxable'),
            'barcode': variant.get('barcode'),
            'grams': variant.get('grams'),
            'image_id': variant.get('image_id'),
            'available': variant.get('available'),
            'option1': variant.get('option1'),
            'option2': variant.get('option2'),
            'option3': variant.get('option3'),
            'created_at': variant.get('created_at'),
            'updated_at': variant.get('updated_at'),
        }
        variants_data.append(variant_info)
    
    if variants_data:
        df_variants = pd.DataFrame(variants_data)
        variants_file = f"product_variants_{timestamp}.csv"
        df_variants.to_csv(variants_file, index=False, encoding='utf-8-sig')
    
    # 3. All Images Information
    images_data = []
    for i, image in enumerate(product.get('images', []), 1):
        image_info = {
            'image_number': i,
            'image_id': image.get('id'),
            'product_id': product.get('id'),
            'position': image.get('position'),
            'src': image.get('src'),
            'width': image.get('width'),
            'height': image.get('height'),
            'alt': image.get('alt'),
            'variant_ids': ', '.join(map(str, image.get('variant_ids', []))),
            'created_at': image.get('created_at'),
            'updated_at': image.get('updated_at'),
        }
        images_data.append(image_info)
    
    if images_data:
        df_images = pd.DataFrame(images_data)
        images_file = f"product_images_{timestamp}.csv"
        df_images.to_csv(images_file, index=False, encoding='utf-8-sig')
    
    # 4. Product Options Information
    options_data = []
    for i, option in enumerate(product.get('options', []), 1):
        option_info = {
            'option_number': i,
            'option_id': option.get('id'),
            'product_id': product.get('id'),
            'name': option.get('name'),
            'position': option.get('position'),
            'values': ', '.join(option.get('values', [])),
            'total_values': len(option.get('values', [])),
        }
        options_data.append(option_info)
    
    if options_data:
        df_options = pd.DataFrame(options_data)
        options_file = f"product_options_{timestamp}.csv"
        df_options.to_csv(options_file, index=False, encoding='utf-8-sig')
    
    return {
        'main_info': main_file,
        'variants': variants_file if variants_data else None,
        'images': images_file if images_data else None,
        'options': options_file if options_data else None,
    }

def print_comprehensive_summary(product):
    """Print a comprehensive summary of all product data"""
    
    print("\n" + "=" * 80)
    print("COMPREHENSIVE PRODUCT DATA ANALYSIS")
    print("=" * 80)
    
    # Basic Information
    print("BASIC PRODUCT INFORMATION:")
    print(f"  Product ID: {product.get('id')}")
    print(f"  Title: {product.get('title')}")
    print(f"  Handle: {product.get('handle')}")
    print(f"  Vendor/Brand: {product.get('vendor')}")
    print(f"  Product Type: {product.get('product_type')}")
    print(f"  Status: {product.get('status', 'active')}")
    
    # Description
    desc = product.get('body_html', '')
    clean_desc = desc.replace('<p>', '').replace('</p>', '').replace('<br>', ' ').strip()
    print(f"\nDESCRIPTION:")
    print(f"  {clean_desc}")
    
    # Pricing Analysis
    variants = product.get('variants', [])
    if variants:
        prices = [float(v.get('price', 0)) for v in variants if v.get('price')]
        compare_prices = [float(v.get('compare_at_price', 0)) for v in variants if v.get('compare_at_price')]
        
        print(f"\nPRICING ANALYSIS:")
        print(f"  Current Prices: Rs.{min(prices)} - Rs.{max(prices)}" if len(set(prices)) > 1 else f"Rs.{prices[0]}")
        if compare_prices:
            print(f"  Compare Prices: Rs.{min(compare_prices)} - Rs.{max(compare_prices)}" if len(set(compare_prices)) > 1 else f"Rs.{compare_prices[0]}")
            max_discount = max([(cp - p) / cp * 100 for p, cp in zip(prices, compare_prices) if cp > 0])
            print(f"  Maximum Discount: {max_discount:.1f}%")
    
    # Variants Analysis
    print(f"\nVARIANTS ANALYSIS:")
    print(f"  Total Variants: {len(variants)}")
    if variants:
        available_variants = sum(1 for v in variants if v.get('available'))
        print(f"  Available Variants: {available_variants}")
        
        # SKU information
        skus = [v.get('sku', '') for v in variants if v.get('sku')]
        if skus:
            print(f"  SKU Range: {skus[0]} - {skus[-1]}" if len(skus) > 1 else f"SKU: {skus[0]}")
        
        # Weight information
        weights = [v.get('weight', 0) for v in variants if v.get('weight')]
        if weights:
            print(f"  Weight: {weights[0]} grams" if len(set(weights)) == 1 else f"Weight Range: {min(weights)} - {max(weights)} grams")
    
    # Options Analysis
    options = product.get('options', [])
    print(f"\nPRODUCT OPTIONS:")
    for i, option in enumerate(options, 1):
        values = option.get('values', [])
        print(f"  {i}. {option.get('name')}: {', '.join(values)} ({len(values)} options)")
    
    # Images Analysis
    images = product.get('images', [])
    print(f"\nIMAGES ANALYSIS:")
    print(f"  Total Images: {len(images)}")
    if images:
        sizes = [(img.get('width', 0), img.get('height', 0)) for img in images if img.get('width')]
        if sizes:
            unique_sizes = list(set(sizes))
            print(f"  Image Sizes: {unique_sizes}")
    
    # Tags Analysis
    tags = product.get('tags', [])
    print(f"\nTAGS ANALYSIS:")
    print(f"  Total Tags: {len(tags)}")
    if tags:
        # Group similar tags
        price_tags = [tag for tag in tags if 'Rs.' in str(tag) or any(price_word in str(tag).lower() for price_word in ['1000', '2000', '1500'])]
        size_tags = [tag for tag in tags if str(tag) in ['XS', 'S', 'M', 'L', 'XL', 'XXL']]
        color_tags = [tag for tag in tags if str(tag).lower() in ['blue', 'indigo', 'black', 'white', 'red', 'green']]
        
        if price_tags:
            print(f"  Price-related tags: {', '.join(price_tags)}")
        if size_tags:
            print(f"  Size tags: {', '.join(size_tags)}")
        if color_tags:
            print(f"  Color tags: {', '.join(color_tags)}")
    
    # Timestamps
    print(f"\nTIMESTAMPS:")
    print(f"  Created: {product.get('created_at')}")
    print(f"  Last Updated: {product.get('updated_at')}")
    print(f"  Published: {product.get('published_at')}")
    
    print("=" * 80)

def main():
    handle = "eta-indigo-floral-embroidered-relaxed-fit-shirt-301032450"
    
    print("COMPLETE WESTSIDE PRODUCT DATA EXTRACTOR")
    print("=" * 50)
    print(f"Extracting all available data for: {handle}")
    
    # Get complete product data
    product_data = get_complete_product_analysis(handle)
    
    if product_data:
        # Print comprehensive summary
        print_comprehensive_summary(product_data)
        
        # Create multiple structured CSV files
        files = create_comprehensive_csvs(product_data)
        
        print(f"\nSTRUCTURED DATA FILES CREATED:")
        print("=" * 40)
        for data_type, filename in files.items():
            if filename:
                print(f"{data_type.upper()}: {filename}")
        
        print(f"\nSUCCESS!")
        print(f"All available product data has been extracted and structured!")
        
    else:
        print("Failed to retrieve product data")

if __name__ == "__main__":
    main()