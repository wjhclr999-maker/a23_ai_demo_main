from pathlib import Path
from typing import Any, Dict, List

from src.extractors.city_economy import CityEconomyExtractor
from src.extractors.requirement_parser import RequirementParser
from src.extractors.tabular_projection import TabularProjector
from src.parsers.factory import SUPPORTED_SUFFIXES, get_parser


class InputOrchestrator:
    def __init__(self):
        self.city_extractor = CityEconomyExtractor()
        self.requirement_parser = RequirementParser()
        self.projector = TabularProjector()

    def load_documents(self, input_dir: str) -> Dict[str, Any]:
        base = Path(input_dir)
        docs: List[Dict[str, Any]] = []
        aggregated_texts: List[str] = []
        warnings: List[str] = []

        if not base.exists():
            return {'documents': [], 'all_text': '', 'warnings': [f'输入目录不存在: {input_dir}']}

        for path in sorted(base.rglob('*')):
            if not path.is_file() or path.suffix.lower() not in SUPPORTED_SUFFIXES:
                continue
            parser = get_parser(path)
            if parser is None:
                continue
            parsed = parser.parse(path)
            docs.append(parsed)
            text = str(parsed.get('text', '')).strip()
            if text:
                aggregated_texts.append(f'【文件名】{path.name}\n{text}')
            elif parsed.get('records'):
                aggregated_texts.append(f'【文件名】{path.name}\n共解析出 {len(parsed["records"])} 条结构化记录')
            if parsed.get('warnings'):
                warnings.extend([f'{path.name}: {w}' for w in parsed['warnings']])
            if parsed.get('error'):
                warnings.append(f'{path.name}: {parsed["error"]}')

        return {
            'documents': docs,
            'all_text': '\n\n'.join(aggregated_texts),
            'warnings': warnings,
        }

    def try_internal_structured_extract(self, profile: dict, loaded: Dict[str, Any]) -> Dict[str, Any] | None:
        if profile.get('task_mode') != 'table_records':
            return None

        documents = loaded.get('documents', [])
        conditions = self._collect_conditions(documents)
        template_columns = [item.get('name', '') for item in profile.get('fields', [])]

        if self.city_extractor.matches_profile(profile):
            records = []
            for doc in documents:
                records.extend(self.city_extractor.extract(doc))
            if records:
                projected = self.projector.project_records(records, template_columns)
                return {'records': [rec['fields'] for rec in projected], '_internal_route': 'city_economy'}

        table_records = []
        for doc in documents:
            for rec in doc.get('records', []) or []:
                table_records.append(rec)

        if table_records:
            table_specs = conditions.get('table_specs', []) or []
            if profile.get('template_mode') == 'word_table' and table_specs:
                groups = []
                all_records: List[Dict[str, Any]] = []
                for idx, spec in enumerate(table_specs):
                    projected = self.projector.filter_and_project(table_records, template_columns, spec)
                    projected_fields = [rec['fields'] for rec in projected if any(str(v).strip() for v in rec['fields'].values())]
                    groups.append({
                        'table_index': idx,
                        'table_label': spec.get('table_label', f'表{idx + 1}'),
                        'conditions': spec,
                        'records': projected_fields,
                    })
                    all_records.extend(projected_fields)
                if any(group['records'] for group in groups):
                    return {
                        'records': all_records,
                        '_table_groups': groups,
                        '_internal_route': 'tabular_projection_multi_table',
                    }

            projected = self.projector.filter_and_project(table_records, template_columns, conditions)
            projected_fields = [rec['fields'] for rec in projected if any(str(v).strip() for v in rec['fields'].values())]
            if projected_fields:
                return {'records': projected_fields, '_internal_route': 'tabular_projection'}

        return None

    def _collect_conditions(self, documents: List[Dict[str, Any]]) -> Dict[str, Any]:
        merged: Dict[str, Any] = {'date_ranges': [], 'equals_filters': {}, 'table_specs': []}
        for doc in documents:
            if doc.get('type') not in ['text', 'markdown', 'word']:
                continue
            text = doc.get('text', '')
            parsed = self.requirement_parser.parse(text)
            merged['date_ranges'].extend(parsed.get('date_ranges', []))
            merged['equals_filters'].update(parsed.get('equals_filters', {}))
            merged['table_specs'].extend(parsed.get('table_specs', []))
        return merged
