import json
from typing import Any, Dict

from src.pipeline.orchestrator import InputOrchestrator


_orchestrator = InputOrchestrator()


def collect_input_bundle(input_dir: str) -> Dict[str, Any]:
    return _orchestrator.load_documents(input_dir)


def collect_all_text(input_dir: str) -> str:
    bundle = collect_input_bundle(input_dir)
    return bundle.get('all_text', '')


def try_internal_structured_extract(profile: dict, loaded_bundle: Dict[str, Any]):
    return _orchestrator.try_internal_structured_extract(profile, loaded_bundle)


def load_profile(profile_path: str) -> dict:
    with open(profile_path, 'r', encoding='utf-8') as f:
        return json.load(f)
