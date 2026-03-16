import re
from typing import Any, Dict, List


class CityEconomyExtractor:
    FIELD_SET = {'城市名', 'GDP总量（亿元）', '常住人口（万）', '人均GDP（元）', '一般公共预算收入（亿元）'}

    BAD_CITY_WORDS = {
        '支出', '收入', '预算', '人口规模', '每一座城市都', '尽显国家财政', '依托', '万亿元的新', '预算收入',
        '中国城市', '双极领航', '中坚力量', '百强尾端', '经济总量', '一般公共'
    }

    CITY_HINTS = ['上海', '深圳', '苏州', '成都', '杭州', '武汉', '南京', '宁波', '天津', '青岛', '无锡', '长沙', '郑州', '福州', '济南', '合肥', '西安', '泉州', '南通', '常州', '佛山', '东莞', '烟台', '唐山', '徐州', '大连', '温州', '沈阳', '厦门', '昆明', '扬州', '绍兴', '盐城', '嘉兴', '泰州', '洛阳', '榆林', '宜昌', '惠州', '珠海', '临沂', '保定', '潍坊', '鄂尔多斯', '济宁', '淄博', '呼和浩特', '太原', '南阳', '赣州', '绵阳', '滁州', '邯郸', '遵义', '江门', '襄阳', '常德', '宜宾', '廊坊', '株洲', '新乡', '周口', '芜湖', '岳阳', '聊城', '德阳', '茂名', '连云港', '汕头', '邢台', '衡阳', '曲靖', '荆州', '肇庆', '信阳', '商丘', '驻马店', '桂林', '安顺', '上饶', '安庆', '莆田', '菏泽', '郴州', '宁德', '咸阳', '宜春', '德州', '南平', '清远', '益阳', '黄冈', '荆门', '邵阳', '怀化', '北京', '重庆', '广州', '九江', '六安']
    CITY_PATTERN = re.compile('|'.join(sorted(CITY_HINTS, key=len, reverse=True)))
    NUM = r'[\d,]+(?:\.\d+)?'

    def matches_profile(self, profile: dict) -> bool:
        names = {item.get('name', '') for item in profile.get('fields', [])}
        return self.FIELD_SET.issubset(names)

    def extract(self, parsed_doc: Dict[str, Any]) -> List[Dict[str, Any]]:
        text = parsed_doc.get('text', '')
        if not text:
            return []
        results: List[Dict[str, Any]] = []
        seen = set()
        for sentence in self._split_sentences(text):
            city = self._guess_city(sentence)
            if not city:
                continue
            fields = self._extract_fields(sentence)
            if not all(fields.values()):
                continue
            signature = tuple(fields.items())
            if signature in seen:
                continue
            seen.add(signature)
            results.append({
                'source_file': parsed_doc.get('file_name', ''),
                'record_type': 'city_economy',
                'fields': {'城市名': city, **fields},
                'evidence': {'text': sentence[:400]},
            })
        return results

    def _guess_city(self, sentence: str) -> str:
        prefix = re.sub(r'^[0-9、\-：:\s]+', '', sentence.strip())
        m = self.CITY_PATTERN.search(prefix[:20])
        if not m:
            return ''
        city = m.group(0).strip()
        if city in self.BAD_CITY_WORDS:
            return ''
        return city

    def _extract_fields(self, sentence: str) -> Dict[str, str]:
        return {
            'GDP总量（亿元）': self._find_value(sentence, [
                rf'GDP\s*总量\s*(?:达到|达|为|约为|位列第三|稳居全国第一|跃升至|增长至|拿下|突破)?\s*(?P<v>{self.NUM})\s*亿元',
                rf'(?P<v>{self.NUM})\s*亿元(?:的)?\s*GDP\s*总量',
            ]),
            '常住人口（万）': self._find_value(sentence, [
                rf'常住人口(?:达|约|为|控制在)?\s*(?P<v>{self.NUM})\s*万',
                rf'人口严控至\s*(?P<v>{self.NUM})\s*万',
                rf'(?P<v>{self.NUM})\s*万(?:常住人口|人口)(?:支撑起|对应|创造出|构成|基数)?',
                rf'(?P<v>{self.NUM})\s*万的庞大人口基数',
                rf'(?P<v>{self.NUM})\s*万的国际大都市',
            ]),
            '人均GDP（元）': self._find_value(sentence, [
                rf'人均\s*GDP\s*(?:高达|达|为)?\s*(?P<v>{self.NUM})\s*元',
                rf'(?P<v>{self.NUM})\s*元(?:的惊人|的高位|高位)?人均\s*GDP',
            ]),
            '一般公共预算收入（亿元）': self._find_value(sentence, [
                rf'(?:2025\s*年)?一般公共预算收入\s*(?:突破|为|跃升至|增长至|大幅增长至|提升至|达|达到)?\s*(?P<v>{self.NUM})\s*亿元',
            ]),
        }

    @staticmethod
    def _split_sentences(text: str) -> List[str]:
        parts = re.split(r'[。！？\n]+', text)
        return [p.strip() for p in parts if p and p.strip()]

    @staticmethod
    def _clean(value: str) -> str:
        return str(value).replace(',', '').strip()

    def _find_value(self, sentence: str, patterns: List[str]) -> str:
        for pattern in patterns:
            m = re.search(pattern, sentence)
            if m:
                return self._clean(m.group('v'))
        return ''
