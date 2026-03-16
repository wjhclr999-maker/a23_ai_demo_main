from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List


@dataclass
class KnowledgeBase:
    field_aliases: Dict[str, List[str]]
    city_dict: Dict[str, List[str]]
    pollutant_dict: Dict[str, List[str]]
    station_dict: Dict[str, List[str]]


def _load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def load_knowledge_base(base_dir: str | Path) -> KnowledgeBase:
    base = Path(base_dir)
    return KnowledgeBase(
        field_aliases=_load_json(base / "field_aliases.json"),
        city_dict=_load_json(base / "city_dict.json"),
        pollutant_dict=_load_json(base / "pollutant_dict.json"),
        station_dict=_load_json(base / "station_dict.json"),
    )
