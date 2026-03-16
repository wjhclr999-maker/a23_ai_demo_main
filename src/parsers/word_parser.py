import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List

from docx import Document

from src.parsers.base import BaseParser


def normalize_text(text: str) -> str:
    return ' '.join((text or '').split()).strip()


class WordParser(BaseParser):
    parser_type = 'word'

    def parse(self, path: Path) -> Dict[str, Any]:
        try:
            return self._parse_regular(path)
        except Exception:
            return self._parse_via_xml_fallback(path)

    def _parse_regular(self, path: Path) -> Dict[str, Any]:
        doc = Document(path)
        paragraphs = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]

        tables: List[List[List[str]]] = []
        records: List[Dict[str, Any]] = []
        for table in doc.tables:
            rows = [[normalize_text(cell.text) for cell in row.cells] for row in table.rows]
            tables.append(rows)
            derived = self._table_to_records(path.name, rows)
            records.extend(derived)

        return {
            'parser_type': self.parser_type,
            'type': 'word',
            'path': str(path),
            'file_name': path.name,
            'paragraphs': paragraphs,
            'tables': tables,
            'records': records,
            'text': '\n'.join(paragraphs),
        }

    def _parse_via_xml_fallback(self, path: Path) -> Dict[str, Any]:
        paragraphs: List[str] = []
        with zipfile.ZipFile(path, 'r') as zf:
            xml_bytes = zf.read('word/document.xml')
        root = ET.fromstring(xml_bytes)
        ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
        for para in root.findall('.//w:p', ns):
            texts = [node.text or '' for node in para.findall('.//w:t', ns)]
            joined = ''.join(texts).strip()
            if joined:
                paragraphs.append(joined)
        return {
            'parser_type': self.parser_type,
            'type': 'word',
            'path': str(path),
            'file_name': path.name,
            'paragraphs': paragraphs,
            'tables': [],
            'records': [],
            'text': '\n'.join(paragraphs),
            'warnings': ['使用XML兜底解析，未完整保留表格结构'],
        }

    @staticmethod
    def _table_to_records(file_name: str, rows: List[List[str]]) -> List[Dict[str, Any]]:
        if not rows or len(rows) < 2:
            return []
        headers = [str(x).strip() for x in rows[0] if str(x).strip()]
        if len(headers) < 2:
            return []
        records = []
        for row in rows[1:]:
            if not any(str(v).strip() for v in row):
                continue
            fields = {}
            for idx, header in enumerate(headers):
                value = row[idx] if idx < len(row) else ''
                fields[header] = value
            records.append({
                'source_file': file_name,
                'record_type': 'word_table_row',
                'fields': fields,
                'evidence': {'row_values': row},
            })
        return records
