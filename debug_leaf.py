from src.classifier import config as classifier_config

leaf_info = classifier_config.config.get_leaf_info("derzhavki", "vnutrennie")
print(f"Leaf info: {leaf_info}")
if leaf_info:
    print(f"category_names: {leaf_info.get('category_names', [])}")