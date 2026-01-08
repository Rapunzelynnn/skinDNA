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


def scrape_cosdna_url(url, verbose=True, auto_categorize=True):
    """
    Scrape a cosDNA product page and print results to terminal

    Args:
        url: Full URL to cosDNA product page
        verbose: Whether to print detailed results including ingredients
        auto_categorize: Whether to auto-categorize without user confirmation

    Returns:
        dict: {"success": bool, "data": {...} or None, "error": str or None}
    """
    if verbose:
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

        # Get user confirmation/override for category (only if not auto)
        if auto_categorize:
            final_category = category_result['category']
            final_type = category_result['type']
        else:
            final_category, final_type = get_user_category_confirmation(
                category_result['category'],
                category_result['type']
            )

        # Print results (only in verbose mode)
        if verbose:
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
        error_msg = f"Error fetching page: {e}"
        if verbose:
            print(f"❌ {error_msg}")
        return {
            "success": False,
            "data": None,
            "error": error_msg
        }
    except Exception as e:
        error_msg = f"Error parsing page: {e}"
        if verbose:
            print(f"❌ {error_msg}")
        return {
            "success": False,
            "data": None,
            "error": error_msg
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

    # Find the ingredients list (NEW STRUCTURE: using ul/li instead of table)
    ings_list = soup.find('ul', class_='ings-list')
    if not ings_list:
        return ingredients

    # Find all ingredient items (skip the first one as it's the header)
    items = ings_list.find_all('li')

    for item in items[1:]:  # Skip header row
        # Find all direct child divs
        divs = item.find_all('div', recursive=False)

        if len(divs) >= 5:
            # Div 0: Ingredient name (in span.colors)
            name_div = divs[0]
            ingredient_span = name_div.find('span', class_='colors')
            if ingredient_span:
                name = ingredient_span.get_text(strip=True)
            else:
                name = name_div.get_text(strip=True)

            # Div 1: Function/Purpose
            function_div = divs[1]
            function = function_div.get_text(strip=True).replace('\n', ', ')
            if not function:
                function = 'N/A'

            # Div 2: Acne rating
            acne_div = divs[2]
            acne = acne_div.get_text(strip=True) or 'N/A'

            # Div 3: Irritant rating
            irritant_div = divs[3]
            irritant = irritant_div.get_text(strip=True) or 'N/A'

            # Div 4: Safety rating
            safety_div = divs[4]
            safety = safety_div.get_text(strip=True) or 'N/A'

            # Combine safety ratings (Acne-Irritant-Safety format)
            combined_safety = f"{acne}-{irritant}-{safety}"

            ingredients.append({
                'name': name,
                'function': function,
                'safety': combined_safety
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
    # Get category and type for folder organization
    prod_type = product_data.get('type', 'unknown')
    category = product_data.get('category', 'unknown')

    # Create categorized folder path: data/{type}/{category}/
    categorized_dir = os.path.join(output_dir, prod_type, category)
    os.makedirs(categorized_dir, exist_ok=True)

    # Prepare JSON structure
    json_data = {
        "product_name": product_data['product_name'],
        "category": category,
        "type": prod_type,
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
    filepath = os.path.join(categorized_dir, filename)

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


def extract_urls_from_text(text):
    """
    Intelligently extract cosDNA URLs from any text input

    Handles comma-separated, space-separated, newline-separated,
    or mixed text with URLs embedded

    Args:
        text: String containing URLs (in any format)

    Returns:
        list: Clean list of valid cosDNA URLs
    """
    # URL pattern to match http/https URLs
    url_pattern = r'https?://[^\s,\n\r]+'

    # Find all potential URLs
    potential_urls = re.findall(url_pattern, text)

    # Filter for cosDNA URLs only and clean them
    cosdna_urls = []
    for url in potential_urls:
        # Remove trailing punctuation that might have been captured
        url = re.sub(r'[,.\)>\]]+$', '', url)

        if 'cosdna.com' in url.lower():
            cosdna_urls.append(url.strip())

    # Remove duplicates while preserving order
    seen = set()
    unique_urls = []
    for url in cosdna_urls:
        if url not in seen:
            seen.add(url)
            unique_urls.append(url)

    return unique_urls


def scrape_multiple_urls(input_text):
    """
    Scrape multiple cosDNA URLs from any text input and save to JSON

    Intelligently extracts URLs from comma-separated, space-separated,
    or mixed text input

    Args:
        input_text: String or list containing URLs
                   Can be messy text with URLs embedded

    Returns:
        dict: Summary with successful, failed, and uncategorized products
    """
    # Handle both string and list input
    if isinstance(input_text, list):
        urls = input_text
    else:
        urls = extract_urls_from_text(input_text)

    if not urls:
        print("❌ No valid cosDNA URLs found in input")
        return {"successful": [], "failed": [], "uncategorized": []}

    print(f"\n{'='*80}")
    print(f"🔄 Processing {len(urls)} URL(s)")
    print(f"{'='*80}")

    successful = []
    failed = []
    uncategorized = []

    for i, url in enumerate(urls, 1):
        print(f"\n[{i}/{len(urls)}] {url}", flush=True)
        print("    Fetching...", end="", flush=True)

        try:
            result = scrape_cosdna_url(url, verbose=False, auto_categorize=True)

            if result['success'] and result['data']:
                filepath = export_to_json(result['data'])
                product_name = result['data']['product_name']
                category = result['data']['category']

                if category == 'unknown':
                    print(f" ⚠️  {product_name} (uncategorized)", flush=True)
                    uncategorized.append({
                        "product_name": product_name,
                        "url": url,
                        "filepath": filepath
                    })
                else:
                    print(f" ✅ {product_name} → {category}", flush=True)
                    successful.append({
                        "product_name": product_name,
                        "category": category,
                        "url": url,
                        "filepath": filepath
                    })
            else:
                print(f" ❌ Failed: {result.get('error', 'Unknown error')}", flush=True)
                failed.append({
                    "url": url,
                    "error": result.get('error', 'Unknown error')
                })
        except Exception as e:
            print(f" ❌ Exception: {str(e)}", flush=True)
            failed.append({
                "url": url,
                "error": f"Exception: {str(e)}"
            })

    # Print summary
    print(f"\n{'='*80}")
    print("BATCH PROCESSING SUMMARY")
    print(f"{'='*80}")
    print(f"Total URLs: {len(urls)}")
    print(f"✅ Successfully fetched & categorized: {len(successful)}")
    print(f"⚠️  Fetched but uncategorized: {len(uncategorized)}")
    print(f"❌ Failed to fetch: {len(failed)}")

    if successful:
        print(f"\n✅ SUCCESSFULLY CATEGORIZED ({len(successful)}):")
        for item in successful:
            print(f"   • {item['product_name']} [{item['category']}]")

    if uncategorized:
        print(f"\n⚠️  UNCATEGORIZED PRODUCTS ({len(uncategorized)}):")
        for item in uncategorized:
            print(f"   • {item['product_name']}")

    if failed:
        print(f"\n❌ FAILED TO FETCH ({len(failed)}):")
        for item in failed:
            print(f"   • {item['url']}")
            print(f"     Error: {item['error']}")

    print(f"\n{'='*80}\n")

    return {
        "successful": successful,
        "uncategorized": uncategorized,
        "failed": failed
    }


def main():
    """Main function"""
    print("\n🧴 cosDNA Simple Scraper")
    print("="*80)

    while True:
        print("\nPaste your URL(s) - any format works!")
        print("When done: Type >>> and press Enter to start processing")
        print("-"*80)

        # Read lines until user types '>>>'
        all_lines = []

        try:
            while True:
                try:
                    line = input()

                    # Check for start signal
                    if line.strip() == '>>>':
                        break

                    # Skip empty lines, but keep collecting content
                    if line.strip():
                        all_lines.append(line)

                except EOFError:
                    break

        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!")
            return

        if not all_lines:
            continue

        # Combine all non-empty lines
        input_text = '\n'.join(all_lines)

        # Extract URLs
        urls = extract_urls_from_text(input_text)

        if not urls:
            print("❌ No valid cosDNA URLs found. Please try again.\n")
            continue

        # Always use batch mode with auto-categorization
        if len(urls) == 1:
            print(f"\n📌 Processing 1 URL...")
        else:
            print(f"\n📦 Processing {len(urls)} URLs...")

        try:
            scrape_multiple_urls(urls)
        except KeyboardInterrupt:
            print("\n\n⚠️  Processing interrupted!")
            print("Returning to input prompt...\n")


if __name__ == "__main__":
    main()