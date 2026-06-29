import sys
from pathlib import Path
from importlib import import_module

# Ensure the app package directory is on sys.path
app_dir = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(app_dir))

from app import app

for rule in sorted(app.url_map.iter_rules(), key=lambda r: r.rule):
    print(rule)
