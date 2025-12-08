import json
import shutil
from pathlib import Path

data_dir = Path(__file__).parent / 'data'

for json_file in data_dir.rglob('*.json'):
    with open(json_file) as f:
        product = json.load(f)

    prod_type = product.get('type', 'unknown')
    category = product.get('category', 'unknown')

    target_folder = data_dir / prod_type / category
    target_folder.mkdir(parents=True, exist_ok=True)

    shutil.move(str(json_file), str(target_folder / json_file.name))
    print(f"{json_file.name} → {prod_type}/{category}/")

print("Done!")
