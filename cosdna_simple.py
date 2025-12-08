#!/usr/bin/env python3
"""
Simple cosDNA Scraper - Paste URL, Get Results
"""

import requests
from bs4 import BeautifulSoup
import re
import json
import os
from datetime import datetime
from categorization import detect_category, get_user_category_confirmation


def scrape_cosdna_url(url):
    """
    Scrape a cosDNA product page and print results to terminal

    Args:
        url: Full URL to cosDNA product page

    Returns:
        dict: {"success": bool, "data": {...} or None, "error": str or None}
    """
    print(f"\n{'='*80}")
    print(f"Fetching: {url}")
    print(f"{'='*80}\n")

    try:
        # Fetch the page
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()

        # Parse HTML
        soup = BeautifulSoup(response.content, 'html.parser')

        # Extract product name
        product_name = extract_product_name(soup)

        # Extract ingredients
        ingredients = extract_ingredients(soup)

        # Detect product category
        category_result = detect_category(product_name, ingredients)

        # Get user confirmation/override for category
        final_category, final_type = get_user_category_confirmation(
            category_result['category'],
            category_result['type']
        )

        # Print results
        print_results(product_name, ingredients, final_category)

        # Return data for export
        return {
            "success": True,
            "data": {
                "product_name": product_name,
                "url": url,
                "category": final_category,
                "type": final_type,
                "ingredients": ingredients
            },
            "error": None
        }

    except requests.RequestException as e:
        print(f"❌ Error fetching page: {e}")
        return {
            "success": False,
            "data": None,
            "error": f"Error fetching page: {e}"
        }
    except Exception as e:
        print(f"❌ Error parsing page: {e}")
        return {
            "success": False,
            "data": None,
            "error": f"Error parsing page: {e}"
        }


def extract_product_name(soup):
    """Extract product name from the page"""
    # Try to get from title
    title = soup.find('title')
    if title:
        product_name = title.get_text().replace(' ingredients list | CosDNA', '').strip()
        if product_name:
            return product_name
    
    # Try to get from JSON data in page
    script_data = soup.find('div', class_='block-prodname')
    if script_data and 'x-init' in script_data.attrs:
        init_data = script_data.attrs['x-init']
        match = re.search(r'brand_name&quot;:&quot;(.+?)&quot;.*?name&quot;:&quot;(.+?)&quot;', init_data)
        if match:
            brand = match.group(1)
            name = match.group(2)
            return f"{brand} {name}"
    
    return "Unknown Product"


def extract_ingredients(soup):
    """Extract ingredients from the page"""
    ingredients = []
    
    # Find the ingredients table
    table = soup.find('table', class_='w-full')
    if not table:
        return ingredients
    
    # Find all ingredient rows
    rows = table.find_all('tr', class_='tr-i')
    
    for row in rows:
        cells = row.find_all('td')
        
        if len(cells) >= 5:
            # Ingredient name (first cell)
            name_cell = cells[0]
            ingredient_name = name_cell.find('span', class_='colors')
            if ingredient_name:
                name = ingredient_name.get_text(strip=True)
            else:
                name = name_cell.get_text(strip=True)
            
            # Function (second cell)
            function_cell = cells[1]
            function = function_cell.get_text(strip=True).replace('\n', ', ')
            if not function:
                function = 'N/A'
            
            # Safety rating (fifth cell)
            safety_cell = cells[4]
            safety_spans = safety_cell.find_all('span', class_='safety')
            if safety_spans:
                safety = '-'.join([s.get_text(strip=True) for s in safety_spans])
            else:
                safety = 'N/A'
            
            ingredients.append({
                'name': name,
                'function': function,
                'safety': safety
            })
    
    return ingredients


def sanitize_filename(product_name):
    """
    Sanitize product name for use as filename

    Args:
        product_name: Product name string

    Returns:
        Sanitized filename string
    """
    # Handle empty string edge case
    if not product_name or not product_name.strip():
        return "unknown_product"

    # Remove invalid filename characters: / \ : * ? " < > |
    invalid_chars = r'[/\\:*?"<>|]'
    sanitized = re.sub(invalid_chars, '', product_name)

    # Replace spaces with underscores
    sanitized = sanitized.replace(' ', '_')

    # Remove any remaining problematic characters (keep alphanumeric, underscore, hyphen, period)
    sanitized = re.sub(r'[^\w\-.]', '', sanitized)

    # Limit to 100 characters
    sanitized = sanitized[:100]

    # Handle edge case where sanitization results in empty string
    if not sanitized:
        return "unknown_product"

    return sanitized


