"""
Morphological analysis module using pymorphy3.
"""
from typing import List, Dict, Any, Optional, Set
from .models import Token, CategoryEntry
from .config import config


# Size markers that indicate attribute specifications
SIZE_MARKERS = {
    "d", "диаметр", "диаметром", "диаметре",
    "ширина", "шириной", "ширине",
    "длина", "длиной", "длине",
    "высота", "высотой", "высоте",
    "размер", "размером", "размере",
    "шаг", "шагом", "шаге",
    "радиус", "радиусом", "радиусе",
    "ø", "ф", "diam",
}

# Prepositions that start modifier segments
MODIFIER_PREPS = {
    "с", "со", "под", "для", "на", "по", "из", "от", "к", "в", "о", "об", "обо",
    "без", "через", "над", "перед", "за", "у", "уже", "уж", "про", "меж", "среди",
}


class MorphAnalyzer:
    def __init__(self):
        self._morph = None
        self._category_nouns_index: Dict[str, CategoryEntry] = {}
        self._container_lemmas: Set[str] = set()
        self._part_lemmas: Set[str] = set()
        self._build_indexes()
    
    def _build_indexes(self):
        """Build lookup indexes from config."""
        # Category nouns index (by form)
        for entry in config.category_nouns.values():
            for form_list in entry.forms.values():
                for form in form_list:
                    self._category_nouns_index[form.lower()] = entry
            for alias in entry.aliases:
                self._category_nouns_index[alias.lower()] = entry
            for lemma in entry.lemmas:
                self._category_nouns_index[lemma.lower()] = entry
        
        # Container lemmas
        for container in config.containers:
            for lemma in container["lemmas"]:
                self._container_lemmas.add(lemma.lower())
        
        # Part lemmas
        for part in config.parts:
            for lemma in part["lemmas"]:
                self._part_lemmas.add(lemma.lower())
    
    @property
    def morph(self):
        if self._morph is None:
            import pymorphy3
            self._morph = pymorphy3.MorphAnalyzer()
        return self._morph
    
    def analyze_token(self, token: Token) -> Token:
        """Analyze a single token and populate morphological flags."""
        text_lower = token.text.lower()
        
        # Check explicit forms from config first
        category_entry = self._category_nouns_index.get(text_lower)
        
        if category_entry:
            token.is_category_noun = True
            token.category_entry = category_entry
            token.lemma = category_entry.lemmas[0]
            
            # Check if form is in nomn or oblique
            nomn_forms = set(f.lower() for f in category_entry.forms.get("nomn", []))
            oblique_forms = set(f.lower() for f in category_entry.forms.get("oblique", []))
            
            token.can_be_nomn = text_lower in nomn_forms
            token.can_be_gent = text_lower in oblique_forms
            token.only_oblique = token.can_be_gent and not token.can_be_nomn
        else:
            # Fall back to pymorphy3
            self._analyze_with_pymorphy(token)
        
        # Dictionary flags
        token.is_prep = text_lower in MODIFIER_PREPS
        token.is_size_marker = text_lower in SIZE_MARKERS
        
        # Container/part flags
        token.is_container = text_lower in self._container_lemmas
        token.is_part = text_lower in self._part_lemmas
        
        if token.is_container:
            for container in config.containers:
                if text_lower in [l.lower() for l in container["lemmas"]]:
                    token.container_action = container["action"]
                    break
        
        if token.is_part:
            for part in config.parts:
                if text_lower in [l.lower() for l in part["lemmas"]]:
                    token.part_allowed_targets = part.get("allowed_targets", [])
                    token.part_attrs = part.get("set_attr", {})
                    if "override_group" in part:
                        token.part_attrs["override_group"] = part["override_group"]
                    break
        
        # Application adjective info
        if not token.is_category_noun and not token.is_prep and not token.is_size_marker:
            adj_info = config.application_adjectives.get(text_lower)
            if adj_info:
                token.adj_info = adj_info
        
        return token
    
    def _analyze_with_pymorphy(self, token: Token):
        """Analyze token using pymorphy3."""
        parsed = self.morph.parse(token.text)
        if not parsed:
            return
        
        # Filter parses with score >= 0.05
        valid_parses = [p for p in parsed if p.score >= 0.05]
        if not valid_parses:
            valid_parses = parsed[:3]  # Take top 3 if none meet threshold
        
        # Check cases
        cases = {p.tag.case for p in valid_parses if p.tag.case}
        
        token.can_be_nomn = 'nomn' in cases
        token.can_be_gent = 'gent' in cases
        token.only_oblique = (not token.can_be_nomn) and bool(cases - {'nomn'})
        
        # Use the highest scoring parse for lemma
        best = max(valid_parses, key=lambda p: p.score)
        token.lemma = best.normal_form


# Global instance
morph_analyzer = MorphAnalyzer()


def analyze_tokens(tokens: List[Token]) -> List[Token]:
    """Analyze all tokens."""
    for token in tokens:
        morph_analyzer.analyze_token(token)
    return tokens