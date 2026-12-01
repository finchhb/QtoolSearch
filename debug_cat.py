import importlib, sys
if 'src.classifier' in sys.modules:
    importlib.reload(sys.modules['src.classifier'])
from src.classifier.config import config

# Check all category nouns
for key, entry in config.category_nouns.items():
    print(f'key={key}, group={entry.group}, lemmas={entry.lemmas}')