def export_to_json(product_data, output_dir='data'):
    """
    Export product data to JSON file

    Args:
        product_data: Dict containing product_name, url, and ingredients
        output_dir: Directory to save JSON files (default: 'data')

    Returns:
        filepath: Path to saved JSON file
    """
    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)

    # Prepare JSON structure
    json_data = {
        "product_name": product_data['product_name'],
        "category": product_data.get('category', 'unknown'),
        "type": product_data.get('type', 'unknown'),
        "url": product_data['url'],
        "scraped_at": datetime.now().isoformat(),
        "total_ingredients": len(product_data['ingredients']),
        "ingredients": [
            {
                "position": i + 1,
                "name": ing['name'],
                "function": ing['function'],
                "safety": ing['safety']
            }
            for i, ing in enumerate(product_data['ingredients'])
        ]
    }

    # Create filename from product name (sanitized)
    sanitized_name = sanitize_filename(product_data['product_name'])
    filename = f"{sanitized_name}.json"
    filepath = os.path.join(output_dir, filename)

    # Write to JSON file
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(json_data, f, indent=2, ensure_ascii=False)

    return filepath


def print_results(product_name, ingredients, category=None):
    """Print results to terminal in clean format"""
    print(f"{'='*80}")
    print(f"PRODUCT: {product_name}")
    if category:
        print(f"CATEGORY: {category}")
    print(f"{'='*80}")
    print(f"Total Ingredients: {len(ingredients)}\n")
    
    if not ingredients:
        print("⚠️  No ingredients found!")
        return
    
    # Print table header
    print(f"{'No.':<5} {'Ingredient':<40} {'Function':<20} {'Safety':<10}")
    print(f"{'-'*80}")
    
    # Print each ingredient
    for i, ing in enumerate(ingredients, 1):
        name = ing['name'][:39] if len(ing['name']) > 39 else ing['name']
        function = ing['function'][:19] if len(ing['function']) > 19 else ing['function']
        safety = ing['safety']
        
        print(f"{i:<5} {name:<40} {function:<20} {safety:<10}")
    
    print(f"{'-'*80}\n")
    
    # Print simple list
    print("INGREDIENT LIST (for copying):")
    print(f"{'='*80}")
    for i, ing in enumerate(ingredients, 1):
        print(f"{i}. {ing['name']}")
    
    print(f"\n{'='*80}")
    print("✅ Done!")
    print(f"{'='*80}\n")


def scrape_multiple_urls(urls):
    """
    Scrape multiple cosDNA URLs and save to JSON

    Args:
        urls: List of cosDNA product URLs

    Returns:
        list: Results for each URL with success status and filepath
    """
    results = []

    for i, url in enumerate(urls, 1):
        print(f"\n[{i}/{len(urls)}] {url}")

        if 'cosdna.com' not in url:
            print("❌ Invalid URL - skipping")
            results.append({"url": url, "success": False, "error": "Not a cosDNA URL"})
            continue

        result = scrape_cosdna_url(url)

        if result['success'] and result['data']:
            filepath = export_to_json(result['data'])
            print(f"✅ Saved: {filepath}")
            results.append({"url": url, "success": True, "filepath": filepath})
        else:
            results.append({"url": url, "success": False, "error": result.get('error')})

    successful = sum(1 for r in results if r['success'])
    print(f"\n{'='*80}")
    print(f"Completed: {successful}/{len(urls)} successful")
    print(f"{'='*80}\n")

    return results


def main():
    """Main function"""
    print("\n🧴 cosDNA Simple Scraper")
    print("="*80)
    print("Paste a cosDNA product URL to extract ingredients\n")

    # Track processed products
    processed = []

    # Continuous processing loop
    while True:
        # Get URL from user
        if len(processed) == 0:
            url = input("Enter cosDNA product URL: ").strip()
        else:
            url = input("\nEnter next URL (or press Enter to exit): ").strip()

        # If empty input, exit loop
        if not url:
            break

        # Basic URL validation
        if 'cosdna.com' not in url:
            print("❌ Please provide a valid cosDNA URL")
            continue

        # Scrape and display
        result = scrape_cosdna_url(url)

        # If successful, save to JSON
        if result['success'] and result['data']:
            try:
                filepath = export_to_json(result['data'])
                print(f"\n✅ Successfully saved to: {filepath}")

                # Track processed product
                processed.append({
                    "product_name": result['data']['product_name'],
                    "filepath": filepath
                })
            except Exception as e:
                print(f"❌ Error saving to JSON: {e}")

    # Display session summary
    print("\n" + "="*80)
    print("SESSION SUMMARY")
    print("="*80)
    print(f"Products processed: {len(processed)}\n")

    if processed:
        print("Saved files:")
        for i, product in enumerate(processed, 1):
            print(f"{i}. {product['filepath']}")

        print(f"\nAll files saved in: ./data/")

    print("="*80 + "\n")


if __name__ == "__main__":
    main()