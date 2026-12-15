"""
Scoring and confidence calculation module.
"""
from typing import List, Dict, Any, Optional, Tuple
from .models import Token, TokenRole, HeadResult, ConfidenceLevel, ExtractedEntity, CategoryEntry, Segment
from .config import config


def calculate_scores(
    tokens: List[Token],
    head_result: HeadResult,
    segments: List[Segment],
    entities: List[ExtractedEntity],
) -> Tuple[Dict[str, int], Dict[str, Any]]:
    """
    Calculate scores for all candidate groups.
    Returns (scores_dict, debug_info)
    """
    scores = {}
    candidate_details = {}
    
    # Build entity type set for quick lookup
    entity_types = {e.entity_type for e in entities}
    
    # For each token that is a category noun, calculate score
    for token in tokens:
        if not token.is_category_noun or not token.category_entry:
            continue
        
        group = token.category_entry.group
        if group not in scores:
            scores[group] = 0
            candidate_details[group] = {
                "tokens": [],
                "base_score": 0,
                "bonuses": [],
            }
        
        detail = candidate_details[group]
        token_score = 100  # Base weight
        
        # Bonus for being selected as head
        if head_result.head_token and token == head_result.head_token:
            token_score += 150
            detail["bonuses"].append("head_token: +150")
        
        # Bonus for category phrase match
        if token.matched_category_phrase:
            token_score += 300
            detail["bonuses"].append("category_phrase: +300")
        
        # Bonus for MAIN segment
        if token.segment_idx >= 0:
            seg = next((s for s in segments if s.idx == token.segment_idx), None)
            if seg and seg.role == TokenRole.MAIN:
                token_score += 50
                detail["bonuses"].append("main_segment: +50")
        
        # Nominative case bonus/penalty
        if token.can_be_nomn:
            token_score += 40
            detail["bonuses"].append("can_be_nomn: +40")
        if token.only_oblique:
            token_score -= 40
            detail["bonuses"].append("only_oblique: -40")
        
        # MOD segment penalty
        if token.segment_idx >= 0:
            seg = next((s for s in segments if s.idx == token.segment_idx), None)
            if seg and seg.role == TokenRole.MOD:
                token_score -= 150
                detail["bonuses"].append("mod_segment: -150")
        
        # Bonus for nearby code
        if _has_nearby_code(token, tokens, entity_types):
            token_score += 60
            detail["bonuses"].append("nearby_code: +60")
        
        detail["tokens"].append({
            "text": token.text,
            "group": group,
            "score": token_score,
            "segment": token.segment_idx,
            "can_be_nomn": token.can_be_nomn,
            "only_oblique": token.only_oblique,
        })
        
        scores[group] = max(scores[group], token_score)
    
    return scores, candidate_details


def _has_nearby_code(token: Token, tokens: List[Token], entity_types: set) -> bool:
    """Check if there's a relevant code within 3 tokens."""
    idx = token.index
    start = max(0, idx - 3)
    end = min(len(tokens), idx + 4)
    
    for i in range(start, end):
        t = tokens[i]
        if t.text.startswith("<") and t.text.endswith(">"):
            entity_type = t.text[1:-1].split("_")[0]
            # Check if code type matches group
            if token.category_entry:
                group = token.category_entry.group
                if group == "Пластины" and entity_type == "INSERT_CODE":
                    return True
                if group == "Державки" and entity_type == "HOLDER_CODE":
                    return True
                if group == "Метчики" and entity_type == "THREAD_CODE":
                    return True
                if group == "Оснастка/Цанги" and entity_type == "ER_CODE":
                    return True
    return False


def determine_confidence(
    scores: Dict[str, int],
    candidate_details: Dict[str, Any],
    head_result: HeadResult,
) -> Tuple[ConfidenceLevel, str, List[Dict[str, Any]]]:
    """
    Determine confidence level and alternatives.
    Returns (confidence, reason, alternatives)
    """
    if not scores:
        return ConfidenceLevel.NONE, "no_candidates", []
    
    # Sort groups by score
    sorted_groups = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    winner_group, winner_score = sorted_groups[0]
    
    # Check for ambiguous multi-head
    if head_result.is_ambiguous_multi:
        return ConfidenceLevel.LOW, "ambiguous_multi_head", _build_alternatives(sorted_groups[1:])
    
    # Calculate margin
    runner_up_score = sorted_groups[1][1] if len(sorted_groups) > 1 else 0
    margin = winner_score - runner_up_score
    
    if margin >= 150:
        confidence = ConfidenceLevel.HIGH
    elif margin >= 50:
        confidence = ConfidenceLevel.MEDIUM
    else:
        confidence = ConfidenceLevel.LOW
    
    reason = f"winner={winner_group}({winner_score}), margin={margin}"
    alternatives = _build_alternatives(sorted_groups[1:])
    
    return confidence, reason, alternatives


def _build_alternatives(sorted_groups: List[Tuple[str, int]]) -> List[Dict[str, Any]]:
    """Build alternatives list."""
    return [
        {"group": group, "score": score}
        for group, score in sorted_groups[:3]
    ]


def apply_fallback(
    entities: List[ExtractedEntity],
    tokens: List[Token],
) -> Tuple[Optional[str], ConfidenceLevel, str, List[Dict[str, Any]]]:
    """
    Apply fallback rules when no head token found.
    Returns (group, confidence, reason, alternatives)
    """
    entity_types = {e.entity_type for e in entities}
    
    # Priority order for fallback
    if "INSERT_CODE" in entity_types:
        return "Пластины", ConfidenceLevel.MEDIUM, "fallback_insert_code", []
    
    if "HOLDER_CODE" in entity_types:
        return "Державки", ConfidenceLevel.MEDIUM, "fallback_holder_code", []
    
    if "THREAD_CODE" in entity_types:
        return "Метчики", ConfidenceLevel.MEDIUM, "fallback_thread_code", []
    
    if "ER_CODE" in entity_types:
        return "Оснастка/Цанги", ConfidenceLevel.LOW, "fallback_er_code", []
    
    # Check application adjectives
    for token in tokens:
        if token.adj_info:
            hints = token.adj_info.get("hints_group")
            if hints:
                return hints, ConfidenceLevel.LOW, "fallback_adjective", [
                    {"group": g, "score": 10} for g in (hints if isinstance(hints, list) else [hints])
                ]
    
    return None, ConfidenceLevel.NONE, "no_match", []