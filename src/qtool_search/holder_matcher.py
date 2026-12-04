"""src/qtool_search/holder_matcher.py - v5: Cross-clamp holder matching per ISO 1832/5608.

Implements v5 ТЗ: Державки с прижимами D, T, P, M взаимозаменяемы для негативных пластин
(CNMG, WNMG, DNMG, TNMG, SNMG, VNMG). Если точного кода нет — ищем по эквивалентному прижиму.

Также: поиск аналогов по сечению хвостовика (shank) для расточных и наружных державок.
"""

import re
from typing import Any, Dict, List, Optional, TYPE_CHECKING

from src.iso5608 import parse_holder_code

if TYPE_CHECKING:
    from src.catalog_search import CatalogSearchEngine


# Регулярка для разбора ISO-кода наружной токарной державки
# Формат: Clamp + Shape + Style + Clearance + Hand + Shank(4 digits) + LengthLetter + Size(2 digits)
HOLDER_ISO_RE = re.compile(
    r"^(?P<clamp>[CDMPSTW])(?P<shape>[CDRSTVW])(?P<style>[ABDEFGJKLMNQRSTUVWY])"
    r"(?P<clearance>[A-Z])(?P<hand>[RLN])[\s\-]?(?P<shank>\d{4})(?P<length>[A-Z])(?P<size>\d{2})$"
)

# v5: Таблица эквивалентности прижимов (clamp) для негативных пластин
# D (жесткий клипса) <-> M (комбинированный) <-> P (рычаг) <-> T (прихват)
# Порядок важен: для D сначала M, потом P, T
CLAMP_EQUIVALENTS = {
    "D": ["M", "P", "T"],
    "T": ["M", "P", "D"],
    "P": ["M", "D", "T"],
    "M": ["D", "P", "T"],
    # Для остальных прижимов (C, S, W) оставляем как есть — они не взаимозаменяемы с D/T/P/M
}


def normalize_holder_code(text: str) -> str:
    """Normalize holder code: Cyrillic -> Latin, fix separators."""
    # Кириллица -> латиница для кодовых букв
    CYR_TO_LAT = str.maketrans(
        "АВЕКМНОРСТХУавекмнорстху",
        "ABEKMHOPCTXYabekmhopctxy"
    )
    # Сначала переводим кириллицу
    text = text.translate(CYR_TO_LAT)
    # Заменяем разделители на стандартные
    text = text.replace(" ", "").replace("–", "-").replace("—", "-")
    return text.upper()


def parse_external_holder(code: str) -> Optional[Dict[str, Any]]:
    """Parse external turning holder code (ISO 5608) into components.
    
    Returns dict with: clamp, shape, style, clearance, hand, shank, length, size, series_key
    """
    # Use existing iso5608 parser
    return parse_holder_code(code)


def generate_clamp_variants(code: str) -> List[str]:
    """Generate holder code variants by replacing clamp letter with equivalents.
    
    Example: "DCLNR2525M12" -> ["MCLNR2525M12", "PCLNR2525M12", "TCLNR2525M12"]
    """
    parsed = parse_external_holder(code)
    if not parsed or not parsed.get("clamp"):
        return []
    
    clamp = parsed["clamp"]
    equivalents = CLAMP_EQUIVALENTS.get(clamp, [])
    if not equivalents:
        return []
    
    variants = []
    for eq_clamp in equivalents:
        # Replace first letter (clamp) with equivalent
        variant = eq_clamp + code[1:]
        variants.append(variant)
    
    return variants


def generate_shank_variants(code: str, tolerance_mm: int = 2) -> List[str]:
    """Generate holder code variants with nearby shank dimensions.
    
    For external holders: shank is 4 digits (e.g., 2525 -> 2020, 3225)
    For boring bars: shank is diameter (e.g., S20 -> S16, S25)
    
    Only generates if the code parses successfully.
    """
    parsed = parse_external_holder(code)
    if not parsed:
        return []
    
    variants = []
    kind = parsed.get("kind")
    
    if kind == "external":
        shank = parsed.get("shank_mm")
        if shank:
            # Common shank sizes: 1616, 2020, 2525, 3225, 3232
            common_shanks = [1616, 2020, 2525, 3225, 3232]
            # Find closest within tolerance
            for cs in common_shanks:
                if abs(cs - shank) <= tolerance_mm * 10:  # 2525 vs 2020 = 505, too big
                    # Better: check if it's the same "family" (first two digits)
                    if str(cs)[:2] == str(int(shank))[:2] or abs(cs - shank) <= 500:
                        # Replace shank in code
                        variant = code.replace(f"{int(shank):04d}", f"{cs:04d}")
                        variants.append(variant)
    
    elif kind == "boring":
        dia = parsed.get("shank_diameter_mm")
        if dia:
            common_dias = [8, 10, 12, 16, 20, 25, 32, 40, 50]
            for cd in common_dias:
                if abs(cd - dia) <= tolerance_mm:
                    # Replace diameter in code (S20 -> S16, A25 -> A20, etc.)
                    variant = re.sub(
                        rf"(?<![A-Z0-9])[SCEH]?{int(dia):02d}(?![A-Z0-9])",
                        lambda m: m.group(0).replace(str(int(dia)), f"{cd:02d}"),
                        code
                    )
                    if variant != code:
                        variants.append(variant)
    
    return variants


