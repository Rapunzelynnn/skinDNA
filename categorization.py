"""
Product Categorization Module

Automatically categorizes cosmetic products into types and categories
based on product names and ingredients.
"""

import re


# ============================================================================
# CATEGORY DEFINITIONS
# ============================================================================

CATEGORY_KEYWORDS = {
    # Skincare categories
    'cream': {
        'keywords': ['cream', 'moisturizer', 'moisturiser', 'lotion', 'balm', 'gel cream'],
        'type': 'skincare',
        'category': 'cream'
    },
    'facial oil': {
        'keywords': ['facial oil', 'face oil'],
        'type': 'skincare',
        'category': 'facial oil'
    },
    'serum': {
        'keywords': ['serum', 'essence', 'ampoule', 'treatment', 'concentrate'],
        'type': 'skincare',
        'category': 'serum'
    },

    # Cleanse categories
    'face wash': {
        'keywords': ['cleanser', 'face wash', 'facial wash', 'cleansing gel', 'cleansing foam', 'foaming cleanser'],
        'type': 'cleanse',
        'category': 'face wash'
    },
    'makeup removal': {
        'keywords': ['makeup remover', 'cleansing oil', 'cleansing balm', 'micellar', 'makeup removal'],
        'type': 'cleanse',
        'category': 'makeup removal'
    },

    # Makeup categories
    'sunscreen': {
        'keywords': ['sunscreen', 'sun screen', 'sun cream', 'uv protector', 'spf'],
        'type': 'makeup',
        'category': 'sunscreen'
    },
    'primer': {
        'keywords': ['primer', 'base'],
        'type': 'makeup',
        'category': 'primer'
    },
    'foundation': {
        'keywords': ['foundation', 'bb cream', 'cc cream', 'cushion'],
        'type': 'makeup',
        'category': 'foundation'
    },
    'concealer': {
        'keywords': ['concealer'],
        'type': 'makeup',
        'category': 'concealer'
    },
    'contour': {
        'keywords': ['contour', 'bronzer', 'shading'],
        'type': 'makeup',
        'category': 'contour'
    },
    'blush': {
        'keywords': ['blush'],
        'type': 'makeup',
        'category': 'blush'
    },

    # Hair categories
    'wash': {
        'keywords': ['shampoo', 'hair wash', 'scalp cleanser'],
        'type': 'hair',
        'category': 'wash'
    },
    'leave-in': {
        'keywords': ['conditioner', 'hair mask', 'hair treatment', 'leave-in', 'leave in'],
        'type': 'hair',
        'category': 'leave-in'
    },
    'hair oil': {
        'keywords': ['hair oil', 'hair serum'],
        'type': 'hair',
        'category': 'hair oil'
    }
}

# Ingredient indicators for oil type detection
HAIR_OIL_INDICATORS = [
    'coconut oil', 'argan oil', 'keratin', 'panthenol',
    'dimethicone', 'cyclomethicone', 'amodimethicone'
]

FACIAL_OIL_INDICATORS = [
    'jojoba oil', 'rosehip oil', 'squalane', 'marula oil',
    'camellia oil', 'evening primrose oil', 'sea buckthorn'
]

UV_FILTERS = [
    'titanium dioxide', 'zinc oxide', 'avobenzone', 'octinoxate',
    'octocrylene', 'homosalate', 'octisalate', 'ethylhexyl methoxycinnamate',
    'butyl methoxydibenzoylmethane', 'bemotrizinol', 'tinosorb'
]


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def extract_spf_from_name(product_name):
    """
    Extract SPF value from product name

    Args:
        product_name: Product name string

    Returns:
        int or None: SPF value if found, None otherwise
    """
    spf_pattern = r'spf\s*(\d+)'
    match = re.search(spf_pattern, product_name.lower())
    return int(match.group(1)) if match else None


def has_uv_filters(ingredients):
    """
    Check if product contains UV filter ingredients

    Args:
        ingredients: List of ingredient dictionaries

    Returns:
        bool: True if UV filters found
    """
    ingredient_text = ' '.join([ing['name'].lower() for ing in ingredients])
    return any(uv_filter in ingredient_text for uv_filter in UV_FILTERS)


