"""
Head word selection module.
"""
from typing import List, Optional
from .models import Token, TokenRole, Segment, HeadResult, CategoryEntry


def select_head(segments: List[Segment]) -> HeadResult:
    """
    Select the head token from segments.
    """
    # Find MAIN segment
    main_seg = next((s for s in segments if s.role == TokenRole.MAIN), None)
    if not main_seg:
        return HeadResult(head_token=None, reason="no_main_segment")
    
    # Collect category noun candidates from MAIN segment
    candidates = [
        t for t in main_seg.tokens
        if t.is_category_noun and t.category_entry is not None and t.role != TokenRole.MODIFIER
    ]
    
    if not candidates:
        return HeadResult(head_token=None, reason="no_category_nouns_in_main")
    
    # Check for container delegation ("набор сверл", "комплект пластин")
    first = candidates[0]
    if first.is_container:
        dependent = next(
            (t for t in candidates[1:] if t.can_be_gent),
            None
        )
        if dependent:
            return HeadResult(
                head_token=dependent,
                reason="container_delegation",
            )
    
    # Check for part delegation ("корпус фрезы", "хвостовик фрезы")
    if first.is_part:
        dependent = next(
            (t for t in candidates[1:] 
             if t.can_be_gent and t.category_entry 
             and t.category_entry.group in first.part_allowed_targets),
            None
        )
        if dependent:
            return HeadResult(
                head_token=dependent,
                extra_attrs=first.part_attrs.copy(),
                reason="part_of_delegation",
            )
    
    # Filter out ambiguous lemmas if we have unambiguous alternatives
    non_ambiguous = [
        c for c in candidates 
        if not (c.category_entry.ambiguous_lemmas 
                and c.lemma in c.category_entry.ambiguous_lemmas)
    ]
    pool = non_ambiguous if non_ambiguous else candidates
    
    # Prefer tokens that can be nominative
    nomn_pool = [c for c in pool if c.can_be_nomn]
    final_pool = nomn_pool if nomn_pool else pool
    
    # Select first token in final pool
    winner = final_pool[0]
    is_ambiguous_multi = len(final_pool) > 1
    
    return HeadResult(
        head_token=winner,
        is_ambiguous_multi=is_ambiguous_multi,
        reason="head_noun_rule",
    )