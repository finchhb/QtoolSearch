"""
Normalization and entity extraction module (v3: catalog abbreviations + unit fixes).
"""
import re
from typing import List, Tuple
from .models import ExtractedEntity, Token
from .config import config


# Entity extraction patterns
INSERT_CODE_RE = re.compile(r'\b[A-Z]{4}\s?\d{4,6}[A-Z0-9-]*\b')
HOLDER_CODE_RE = re.compile(r'\b[A-Z]{3,5}[RLN]\s?\d{4}[A-Z]\d{2}\b')
ER_CODE_RE = re.compile(r'\b(?:ER\d{2}|B\d{2}|MT\d|BT\d{2}|HSK-?[AEF]?\d{2,3}|SK\d{2})\b', re.IGNORECASE)
THREAD_CODE_RE = re.compile(r'\b[МM]\d+(?:[хx*]\d+(?:[.,]\d+)?)?\b')
NUM_RE = re.compile(r'\b\d+(?:\.\d+)?(?:\s*мм)?\b')

# Cyrillic to Latin mapping for ISO codes
CYRILLIC_TO_LATIN = {
    'А': 'A', 'В': 'B', 'Е': 'E', 'К': 'K', 'М': 'M',
    'Н': 'H', 'О': 'O', 'Р': 'P', 'С': 'C', 'Т': 'T',
    'Х': 'X', 'У': 'Y', 'а': 'a', 'в': 'b', 'е': 'e',
    'к': 'k', 'м': 'm', 'н': 'h', 'о': 'o', 'р': 'p',
    'с': 'c', 'т': 't', 'х': 'x', 'у': 'y',
}


def normalize_query(raw_query: str) -> Tuple[str, List[ExtractedEntity]]:
    """
    Normalize query and extract entities.
    Returns normalized query string and list of extracted entities.
    """
    query = raw_query.strip().lower().replace('ё', 'е')
    original_query = query
    
    entities = []
    entity_id = 0
    
    # First pass: extract entities and build placeholder map
    placeholder_map = {}  # placeholder -> (entity, original_text)
    
    def replace_entity(match: re.Match, entity_type: str, normalize_fn=None) -> str:
        nonlocal entity_id
        original = match.group(0)
        start, end = match.span()
        normalized = normalize_fn(original) if normalize_fn else original.upper()
        placeholder = f"<{entity_type}_{entity_id}>"
        entity_id += 1
        
        entities.append(ExtractedEntity(
            entity_type=entity_type,
            value=original,
            normalized_value=normalized,
            start_char=start,
            end_char=end,
        ))
        placeholder_map[placeholder] = (entities[-1], original)
        return placeholder
    
    # Extract INSERT_CODE
    query = INSERT_CODE_RE.sub(lambda m: replace_entity(m, "INSERT_CODE"), query)
    
    # Extract HOLDER_CODE
    query = HOLDER_CODE_RE.sub(lambda m: replace_entity(m, "HOLDER_CODE"), query)
    
    # Extract ER_CODE
    query = ER_CODE_RE.sub(lambda m: replace_entity(m, "ER_CODE", lambda x: x.upper()), query)
    
    # Extract THREAD_CODE
    query = THREAD_CODE_RE.sub(lambda m: replace_entity(m, "THREAD_CODE", normalize_thread), query)
    
    # Extract NUM (numbers with optional мм)
    query = NUM_RE.sub(lambda m: replace_entity(m, "NUM", normalize_num), query)
    
    # v3: Fix unit typo: "63м" -> "63 мм" (but NOT metric thread like M8, M10 where M is BEFORE number)
    # Pattern: number followed by 'м' as word boundary (not preceded by M/m/М/м)
    query = re.sub(r'(?<![МMмм])\b(\d+(?:[.,]\d+)?)\s*м\b', r'\1 мм', query)
    
    # v3: Replace catalog abbreviations BEFORE general abbreviation replacement
    # These are specific to qtool.ru catalog
    catalog_abbreviations = {
        r'\bц/х\b': 'цилиндрический хвостовик',
        r'\bк/х\b': 'конический хвостовик',
        r'\bт/с\b': 'твердосплавный',
        r'\bтв\.спл\.\b': 'твердосплавный',
        r'\bн/п\b': 'напайные пластины',
        r'\bс/п\b': 'со сменными пластинами',
        r'\bпод\s+пластину\b': 'под пластину',
        r'\bпод\s+пл\.\b': 'под пластину',
    }
    for pattern, replacement in catalog_abbreviations.items():
        query = re.sub(pattern, replacement, query)
    
    # v3: Parse dimension chains like "4х4х16х75" or "63x5x22" -> keep as structured token
    # We'll replace x/х/× with a special marker to preserve structure
    dim_chain_pattern = re.compile(r'\b(\d+(?:[.,]\d+)?)\s*[xх×]\s*(\d+(?:[.,]\d+)?)(?:\s*[xх×]\s*(\d+(?:[.,]\d+)?))?(?:\s*[xх×]\s*(\d+(?:[.,]\d+)?))?\b')
    def replace_dim_chain(m):
        parts = [p for p in m.groups() if p]
        if len(parts) >= 2:
            return f"<DIM_CHAIN:{'x'.join(parts)}>"
        return m.group(0)
    query = dim_chain_pattern.sub(replace_dim_chain, query)
    
    # Replace abbreviations from config
    for abbr, full in config.abbreviations.items():
        # Use word boundaries for abbreviation replacement
        pattern = re.escape(abbr) + r'(?=\s|$|[.,;])'
        query = re.sub(pattern, full, query)
    
    # Fix diameter symbol variations
    query = re.sub(r'[фф]\s*(\d)', r'диаметр \1', query)  # ф63 -> диаметр 63
    query = re.sub(r'[øø]\s*(\d)', r'диаметр \1', query)
    query = re.sub(r'диам\.?\s*(\d)', r'диаметр \1', query)
    
    # Normalize units: separate numbers from units
    query = re.sub(r'(\d+(?:[.,]\d+)?)\s*(мм|mm)', r'\1 мм', query)
    query = query.replace(',', '.')
    
    # Collapse multiple spaces
    query = re.sub(r'\s+', ' ', query).strip()
    
    return query, entities


def normalize_thread(text: str) -> str:
    """Normalize thread code to standard format."""
    text = text.upper()
    text = text.replace('Х', 'x').replace('х', 'x').replace('*', 'x')
    # Ensure M is Latin
    text = re.sub(r'^[ММ]', 'M', text)
    return text


def normalize_num(text: str) -> str:
    """Normalize number with optional unit."""
    text = text.replace(',', '.')
    if 'мм' in text.lower():
        return text
    return text + ' мм'


def tokenize(normalized_query: str) -> List[Token]:
    """Tokenize normalized query into Token objects."""
    tokens = []
    token_idx = 0
    char_idx = 0
    
    # Split by whitespace, keeping track of positions
    for match in re.finditer(r'\S+', normalized_query):
        text = match.group(0)
        start = match.start()
        end = match.end()
        
        token = Token(
            text=text,
            lemma=text,  # Will be updated by morphological analyzer
            index=token_idx,
            start_char=start,
            end_char=end,
        )
        tokens.append(token)
        token_idx += 1
    
    return tokens