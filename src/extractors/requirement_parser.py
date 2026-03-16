import re
from typing import Any, Dict, List


class RequirementParser:
    def parse(self, text: str) -> Dict[str, Any]:
        result: Dict[str, Any] = {
            'raw_text': text or '',
            'date_ranges': [],
            'equals_filters': {},
            'table_specs': [],
        }
        if not text:
            return result

        for m in re.finditer(r'(\d{4}[/-]\d{1,2}[/-]\d{1,2}(?:\s+\d{1,2}:\d{2}:\d{2}(?:\.\d+)?)?)\s*[到至-]\s*(\d{4}[/-]\d{1,2}[/-]\d{1,2}(?:\s+\d{1,2}:\d{2}:\d{2}(?:\.\d+)?)?)', text):
            result['date_ranges'].append((m.group(1), m.group(2)))

        for key in ['监测时间', '日期', '城市', '国家/地区', '国家', '省份']:
            m = re.search(rf'{re.escape(key)}[:：]\s*([^\n\r\t]+)', text)
            if m:
                result['equals_filters'][key] = m.group(1).strip()

        result['table_specs'] = self._parse_table_specs(text)
        return result

    def _parse_table_specs(self, text: str) -> List[Dict[str, Any]]:
        table_specs: List[Dict[str, Any]] = []
        blocks = re.split(r'(?=表[一二三四五六七八九十0-9]+[：:])', text)
        for block in blocks:
            block = block.strip()
            if not block.startswith('表'):
                continue
            spec: Dict[str, Any] = {'raw_block': block, 'equals_filters': {}, 'date_ranges': []}
            title_match = re.match(r'(表[一二三四五六七八九十0-9]+)[：:]', block)
            if title_match:
                spec['table_label'] = title_match.group(1)
            for key in ['监测时间', '日期', '城市', '国家/地区', '国家', '省份']:
                m = re.search(rf'{re.escape(key)}[:：]\s*([^\n\r\t]+)', block)
                if m:
                    spec['equals_filters'][key] = m.group(1).strip()
            for m in re.finditer(r'(\d{4}[/-]\d{1,2}[/-]\d{1,2}(?:\s+\d{1,2}:\d{2}:\d{2}(?:\.\d+)?)?)\s*[到至-]\s*(\d{4}[/-]\d{1,2}[/-]\d{1,2}(?:\s+\d{1,2}:\d{2}:\d{2}(?:\.\d+)?)?)', block):
                spec['date_ranges'].append((m.group(1), m.group(2)))
            if spec['equals_filters'] or spec['date_ranges']:
                table_specs.append(spec)
        return table_specs
