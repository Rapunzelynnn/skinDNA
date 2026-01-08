import json
import shutil
from pathlib import Path

data_dir = Path(__file__).parent / 'data'

# Valid types and categories from categorization.py
VALID_TYPES = {'skincare', 'cleanse', 'makeup', 'hair', 'unknown'}
VALID_CATEGORIES = {'cream', 'facial oil', 'serum', 'face wash', 'makeup removal',
                   'sunscreen', 'primer', 'foundation', 'concealer', 'contour',
                   'blush', 'wash', 'leave-in', 'hair oil', 'unknown'}

for json_file in data_dir.rglob('*.json'):
    with open(json_file) as f:
        product = json.load(f)

    prod_type = product.get('type', 'unknown')
    category = product.get('category', 'unknown')

    # Check if values are swapped (type contains a category name)
    if prod_type in VALID_CATEGORIES and category in VALID_TYPES:
        # Values are swapped, fix them
        prod_type, category = category, prod_type

    target_folder = data_dir / prod_type / category
    target_folder.mkdir(parents=True, exist_ok=True)

    shutil.move(str(json_file), str(target_folder / json_file.name))
    print(f"{json_file.name} → {prod_type}/{category}/")

print("Done!")
