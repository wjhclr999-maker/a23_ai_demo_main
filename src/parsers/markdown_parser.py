import re
from pathlib import Path
from typing import Any, Dict

from src.parsers.base import BaseParser
from src.parsers.text_parser import safe_read_text


class MarkdownParser(BaseParser):
    parser_type = 'markdown'

    def parse(self, path: Path) -> Dict[str, Any]:
        text = safe_read_text(path)
        lines = text.splitlines()
        titles, lists, tables, paragraphs = [], [], [], []
        current, table_buf = [], []
        in_table = False

        for line in lines:
            if re.match(r'^#{1,6}\s+', line):
                titles.append(line.strip())
                if current:
                    paragraphs.append(' '.join(current))
                    current = []
                continue
            if re.match(r'^\|.*\|$', line):
                in_table = True
                table_buf.append(line.rstrip())
                continue
            if in_table:
                tables.append('\n'.join(table_buf))
                table_buf = []
                in_table = False
            if re.match(r'^(\*|-|\+|\d+\.)\s+', line):
                lists.append(line.strip())
                continue
            if line.strip():
                current.append(line.strip())
            elif current:
                paragraphs.append(' '.join(current))
                current = []

        if table_buf:
            tables.append('\n'.join(table_buf))
        if current:
            paragraphs.append(' '.join(current))

        return {
            'parser_type': self.parser_type,
            'type': 'markdown',
            'path': str(path),
            'file_name': path.name,
            'titles': titles,
            'lists': lists,
            'tables': tables,
            'paragraphs': paragraphs,
            'text': text,
        }
