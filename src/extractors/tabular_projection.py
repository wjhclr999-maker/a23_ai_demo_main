from datetime import datetime
from typing import Any, Dict, List


INDEX_LIKE_HEADERS = {'序号', '编号', 'ID', 'id', 'index'}


def normalize_header(value: Any) -> str:
    if value is None:
        return ''
    return str(value).strip().replace('\n', '').replace('\r', '')



def normalize_date_text(text: str) -> str:
    text = str(text).strip().replace('/', '-').split(' ')[0]
    parts = text.split('-')
    if len(parts) != 3:
        return ''
    y, m, d = parts
    return f'{int(y):04d}-{int(m):02d}-{int(d):02d}'


class TabularProjector:
    ALIAS_MAP = {
        '国家': ['国家/地区'],
        '国家/地区': ['国家'],
        '病例数': ['确诊数', '累计病例数'],
        '监测时间': ['日期'],
        '日期': ['监测时间'],
        '城市名': ['城市'],
        '城市': ['城市名'],
        '一般公共预算收入（亿元）': ['一般公共预算收入'],
        'GDP总量（亿元）': ['GDP总量', 'GDP'],
        '常住人口（万）': ['常住人口'],
        '人均GDP（元）': ['人均GDP'],
    }

    def project_records(self, records: List[Dict[str, Any]], template_columns: List[str]) -> List[Dict[str, Any]]:
        projected = []
        for rec in records:
            fields = {k: v for k, v in (rec.get('fields', {}) or {}).items() if normalize_header(k) not in INDEX_LIKE_HEADERS}
            new_fields = {col: self._pick_value(fields, col) for col in template_columns} if template_columns else fields
            projected.append({**rec, 'fields': new_fields})
        return projected

    def filter_and_project(self, records: List[Dict[str, Any]], template_columns: List[str], conditions: Dict[str, Any]) -> List[Dict[str, Any]]:
        filtered = []
        for rec in records:
            if self._match_conditions(rec.get('fields', {}), conditions):
                filtered.append(rec)
        return self.project_records(filtered, template_columns)

    def _match_conditions(self, fields: Dict[str, Any], conditions: Dict[str, Any]) -> bool:
        eq_filters = conditions.get('equals_filters', {})
        for k, v in eq_filters.items():
            actual = self._pick_value(fields, k)
            if actual in (None, ''):
                continue
            if str(actual).strip() != str(v).strip():
                return False
        date_ranges = conditions.get('date_ranges', [])
        if date_ranges:
            date_value = self._pick_value(fields, '日期') or self._pick_value(fields, '监测时间')
            if not date_value:
                return False
            normalized = normalize_date_text(str(date_value))
            if not normalized:
                return False
            try:
                actual_dt = datetime.strptime(normalized, '%Y-%m-%d')
            except ValueError:
                return False
            ok = False
            for start_raw, end_raw in date_ranges:
                start = datetime.strptime(normalize_date_text(start_raw), '%Y-%m-%d')
                end = datetime.strptime(normalize_date_text(end_raw), '%Y-%m-%d')
                if start <= actual_dt <= end:
                    ok = True
                    break
            if not ok:
                return False
        return True

    def _pick_value(self, fields: Dict[str, Any], target_col: str):
        target = normalize_header(target_col)
        for k, v in fields.items():
            if normalize_header(k) == target:
                return v
        for alias in self.ALIAS_MAP.get(target_col, []):
            for k, v in fields.items():
                if normalize_header(k) == normalize_header(alias):
                    return v
        return ''
