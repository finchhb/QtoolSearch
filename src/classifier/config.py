"""
Configuration loader for classifier YAML files.
"""
import os
import yaml
from typing import Dict, List, Any, Optional
from .models import CategoryEntry


class ConfigLoader:
    _instance = None
    _data: Dict[str, Any] = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not self._data:
            self._load_all()

    def _load_all(self):
        base_path = os.path.join(os.path.dirname(__file__), "..", "..", "data", "classifier")
        
        # Load category nouns
        with open(os.path.join(base_path, "category_nouns.yaml"), "r", encoding="utf-8") as f:
            raw = yaml.safe_load(f)
            self._data["category_nouns"] = {}
            for key, val in raw.items():
                self._data["category_nouns"][key] = CategoryEntry(key=key, **val)

        # Load containers and parts
        with open(os.path.join(base_path, "containers_and_parts.yaml"), "r", encoding="utf-8") as f:
            self._data["containers_and_parts"] = yaml.safe_load(f)

        # Load phrase rules
        with open(os.path.join(base_path, "phrase_rules.yaml"), "r", encoding="utf-8") as f:
            self._data["phrase_rules"] = yaml.safe_load(f)

        # Load abbreviations
        with open(os.path.join(base_path, "abbreviations.yaml"), "r", encoding="utf-8") as f:
            self._data["abbreviations"] = yaml.safe_load(f)

        # Load application adjectives
        with open(os.path.join(base_path, "application_adjectives.yaml"), "r", encoding="utf-8") as f:
            self._data["application_adjectives"] = yaml.safe_load(f)

        # Load display names
        with open(os.path.join(base_path, "display_names.yaml"), "r", encoding="utf-8") as f:
            self._data["display_names"] = yaml.safe_load(f)

        # Load catalog tree
        with open(os.path.join(base_path, "catalog_tree.yaml"), "r", encoding="utf-8") as f:
            self._data["catalog_tree"] = yaml.safe_load(f)

    @property
    def category_nouns(self) -> Dict[str, CategoryEntry]:
        return self._data.get("category_nouns", {})

    @property
    def containers(self) -> List[Dict]:
        return self._data.get("containers_and_parts", {}).get("containers", [])

    @property
    def parts(self) -> List[Dict]:
        return self._data.get("containers_and_parts", {}).get("parts", [])

    @property
    def modifier_phrases(self) -> List[Dict]:
        return self._data.get("phrase_rules", {}).get("modifier_phrases", [])

    @property
    def category_phrases(self) -> List[Dict]:
        return self._data.get("phrase_rules", {}).get("category_phrases", [])

    @property
    def abbreviations(self) -> Dict[str, str]:
        return self._data.get("abbreviations", {})

    @property
    def application_adjectives(self) -> Dict[str, Dict]:
        return self._data.get("application_adjectives", {})

    @property
    def display_names(self) -> Dict[str, Dict]:
        return self._data.get("display_names", {})

    @property
    def catalog_tree(self) -> Dict[str, Any]:
        # YAML has top-level 'catalog_tree' key
        return self._data.get("catalog_tree", {}).get("catalog_tree", {})

    def get_root_group(self, name: str) -> Optional[Dict]:
        """Get root group by name (e.g., 'frezy', 'plastiny')."""
        return self.catalog_tree.get(name)

    def get_all_root_groups(self) -> Dict[str, Dict]:
        """Get all root groups."""
        return self.catalog_tree

    def find_leaf_by_triggers(self, root_group: str, text: str) -> Optional[Dict]:
        """Find leaf category within a root_group by matching triggers in text."""
        group = self.get_root_group(root_group)
        if not group:
            return None
        low = text.lower()
        for leaf_key, leaf in group.get("leaves", {}).items():
            for trigger in leaf.get("triggers", []):
                if trigger in low:
                    return {"key": leaf_key, **leaf}
        return None

    def get_leaf_clarification_hints(self, root_group: str, leaf_key: str) -> List[str]:
        """Get clarification hints for a specific leaf."""
        group = self.get_root_group(root_group)
        if not group:
            return []
        leaf = group.get("leaves", {}).get(leaf_key)
        if not leaf:
            return []
        return leaf.get("clarification_hints", [])

    def get_leaf_info(self, root_group: str, leaf_key: str) -> Optional[Dict]:
        """Get full leaf info including category_names for URL matching."""
        group = self.get_root_group(root_group)
        if not group:
            return None
        leaf = group.get("leaves", {}).get(leaf_key)
        if not leaf:
            return None
        return {"key": leaf_key, **leaf}


# Global instance
config = ConfigLoader()