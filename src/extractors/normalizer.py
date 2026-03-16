from __future__ import annotations

from typing import Dict, Iterable, Optional

try:
    from rapidfuzz import fuzz
except Exception:  # pragma: no cover
    fuzz = None


class AliasNormalizer:
    def __init__(self, alias_map: Dict[str, list[str]], threshold: int = 85):
        self.alias_map = alias_map
        self.threshold = threshold

    def normalize_field(self, raw_field: str) -> str:
        raw = (raw_field or "").strip()
        if not raw:
            return raw

        # 1) exact or alias hit
        for canonical, aliases in self.alias_map.items():
            if raw == canonical or raw in aliases:
                return canonical

        # 2) containment hit
        for canonical, aliases in self.alias_map.items():
            pool = [canonical, *aliases]
            if any(raw in item or item in raw for item in pool):
                return canonical

        # 3) fuzzy fallback
        if fuzz is not None:
            best_name = raw
            best_score = -1
            for canonical, aliases in self.alias_map.items():
                for item in [canonical, *aliases]:
                    score = fuzz.ratio(raw, item)
                    if score > best_score:
                        best_score = score
                        best_name = canonical
            if best_score >= self.threshold:
                return best_name

        return raw

    def normalize_record_keys(self, record: Dict[str, str]) -> Dict[str, str]:
        return {self.normalize_field(k): v for k, v in record.items()}


def canonicalize_entity(raw: str, entity_dict: Dict[str, list[str]]) -> Optional[str]:
    raw = (raw or "").strip()
    if not raw:
        return None
    for canonical, aliases in entity_dict.items():
        if raw == canonical or raw in aliases:
            return canonical
    for canonical, aliases in entity_dict.items():
        if any(raw in item or item in raw for item in [canonical, *aliases]):
            return canonical
    return None


def ignore_index_like_headers(headers: Iterable[str]) -> list[str]:
    blocked = {"序号", "编号", "id", "ID", "index", "Index"}
    return [h for h in headers if str(h).strip() not in blocked]
