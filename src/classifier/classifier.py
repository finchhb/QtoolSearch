"""
Main classifier module integrating all components (v3: hierarchical catalog tree).
"""
import re
from typing import Dict, Any, Optional, List
from .models import (
    ClassificationResult, ConfidenceLevel, ExtractedEntity, Token, HeadResult, CategoryTarget
)
from .normalize import normalize_query, tokenize
from .tokens import analyze_tokens
from .phrases import apply_modifier_phrases, apply_category_phrases
from .segments import segment_tokens
from .head import select_head
from .scoring import (
    calculate_scores, determine_confidence, apply_fallback
)
from .config import config


class CategoryClassifier:
    def __init__(self, debug: bool = False):
        self.debug = debug
    
    def classify(self, raw_query: str) -> ClassificationResult:
        """Main classification entry point (v3: 2-stage root_group + leaf)."""
        # Step 1: Normalize and extract entities
        normalized_query, entities = normalize_query(raw_query)
        
        # Step 2: Tokenize
        tokens = tokenize(normalized_query)
        
        # Step 3: Morphological analysis
        tokens = analyze_tokens(tokens)
        
        # Step 4: Apply phrase rules
        modifier_attrs = apply_modifier_phrases(tokens, normalized_query)
        category_phrases = apply_category_phrases(tokens, normalized_query)
        
        # Step 5: Segmentation
        segments = segment_tokens(tokens)
        
        # Step 6: Head selection (determines root_group)
        head_result = select_head(segments)
        
        # Step 7: Scoring and confidence for root_group
        if head_result.head_token:
            scores, candidate_details = calculate_scores(
                tokens, head_result, segments, entities
            )
            confidence, reason, alternatives = determine_confidence(
                scores, candidate_details, head_result
            )
            root_group = head_result.head_token.category_entry.group if head_result.head_token.category_entry else None
            
            # Merge extra attributes from head selection
            attrs_hint = {**modifier_attrs, **head_result.extra_attrs}
            
            # Add attributes from category phrase
            if head_result.head_token.matched_category_phrase:
                rule = head_result.head_token.matched_category_phrase
                if "attr" in rule:
                    attrs_hint.update(rule["attr"])
        else:
            # Fallback
            root_group, confidence, reason, alternatives = apply_fallback(entities, tokens)
            attrs_hint = modifier_attrs.copy()
        
        # Step 8: v3 - Find leaf category within root_group
        category_target = None
        inferred_attrs = {}
        if root_group:
            # Map internal group name to catalog_tree key
            root_group_key = self._map_group_to_tree_key(root_group)
            if root_group_key:
                root_group_data = config.get_root_group(root_group_key)
                leaf = config.find_leaf_by_triggers(root_group_key, raw_query)
                if leaf:
                    category_target = CategoryTarget(
                        root_group=leaf.get("name") or root_group,
                        root_group_key=root_group_key,
                        sub_category=leaf.get("name"),
                        leaf_key=leaf.get("key"),
                        url_prefixes=leaf.get("url_prefixes", []),
                        fallback_prefixes=leaf.get("fallback_prefixes", []),
                        exclude_prefixes=leaf.get("exclude_prefixes", []),
                        default_attrs=leaf.get("default_attrs", {}),
                        clarification_hints=leaf.get("clarification_hints", []),
                    )
                    # Merge default_attrs into attrs_hint
                    attrs_hint = {**leaf.get("default_attrs", {}), **attrs_hint}
                    
                    # v3: Extract diameter from bare number if not explicitly marked
                    # e.g., "трехсторонняя фреза 63м" -> diameter = 63
                    inferred_attrs = self._infer_attributes_from_bare_numbers(
                        raw_query, normalized_query, leaf, entities, attrs_hint
                    )
                elif root_group_data:
                    # No leaf trigger matched - create default category_target using root group fallback
                    # Use first leaf as default
                    leaves = root_group_data.get("leaves", {})
                    default_leaf_key = next(iter(leaves)) if leaves else None
                    default_leaf = leaves.get(default_leaf_key, {}) if default_leaf_key else {}
                    category_target = CategoryTarget(
                        root_group=root_group_data.get("root_group") or root_group,
                        root_group_key=root_group_key,
                        sub_category=default_leaf.get("name") or root_group,
                        leaf_key=default_leaf_key,
                        url_prefixes=default_leaf.get("url_prefixes", []),
                        fallback_prefixes=root_group_data.get("fallback_prefixes", []),
                        exclude_prefixes=default_leaf.get("exclude_prefixes", []),
                        default_attrs=default_leaf.get("default_attrs", {}),
                        clarification_hints=default_leaf.get("clarification_hints", []),
                    )
                    # Merge default_attrs into attrs_hint
                    if default_leaf:
                        attrs_hint = {**default_leaf.get("default_attrs", {}), **attrs_hint}
        
        # Build result
        result = ClassificationResult(
            group=root_group,
            confidence=confidence,
            reason=reason,
            attrs_hint=attrs_hint,
            alternatives=alternatives,
            normalized_query=normalized_query,
            extracted_entities=entities,
            category_target=category_target,
            inferred_attrs=inferred_attrs,
        )
        
        # Add debug info if requested
        if self.debug:
            result.debug_info = self._build_debug_info(
                tokens, segments, head_result, scores if 'scores' in locals() else {},
                candidate_details if 'candidate_details' in locals() else {}
            )
        
        return result
    
    def _map_group_to_tree_key(self, group: str) -> Optional[str]:
        """Map internal group name to catalog_tree key."""
        mapping = {
            "Фрезы": "frezy",
            "Пластины": "plastiny",
            "Запчасти для державок и фрез": "zapchasti",
            "Державки": "derzhavki",
            "Сверла": "sverla",
            "Метчики": "metchiki",
            "Оснастка/Цанги": "osnastka",
            "Оснастка/Патроны": "osnastka",
            "Оснастка/Держатели": "osnastka",
            "Оснастка/Комплектующие": "osnastka",
            "Измерительный инструмент": "izmeritelnye",
            "Разверты": "rezkovoe",
            "Зенковки": "rezkovoe",
            "Пилы": "pily",
        }
        return mapping.get(group)
    
    def _infer_attributes_from_bare_numbers(
        self,
        raw_query: str,
        normalized_query: str,
        leaf: Dict,
        entities: List[ExtractedEntity],
        attrs_hint: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        v3: Infer diameter/width from bare numbers in context of specific leaf categories.
        e.g., "трехсторонняя фреза 63м" -> diameter=63
        """
        inferred = {}
        low = raw_query.lower()
        
        # Check if diameter is already explicitly set
        has_explicit_diameter = any(
            e.entity_type == "NUM" and "диаметр" in normalized_query[:e.start_char].lower()
            for e in entities
        ) or "diameter_mm" in attrs_hint
        
        # Check for width/thickness already set
        has_explicit_width = "width_mm" in attrs_hint or "thickness_mm" in attrs_hint
        
        # Find bare numbers (numbers not already extracted as entities with context)
        # Look for patterns like "63м", "63 мм", or standalone numbers in MAIN/SIZE segments
        bare_number_patterns = [
            r'(\d+(?:[.,]\d+)?)\s*мм\b',  # 63 мм
            r'(\d+(?:[.,]\d+)?)\s*м\b',   # 63м (typo)
        ]
        
        # First check for explicit unit patterns
        for pattern in bare_number_patterns:
            match = re.search(pattern, low)
            if match:
                val = float(match.group(1).replace(',', '.'))
                if 0.5 <= val <= 500:
                    if not has_explicit_diameter and "diameter" not in inferred:
                        inferred["diameter_mm"] = val
                        inferred["diameter_inferred"] = True
                    elif not has_explicit_width and "width" not in inferred:
                        inferred["width_mm"] = val
                        inferred["width_inferred"] = True
                    break
        
        # If no unit pattern, look for standalone numbers that could be diameter
        if not inferred:
            # Check if the leaf category expects diameter as primary attribute
            expects_diameter = leaf.get("key") in [
                "trekhstoronnie_napaynye", "kontsevye_monolit", "kontsevye_smennye",
                "diskovye_smennye", "diskovye_otreznye", "tortsovye",
                "t_obraznye_napaynye", "rezbofrezy", "borfrezy",
                "tverdosplavnye", "hss", "smennye", "centrovye", "koronnate"
            ]
            
            if expects_diameter:
                # Find numbers in the query that are not part of codes/threads
                numbers = re.findall(r'(?<![A-Za-zА-Яа-я0-9.])(\d+(?:[.,]\d+)?)(?![A-Za-zА-Яа-я0-9.,])', low)
                for num_str in numbers:
                    val = float(num_str.replace(',', '.'))
                    # Skip if it looks like a thread (M8, M10), grade (K10, P30), etc.
                    if 0.5 <= val <= 500:
                        # Heuristic: if it's the only number or the largest reasonable number, treat as diameter
                        if not has_explicit_diameter:
                            inferred["diameter_mm"] = val
                            inferred["diameter_inferred"] = True
                            break
        
        return inferred
    
    def _build_debug_info(
        self,
        tokens: List[Token],
        segments: List,
        head_result: HeadResult,
        scores: Dict[str, int],
        candidate_details: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Build debug information."""
        return {
            "tokens": [
                {
                    "text": t.text,
                    "lemma": t.lemma,
                    "index": t.index,
                    "segment": t.segment_idx,
                    "role": t.role.value if t.role else None,
                    "is_category_noun": t.is_category_noun,
                    "category_group": t.category_entry.group if t.category_entry else None,
                    "can_be_nomn": t.can_be_nomn,
                    "can_be_gent": t.can_be_gent,
                    "only_oblique": t.only_oblique,
                    "is_prep": t.is_prep,
                    "is_size_marker": t.is_size_marker,
                    "is_container": t.is_container,
                    "is_part": t.is_part,
                    "adj_info": t.adj_info,
                    "matched_category_phrase": t.matched_category_phrase["id"] if t.matched_category_phrase else None,
                }
                for t in tokens
            ],
            "segments": [
                {
                    "idx": s.idx,
                    "role": s.role.value,
                    "tokens": [t.text for t in s.tokens],
                }
                for s in segments
            ],
            "head_result": {
                "head_token": head_result.head_token.text if head_result.head_token else None,
                "reason": head_result.reason,
                "is_ambiguous_multi": head_result.is_ambiguous_multi,
                "extra_attrs": head_result.extra_attrs,
            },
            "scores": scores,
            "candidate_details": candidate_details,
        }


# Convenience function
def classify(query: str, debug: bool = False) -> ClassificationResult:
    """Classify a query string."""
    classifier = CategoryClassifier(debug=debug)
    return classifier.classify(query)