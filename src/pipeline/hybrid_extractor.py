from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Sequence

from src.extractors.completeness_validator import CompletenessValidator
from src.extractors.normalizer import AliasNormalizer, canonicalize_entity
from src.extractors.pattern_library import PatternLibrary
from src.knowledge.loader import KnowledgeBase


@dataclass
class HybridResult:
    records: List[Dict]
    validation: Dict


class HybridExtractor:
    def __init__(self, kb: KnowledgeBase):
        self.kb = kb
        self.alias_normalizer = AliasNormalizer(kb.field_aliases)
        self.pattern_library = PatternLibrary()

    def extract_city_report(self, text: str, expected_cities: Sequence[str] | None = None) -> HybridResult:
        matches = self.pattern_library.match_all(text)
        records: List[Dict] = []
        seen = set()

        for m in matches:
            fields = self.alias_normalizer.normalize_record_keys(m.fields)
            city = canonicalize_entity(fields.get("城市", ""), self.kb.city_dict) or fields.get("城市", "")
            fields["城市"] = city
            sig = tuple(sorted(fields.items()))
            if sig in seen:
                continue
            seen.add(sig)
            records.append({
                "record_type": "city_economy",
                "fields": fields,
                "confidence": m.confidence,
                "evidence": {"text": m.evidence},
                "pattern_name": m.pattern_name,
            })

        validator = CompletenessValidator(
            required_fields=["城市", "GDP总量（亿元）", "常住人口（万）", "人均GDP（元）", "一般公共预算收入（亿元）"],
            entity_key="城市",
        )
        report = validator.validate_records(records, expected_entities=expected_cities)
        return HybridResult(records=records, validation=report.__dict__)

    def extract_table_rows(self, rows: List[Dict], entity_key: str, required_fields: Sequence[str], expected_entities: Sequence[str] | None = None) -> HybridResult:
        normalized_rows = []
        for row in rows:
            fields = self.alias_normalizer.normalize_record_keys(row)
            if entity_key in fields:
                fields[entity_key] = canonicalize_entity(fields.get(entity_key, ""), self.kb.city_dict) or fields.get(entity_key, "")
            normalized_rows.append({
                "record_type": "table_row",
                "fields": fields,
                "confidence": 0.98,
                "evidence": {"row": row},
                "pattern_name": "table_direct",
            })

        validator = CompletenessValidator(required_fields=required_fields, entity_key=entity_key)
        report = validator.validate_records(normalized_rows, expected_entities=expected_entities)
        return HybridResult(records=normalized_rows, validation=report.__dict__)
