"""
Phrase rules application module.
"""
import re
from typing import List, Dict, Any
from .models import Token, TokenRole
from .config import config


def apply_modifier_phrases(tokens: List[Token], normalized_query: str) -> Dict[str, Any]:
    """Apply modifier phrases and extract attributes."""
    extracted_attrs = {}
    
    for rule in config.modifier_phrases:
        pattern = rule["pattern"]
        matches = list(re.finditer(pattern, normalized_query))
        
        for match in matches:
            # Mark tokens in match span as MODIFIER
            start_char, end_char = match.span()
            for token in tokens:
                if token.start_char >= start_char and token.end_char <= end_char:
                    token.role = TokenRole.MODIFIER
            
            # Extract attributes
            if "attr" in rule:
                for key, value in rule["attr"].items():
                    extracted_attrs[key] = value
            elif "attr_from_group1" in rule and match.lastindex and match.lastindex >= 1:
                extracted_attrs[rule["attr_from_group1"]] = match.group(1)
            elif "attr_from_group2" in rule and match.lastindex and match.lastindex >= 2:
                extracted_attrs[rule["attr_from_group2"]] = match.group(2)
    
    return extracted_attrs


def apply_category_phrases(tokens: List[Token], normalized_query: str) -> List[Dict]:
    """Apply category phrases and return matched rules."""
    matched_rules = []
    
    # Only check tokens that are not MODIFIER
    for rule in config.category_phrases:
        pattern = rule["pattern"]
        matches = list(re.finditer(pattern, normalized_query))
        
        for match in matches:
            start_char, end_char = match.span()
            # Find main token in this span
            for token in tokens:
                if (token.start_char >= start_char and token.end_char <= end_char 
                    and token.role != TokenRole.MODIFIER
                    and token.is_category_noun):
                    token.matched_category_phrase = rule
                    matched_rules.append({
                        "rule": rule,
                        "match_span": (start_char, end_char),
                        "token": token,
                    })
                    break
    
    return matched_rules