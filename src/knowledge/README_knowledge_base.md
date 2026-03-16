# 知识库与混合抽取层设计

## 目标
把抽取流程拆成：
1. 字段别名归一化
2. 领域词典标准化
3. 句式模板抽取
4. 完整性校验
5. 模型补缺

## 推荐目录

```text
src/
  knowledge/
    field_aliases.json
    city_dict.json
    pollutant_dict.json
    station_dict.json
    loader.py
  extractors/
    normalizer.py
    pattern_library.py
    completeness_validator.py
    model_backfill.py
  pipeline/
    hybrid_extractor.py
```

## 如何接入你现有主项目

### 1. 在 main.py 或 orchestrator.py 中加载知识库
```python
from src.knowledge.loader import load_knowledge_base
from src.pipeline.hybrid_extractor import HybridExtractor

kb = load_knowledge_base("src/knowledge")
extractor = HybridExtractor(kb)
```

### 2. 对表格类任务
- 先解析 Excel/Word 表格为 `rows: list[dict]`
- 走 `extract_table_rows(...)`
- 得到 `records + validation`

### 3. 对叙述型任务
- 先拿文档全文 `text`
- 走 `extract_city_report(text, expected_cities=...)`
- 如 `validation["missing_entities"]` 不为空，再进入模型补缺

## 维护规则

### 字段别名库怎么维护
- 每次发现“模板列名”和“源文档列名”不一致时，先改 `field_aliases.json`
- 原则：一个规范字段，对应多个别名
- 不要把业务值写进去，只写字段名

### 领域词典怎么维护
- `city_dict.json`：只存标准名 -> 别名列表
- `pollutant_dict.json`：只存污染物规范名 -> 常见写法
- `station_dict.json`：仅在站点名需要强校正时维护
- 原则：优先维护高频实体，不要一开始追求大全

### 句式模板库怎么维护
- 每次遇到漏抽，不是先改大模型，而是先判断能否抽象成“新句式”
- 可以按“类”维护：
  - 人口在前
  - GDP在前
  - 财政收入后置
  - 跨句补齐
- 新增模板时，必须带上 `pattern_name`

### 完整性校验器怎么维护
- 每个任务类型都定义：
  - 必填字段
  - 主实体键（如城市）
  - 预期实体列表（可选）
- 校验失败时，把结果写进 error log，而不是静默通过

### 模型补缺器怎么维护
- 仅在“缺 1~2 个字段”时调用
- 严禁把模型作为全文抽取主力
- 记录每次补缺前后的字段变化，方便回归

## 推荐依赖
- `rapidfuzz`：字段名/实体名模糊匹配
- `openpyxl` / `python-docx`：表格读取
- 你的现有模型客户端：只负责 backfill

## 不建议的做法
- 一上来就依赖更大的模型
- 把所有错误都塞进 prompt
- 没有校验器就直接写模板
- 每次新样本都单独写死 if/else