def find_holder_matches(
    engine: "CatalogSearchEngine",
    query_code: str,
    limit: int = 5
) -> List[Dict[str, Any]]:
    """Find holder matches with v5 cross-clamp and cross-shank fallback.
    
    Search order:
    1. Exact code match (Step 1)
    2. Cross-clamp equivalents D/T/P <-> M (Step 2)
    3. Cross-shank variants (Step 3)
    
    Each match includes match_type: "exact", "clamp_equivalent", "shank_equivalent"
    """
    normalized = normalize_holder_code(query_code)
    all_matches = []
    
    # Step 1: Exact match
    exact_results = engine._search_by_holder_code(normalized, limit)
    for r in exact_results:
        r["match_type"] = "exact"
        r["match_note"] = "Точное совпадение кода"
        all_matches.append(r)
    
    if len(all_matches) >= limit:
        return all_matches[:limit]
    
    # Step 2: Cross-clamp equivalents
    clamp_variants = generate_clamp_variants(normalized)
    for variant in clamp_variants:
        results = engine._search_by_holder_code(variant, limit - len(all_matches))
        for r in results:
            # Determine which clamp was used
            orig_clamp = normalized[0]
            new_clamp = variant[0]
            r["match_type"] = "clamp_equivalent"
            r["match_note"] = f"Аналог по прижиму (тип {new_clamp} вместо {orig_clamp})"
            all_matches.append(r)
        if len(all_matches) >= limit:
            break
    
    if len(all_matches) >= limit:
        return all_matches[:limit]
    
    # Step 3: Cross-shank variants (for external and boring holders)
    shank_variants = generate_shank_variants(normalized)
    for variant in shank_variants:
        results = engine._search_by_holder_code(variant, limit - len(all_matches))
        for r in results:
            r["match_type"] = "shank_equivalent"
            # Extract shank info for note
            orig_parsed = parse_external_holder(normalized)
            new_parsed = parse_external_holder(variant)
            if orig_parsed and new_parsed:
                if orig_parsed.get("kind") == "external":
                    o_shank = orig_parsed.get("shank_mm", 0)
                    n_shank = new_parsed.get("shank_mm", 0)
                    r["match_note"] = f"Близкий аналог (сечение {n_shank} мм вместо {o_shank} мм)"
                elif orig_parsed.get("kind") == "boring":
                    o_dia = orig_parsed.get("shank_diameter_mm", 0)
                    n_dia = new_parsed.get("shank_diameter_mm", 0)
                    r["match_note"] = f"Близкий аналог (Ø{n_dia} мм вместо Ø{o_dia} мм)"
                else:
                    r["match_note"] = "Аналог по сечению хвостовика"
            all_matches.append(r)
        if len(all_matches) >= limit:
            break
    
    return all_matches[:limit]


def compare_holder_shank(query_code: str, match_code: str) -> Optional[str]:
    """Compare shank dimensions between query and match.
    
    Returns note string if shank differs, None if same or unparseable.
    Forces match_type to "shank_equivalent" if different.
    """
    q_parsed = parse_external_holder(query_code)
    m_parsed = parse_external_holder(match_code)
    
    if not q_parsed or not m_parsed:
        return None
    
    q_kind = q_parsed.get("kind")
    m_kind = m_parsed.get("kind")
    
    if q_kind == "external" and m_kind == "external":
        q_shank = q_parsed.get("shank_mm")
        m_shank = m_parsed.get("shank_mm")
        if q_shank and m_shank and q_shank != m_shank:
            return f"Близкий аналог (сечение {int(m_shank)} мм вместо {int(q_shank)} мм)"
    
    elif q_kind == "boring" and m_kind == "boring":
        q_dia = q_parsed.get("shank_diameter_mm")
        m_dia = m_parsed.get("shank_diameter_mm")
        if q_dia and m_dia and q_dia != m_dia:
            return f"Близкий аналог (Ø{int(m_dia)} мм вместо Ø{int(q_dia)} мм)"
    
    return None