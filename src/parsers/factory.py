from pathlib import Path

from src.parsers.excel_parser import ExcelParser
from src.parsers.markdown_parser import MarkdownParser
from src.parsers.text_parser import TextParser
from src.parsers.word_parser import WordParser


SUPPORTED_SUFFIXES = {'.txt', '.md', '.docx', '.xlsx', '.xlsm'}


def get_parser(path: Path):
    ext = path.suffix.lower()
    if ext in ['.txt']:
        return TextParser()
    if ext in ['.md']:
        return MarkdownParser()
    if ext in ['.docx']:
        return WordParser()
    if ext in ['.xlsx', '.xlsm']:
        return ExcelParser()
    return None
