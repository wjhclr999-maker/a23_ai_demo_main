from __future__ import annotations

import json
from typing import Dict, List


BACKFILL_SYSTEM_RULE = """
你是字段补缺器，不是全文抽取器。
只允许根据给定候选证据补全缺失字段。
必须输出 JSON，不得解释。
如果无法确定，字段保持空字符串。
""".strip()


def build_backfill_prompt(record_type: str, current_fields: Dict[str, str], evidence_list: List[str], required_fields: List[str]) -> str:
    payload = {
        "task": "backfill_missing_fields_only",
        "record_type": record_type,
        "required_fields": required_fields,
        "current_fields": current_fields,
        "evidence_list": evidence_list,
        "rules": [
            "只能补缺失字段，已有字段除非证据强冲突否则不要改",
            "不要臆造没有证据的值",
            "仅输出 JSON 对象",
        ],
    }
    return BACKFILL_SYSTEM_RULE + "\n\n" + json.dumps(payload, ensure_ascii=False, indent=2)


def should_backfill(record: Dict[str, str], max_missing: int = 2) -> bool:
    missing = [k for k, v in record.items() if not str(v).strip()]
    return 0 < len(missing) <= max_missing
