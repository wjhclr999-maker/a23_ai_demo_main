from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Dict, List


@dataclass
class PatternMatch:
    pattern_name: str
    fields: Dict[str, str]
    confidence: float
    evidence: str


class PatternLibrary:
    def __init__(self):
        self._patterns: List[tuple[str, re.Pattern, Callable[[re.Match], Dict[str, str]], float]] = []
        self._register_default_patterns()

    def _register(self, name: str, regex: str, mapper: Callable[[re.Match], Dict[str, str]], confidence: float) -> None:
        self._patterns.append((name, re.compile(regex, re.S), mapper, confidence))

    def _register_default_patterns(self) -> None:
        # 模板 A：城市 -> GDP -> 人口 -> 人均 -> 财政
        self._register(
            "city_gdp_pop_percap_budget",
            r"(?P<城市>[\u4e00-\u9fa5]{2,6})[^。；\n]{0,60}?GDP(?:总量)?[^\d]{0,10}(?P<GDP总量（亿元）>\d+(?:\.\d+)?)\s*亿元[^。；\n]{0,80}?常住人口[^\d]{0,10}(?P<常住人口（万）>\d+(?:\.\d+)?)\s*万[^。；\n]{0,80}?人均\s*GDP[^\d]{0,10}(?P<人均GDP（元）>\d+(?:\.\d+)?)\s*元[^。；\n]{0,100}?(?:一般公共预算收入|财政收入)[^\d]{0,10}(?P<一般公共预算收入（亿元）>\d+(?:\.\d+)?)\s*亿元",
            lambda m: m.groupdict(),
            0.95,
        )
        # 模板 B：城市 -> 人口 -> GDP -> 人均 -> 财政（重庆类）
        self._register(
            "city_pop_gdp_percap_budget",
            r"(?P<城市>[\u4e00-\u9fa5]{2,6})[^。；\n]{0,60}?人口[^\d]{0,10}(?P<常住人口（万）>\d+(?:\.\d+)?)\s*万[^。；\n]{0,80}?GDP(?:总量)?[^\d]{0,10}(?P<GDP总量（亿元）>\d+(?:\.\d+)?)\s*亿元[^。；\n]{0,80}?人均\s*GDP[^\d]{0,10}(?P<人均GDP（元）>\d+(?:\.\d+)?)\s*元[^。；\n]{0,100}?(?:一般公共预算收入|财政收入)[^\d]{0,10}(?P<一般公共预算收入（亿元）>\d+(?:\.\d+)?)\s*亿元",
            lambda m: m.groupdict(),
            0.93,
        )
        # 模板 C：空气质量表述
        self._register(
            "air_station_inline",
            r"(?P<城市>[\u4e00-\u9fa5]{2,10})[市省]?\s*(?P<区>[\u4e00-\u9fa5]{1,10})?[^\n]{0,20}?(?P<站点名称>[\u4e00-\u9fa5A-Za-z0-9\-（）()]{2,40})[^\n]{0,20}?(?:AQI|空气质量指数)[^\d]{0,5}(?P<空气质量指数>\d{1,4})[^\n]{0,20}?PM10[^\d]{0,5}(?P<PM10监测值>\d{1,4})?[^\n]{0,20}?PM2\.5[^\d]{0,5}(?P<PM2.5监测值>\d{1,4})?[^\n]{0,20}?(?P<首要污染物>PM2\.5|PM10|O3|NO2|SO2|CO)?[^\n]{0,10}?(?P<污染类型>优|良|轻度污染|中度污染|重度污染|严重污染)?",
            lambda m: {k: v for k, v in m.groupdict().items() if v},
            0.88,
        )

    def match_all(self, text: str) -> List[PatternMatch]:
        out: List[PatternMatch] = []
        for name, pattern, mapper, confidence in self._patterns:
            for m in pattern.finditer(text):
                fields = {k: v for k, v in mapper(m).items() if v}
                out.append(PatternMatch(name, fields, confidence, m.group(0)))
        return out
