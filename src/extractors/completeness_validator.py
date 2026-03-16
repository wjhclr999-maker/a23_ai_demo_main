from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Sequence


@dataclass
class ValidationReport:
    expected_count: int | None = None
    actual_count: int = 0
    missing_entities: List[str] = field(default_factory=list)
    duplicated_entities: List[str] = field(default_factory=list)
    low_confidence_rows: List[int] = field(default_factory=list)
    empty_required_fields: List[dict] = field(default_factory=list)


class CompletenessValidator:
    def __init__(self, required_fields: Sequence[str], entity_key: str = "城市"):
        self.required_fields = list(required_fields)
        self.entity_key = entity_key

    def validate_records(self, records: List[Dict], expected_entities: Sequence[str] | None = None) -> ValidationReport:
        report = ValidationReport()
        report.actual_count = len(records)
        if expected_entities is not None:
            report.expected_count = len(expected_entities)
            got = [str(r.get("fields", {}).get(self.entity_key, "")).strip() for r in records]
            missing = sorted(set(expected_entities) - set(got))
            duplicated = sorted({x for x in got if x and got.count(x) > 1})
            report.missing_entities = missing
            report.duplicated_entities = duplicated

        for idx, rec in enumerate(records):
            fields = rec.get("fields", {})
            for rf in self.required_fields:
                if not str(fields.get(rf, "")).strip():
                    report.empty_required_fields.append({"row": idx, "field": rf, "entity": fields.get(self.entity_key, "")})
            if float(rec.get("confidence", 1.0)) < 0.80:
                report.low_confidence_rows.append(idx)
        return report
