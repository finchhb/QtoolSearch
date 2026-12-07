"""
Data models for the category classifier.
"""
from dataclasses import dataclass, field
from typing import Optional, Dict, List, Any, Literal
from enum import Enum


class ConfidenceLevel(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    NONE = "none"


class TokenRole(str, Enum):
    MAIN = "MAIN"
    MOD = "MOD"
    MODIFIER = "MODIFIER"
    SIZE = "SIZE"
    UNKNOWN = "UNKNOWN"


@dataclass
class ExtractedEntity:
    entity_type: str  # INSERT_CODE, HOLDER_CODE, ER_CODE, THREAD_CODE, NUM
    value: str
    normalized_value: str
    start_char: int
    end_char: int
    token_indices: List[int] = field(default_factory=list)


@dataclass
class CategoryEntry:
    key: str
    group: str
    lemmas: List[str]
    aliases: List[str]
    forms: Dict[str, List[str]]
    ambiguous_lemmas: List[str] = field(default_factory=list)

    @property
    def all_forms(self) -> List[str]:
        all_forms = []
        for form_list in self.forms.values():
            all_forms.extend(form_list)
        return all_forms


@dataclass
class Token:
    text: str
    lemma: str
    index: int
    start_char: int
    end_char: int

    # Morphological flags
    can_be_nomn: bool = False
    can_be_gent: bool = False
    only_oblique: bool = False

    # Dictionary flags
    is_prep: bool = False
    is_size_marker: bool = False
    is_category_noun: bool = False
    category_entry: Optional[CategoryEntry] = None

    # Role assignment
    role: TokenRole = TokenRole.UNKNOWN
    segment_idx: int = -1

    # Adjective info
    adj_info: Optional[Dict[str, Any]] = None

    # Phrase matching
    matched_category_phrase: Optional[Dict] = None
    is_container: bool = False
    is_part: bool = False
    container_action: Optional[str] = None
    part_allowed_targets: List[str] = field(default_factory=list)
    part_attrs: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Segment:
    idx: int
    role: TokenRole
    tokens: List[Token] = field(default_factory=list)

    @property
    def text(self) -> str:
        return " ".join(t.text for t in self.tokens)


@dataclass
class HeadResult:
    head_token: Optional[Token] = None
    reason: str = ""
    is_ambiguous_multi: bool = False
    extra_attrs: Dict[str, Any] = field(default_factory=dict)


@dataclass
class CategoryTarget:
    """Target category in the qtool.ru catalog tree."""
    root_group: str             # e.g., "Фрезы"
    root_group_key: str         # e.g., "frezy"
    sub_category: Optional[str] = None  # e.g., "Фрезы трехсторонние с твердосплавными напайными пластинами"
    leaf_key: Optional[str] = None      # e.g., "trekhstoronnie_napaynye"
    url_prefixes: List[str] = field(default_factory=list)
    fallback_prefixes: List[str] = field(default_factory=list)
    exclude_prefixes: List[str] = field(default_factory=list)
    default_attrs: Dict[str, Any] = field(default_factory=dict)
    clarification_hints: List[str] = field(default_factory=list)


@dataclass
class ClassificationResult:
    group: Optional[str] = None
    confidence: ConfidenceLevel = ConfidenceLevel.NONE
    reason: str = ""
    attrs_hint: Dict[str, Any] = field(default_factory=dict)
    alternatives: List[Dict[str, Any]] = field(default_factory=list)
    normalized_query: str = ""
    extracted_entities: List[ExtractedEntity] = field(default_factory=list)
    debug_info: Optional[Dict[str, Any]] = None
    # v3: hierarchical category target
    category_target: Optional[CategoryTarget] = None
    # v3: inferred attributes (e.g., diameter from bare number)
    inferred_attrs: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        result = {
            "group": self.group,
            "confidence": self.confidence.value,
            "reason": self.reason,
            "attrs_hint": self.attrs_hint,
            "alternatives": self.alternatives,
            "normalized_query": self.normalized_query,
            "extracted_entities": [
                {"type": e.entity_type, "value": e.value, "normalized": e.normalized_value}
                for e in self.extracted_entities
            ],
        }
        if self.category_target:
            result["category_target"] = {
                "root_group": self.category_target.root_group,
                "root_group_key": self.category_target.root_group_key,
                "sub_category": self.category_target.sub_category,
                "leaf_key": self.category_target.leaf_key,
                "url_prefixes": self.category_target.url_prefixes,
                "fallback_prefixes": self.category_target.fallback_prefixes,
                "exclude_prefixes": self.category_target.exclude_prefixes,
                "default_attrs": self.category_target.default_attrs,
                "clarification_hints": self.category_target.clarification_hints,
            }
        if self.inferred_attrs:
            result["inferred_attrs"] = self.inferred_attrs
        return result