def detect_oil_type(product_name, ingredients):
    """
    Determine if an oil product is facial oil or hair oil based on ingredients
    Uses partial matching to handle ingredient name variations (e.g., "Rosehip Fruit Oil" matches "rosehip oil")

    Args:
        product_name: Product name string
        ingredients: List of ingredient dictionaries

    Returns:
        str: 'facial oil' or 'hair oil'
    """
    ingredient_text = ' '.join([ing['name'].lower() for ing in ingredients])

    # Use partial matching: check if any part of the indicator is in the ingredient text
    hair_score = sum(1 for indicator in HAIR_OIL_INDICATORS
                     if any(part in ingredient_text for part in indicator.split()))
    facial_score = sum(1 for indicator in FACIAL_OIL_INDICATORS
                       if any(part in ingredient_text for part in indicator.split()))

    return 'hair oil' if hair_score > facial_score else 'facial oil'


# ============================================================================
# MAIN CATEGORIZATION FUNCTION
# ============================================================================

def detect_category(product_name, ingredients):
    """
    Automatically detect product category based on name and ingredients

    Args:
        product_name: Product name string
        ingredients: List of ingredient dictionaries

    Returns:
        dict: {'type': str, 'category': str, 'confidence': str}
    """
    product_name_lower = product_name.lower()

    for cat_key, cat_info in CATEGORY_KEYWORDS.items():
        for keyword in cat_info['keywords']:
            if keyword not in product_name_lower:
                continue

            # Special handling for oil products
            if 'oil' in keyword and 'oil' in product_name_lower:
                if 'facial' in keyword or 'face' in keyword:
                    return {'type': 'skincare', 'category': 'facial oil', 'confidence': 'high'}
                elif 'hair' in keyword:
                    return {'type': 'hair', 'category': 'hair oil', 'confidence': 'high'}
                else:
                    # Generic 'oil' - use ingredient detection
                    oil_type = detect_oil_type(product_name, ingredients)
                    return {
                        'type': 'hair' if oil_type == 'hair oil' else 'skincare',
                        'category': oil_type,
                        'confidence': 'medium'
                    }

            # Special handling for sunscreen vs primer
            if cat_info['category'] in ['sunscreen', 'primer']:
                spf = extract_spf_from_name(product_name)

                if spf is not None:
                    category = 'sunscreen' if spf >= 35 else 'primer'
                    return {'type': 'makeup', 'category': category, 'confidence': 'high'}
                elif has_uv_filters(ingredients):
                    return {'type': 'makeup', 'category': 'primer', 'confidence': 'medium'}

            # Return matched category
            return {
                'type': cat_info['type'],
                'category': cat_info['category'],
                'confidence': 'high'
            }

    # No match found
    return {'type': 'unknown', 'category': 'unknown', 'confidence': 'low'}


def get_user_category_confirmation(detected_category, detected_type):
    """
    Ask user to confirm or override detected category

    Args:
        detected_category: Auto-detected category
        detected_type: Auto-detected type (internal only)

    Returns:
        tuple: (final_category, final_type)
    """
    print(f"\n{'='*80}")
    print(f"🏷️  Detected Category: {detected_category}")
    print(f"{'='*80}")

    print("\nAvailable categories:")
    print("  Skincare: cream, facial oil, serum")
    print("  Cleanse: face wash, makeup removal")
    print("  Makeup: sunscreen, primer, foundation, concealer, contour, blush")
    print("  Hair: wash, leave-in, hair oil")

    user_input = input("\nPress Enter to accept, or type category name to override: ").strip().lower()

    if not user_input:
        return detected_category, detected_type

    # Find matching category
    for cat_key, cat_info in CATEGORY_KEYWORDS.items():
        if user_input == cat_info['category'].lower():
            return cat_info['category'], cat_info['type']

    # Invalid input - default to detected
    print(f"⚠️  Invalid category. Using detected category: {detected_category}")
    return detected_category, detected_type
