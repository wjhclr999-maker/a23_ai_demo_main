# a23_ai_demo

这是基于你原始主线改造后的工程版 `a23_ai_demo`。

## 这次改了什么

### 保留的部分
- 仍然保留 `main.py` 作为主入口
- 仍然保留“模板 -> 自动生成 profile -> 抽取 -> 填表 -> 输出”的主线
- 原有 `auto_profile`、`postprocess`、`writers` 等能力继续可用

### 新增的工业级能力
- 新增多格式解析器：`Excel / Word / TXT / MD`
- 新增目录级输入编排：自动扫描 `input-dir` 下全部支持文件
- 新增内部结构化抽取优先路由：
  - Excel 行记录直投影
  - Word 表格行转 records
  - 城市经济百强类文本专用记录级抽取
- 新增批量回归入口：`regression_runner.py`
- 将时限目标从 90 秒收紧为 40 秒

## 当前目录结构

```text
main.py
auto_profile.py
regression_runner.py
src/
  auto_profile/
  engine/
  parsers/
  extractors/
  pipeline/
  schemas/
```

## 主入口示例

```bash
python main.py \
  --template data/template/2025年中国城市经济百强全景报告-模板.xlsx \
  --input-dir data/in \
  --output-dir output/run_01
```

## 批量回归

```bash
python regression_runner.py --test-dir data/test_cases
```

## 运行逻辑

1. 自动识别模板结构并生成 profile
2. 扫描输入目录并解析多种文件
3. 若是表格类任务，先尝试内部结构化抽取
4. 若没有拿到足够结构化结果，再走 RAG / 全文 + LLM
5. 执行后处理并回填模板

## 这次删除/清理了什么
- 删除了 `.venv`
- 删除了 `__pycache__`
- 删除了旧 `output` 产物，避免把历史测试垃圾一起打包

## 你接下来怎么用
先直接沿用你原来的主命令测试；如果之后你要把“多任务目录自动识别 + 批量模板分发”继续往前推，再在这套基础上扩就行。
