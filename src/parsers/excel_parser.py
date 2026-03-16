from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, List, Tuple

from openpyxl import load_workbook

from src.parsers.base import BaseParser


KNOWN_HEADER_KEYWORDS = {
    '城市', '区', '站点名称', '监测时间', '日期', '国家', '国家/地区', 'GDP总量', 'GDP总量（亿元）',
    '常住人口', '人均GDP', '一般公共预算收入', '空气质量指数', 'PM10监测值', 'PM2.5监测值',
    '首要污染物', '污染类型', '项目名称', '合同金额', '签订日期', '甲方单位'
}

INDEX_LIKE_HEADERS = {'序号', '编号', 'ID', 'id', 'index'}


def normalize_header(value: Any) -> str:
    if value is None:
        return ''
    return str(value).strip().replace('\n', '').replace('\r', '')



def normalize_value(value: Any):
    if value is None:
        return ''
    if isinstance(value, datetime):
        return value.strftime('%Y-%m-%d %H:%M:%S')
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, str):
        return value.strip()
    return value


class ExcelParser(BaseParser):
    parser_type = 'excel'

    def parse(self, path: Path) -> Dict[str, Any]:
        result: Dict[str, Any] = {
            'parser_type': self.parser_type,
            'type': 'excel',
            'path': str(path),
            'file_name': path.name,
            'sheets': [],
            'records': [],
            'text': '',
            'warnings': [],
            'record_count': 0,
        }
        try:
            wb = load_workbook(path, read_only=True, data_only=True)
        except Exception as e:
            result['error'] = f'Excel读取失败: {e}'
            return result

        text_parts: List[str] = []
        for ws in wb.worksheets:
            rows = list(ws.iter_rows(values_only=True))
            if not rows:
                continue
            header_idx, headers = self._find_header(rows)
            clean_headers = self._dedupe_headers(headers)
            non_index_headers = [h for h in clean_headers if h and h not in INDEX_LIKE_HEADERS]
            row_count = max(len(rows) - (header_idx + 1), 0)
            result['sheets'].append({
                'sheet_name': ws.title,
                'header_row_index': header_idx,
                'headers': clean_headers,
                'row_count': row_count,
            })

            if len(rows) == 1 and len(non_index_headers) <= 1:
                result['warnings'].append(f'工作表 {ws.title} 只有单行且仅检测到弱表头 {clean_headers}，疑似空壳文件或导出不完整')

            if clean_headers:
                text_parts.append(f'【工作表】{ws.title}\n表头：' + ' | '.join(clean_headers))

            for row in rows[header_idx + 1:]:
                if self._is_blank_row(row):
                    continue
                fields: Dict[str, Any] = {}
                row_preview = []
                for idx, header in enumerate(clean_headers):
                    if not header or header in INDEX_LIKE_HEADERS:
                        continue
                    value = normalize_value(row[idx]) if idx < len(row) else ''
                    fields[header] = value
                    row_preview.append(f'{header}: {value}')
                if fields and any(str(v).strip() for v in fields.values()):
                    result['records'].append({
                        'source_file': path.name,
                        'sheet_name': ws.title,
                        'record_type': 'excel_row',
                        'fields': fields,
                        'evidence': {'row_values': [normalize_value(x) for x in row]},
                    })
                    text_parts.append('；'.join(str(x) for x in row_preview if str(x).strip()))

        result['record_count'] = len(result['records'])
        result['text'] = '\n'.join(text_parts)
        if result['record_count'] == 0 and not result.get('error'):
            result['warnings'].append('Excel 未解析出任何有效数据行')
        return result

    def _find_header(self, rows: List[Tuple[Any, ...]]):
        best_idx = 0
        best_headers: List[str] = []
        best_score = -10**9
        for idx, row in enumerate(rows[:30]):
            normalized = [normalize_header(x) for x in row]
            values = [x for x in normalized if x]
            if not values:
                continue
            unique_count = len(set(values))
            short_count = sum(1 for x in values if len(x) <= 20)
            keyword_hits = sum(1 for x in values if x in KNOWN_HEADER_KEYWORDS)
            non_index_count = sum(1 for x in values if x not in INDEX_LIKE_HEADERS)
            long_text_penalty = sum(1 for x in values if len(x) > 30)
            single_cell_penalty = 5 if len(values) == 1 else 0
            score = keyword_hits * 6 + unique_count * 1.2 + short_count * 0.3 + non_index_count * 0.5 - long_text_penalty * 2 - single_cell_penalty
            if score > best_score:
                best_score = score
                best_idx = idx
                best_headers = normalized
        return best_idx, best_headers

    @staticmethod
    def _dedupe_headers(headers: List[str]) -> List[str]:
        seen: Dict[str, int] = {}
        result: List[str] = []
        for raw in headers:
            h = normalize_header(raw)
            if not h:
                result.append('')
                continue
            count = seen.get(h, 0)
            if count == 0:
                result.append(h)
            else:
                result.append(f'{h}_{count + 1}')
            seen[h] = count + 1
        return result

    @staticmethod
    def _is_blank_row(row: Tuple[Any, ...]) -> bool:
        return all(v is None or str(v).strip() == '' for v in row)
