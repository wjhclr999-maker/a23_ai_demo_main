from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict


class BaseParser(ABC):
    parser_type = 'base'

    @abstractmethod
    def parse(self, path: Path) -> Dict[str, Any]:
        raise NotImplementedError
