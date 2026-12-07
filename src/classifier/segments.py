"""
Segmentation module - splits tokens into noun groups.
"""
from typing import List
from .models import Token, TokenRole, Segment


def segment_tokens(tokens: List[Token]) -> List[Segment]:
    """
    Segment tokens into noun groups.
    Returns list of segments with assigned roles.
    """
    if not tokens:
        return []
    
    segments = []
    current_segment_tokens = []
    segment_idx = 0
    
    for token in tokens:
        # Check for segment boundaries
        is_boundary = False
        new_role = TokenRole.UNKNOWN
        
        # Punctuation boundary
        if token.text in {'.', ',', ';', ':', '(', ')', '...'}:
            is_boundary = True
        # Preposition starts new MOD segment
        elif token.is_prep:
            is_boundary = True
            new_role = TokenRole.MOD
        # Size marker starts new SIZE segment
        elif token.is_size_marker:
            is_boundary = True
            new_role = TokenRole.SIZE
        
        if is_boundary and current_segment_tokens:
            # Finalize current segment
            segment = Segment(
                idx=segment_idx,
                role=TokenRole.MAIN if not segments else TokenRole.MOD,
                tokens=current_segment_tokens,
            )
            for t in current_segment_tokens:
                t.segment_idx = segment_idx
            segments.append(segment)
            segment_idx += 1
            current_segment_tokens = []
        
        if is_boundary and new_role in (TokenRole.MOD, TokenRole.SIZE):
            # Start new segment with specific role
            current_segment_tokens = [token]
            segment = Segment(
                idx=segment_idx,
                role=new_role,
                tokens=[token],
            )
            token.segment_idx = segment_idx
            segments.append(segment)
            segment_idx += 1
            current_segment_tokens = []
        else:
            current_segment_tokens.append(token)
    
    # Don't forget the last segment
    if current_segment_tokens:
        # Determine role for last segment
        if not segments:
            role = TokenRole.MAIN
        else:
            # Check if it should be MAIN
            has_category_noun = any(t.is_category_noun for t in current_segment_tokens)
            role = TokenRole.MAIN if has_category_noun else TokenRole.MOD
        
        segment = Segment(idx=segment_idx, role=role, tokens=current_segment_tokens)
        for t in current_segment_tokens:
            t.segment_idx = segment_idx
        segments.append(segment)
    
    # Post-process: ensure exactly one MAIN segment (first non-MOD/SIZE with category noun)
    main_found = False
    for segment in segments:
        if segment.role == TokenRole.MAIN and not main_found:
            has_category_noun = any(t.is_category_noun for t in segment.tokens)
            if has_category_noun:
                main_found = True
            else:
                segment.role = TokenRole.MOD
        elif segment.role == TokenRole.MAIN and main_found:
            segment.role = TokenRole.MOD
    
    # If no MAIN found, promote first segment with category noun
    if not main_found:
        for segment in segments:
            if any(t.is_category_noun for t in segment.tokens):
                segment.role = TokenRole.MAIN
                main_found = True
                break
    
    return segments