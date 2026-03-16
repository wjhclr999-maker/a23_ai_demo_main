import argparse
import csv
import json
import shutil
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
PYTHON = sys.executable
MAIN_RUNNER = PROJECT_ROOT / 'main.py'
REG_OUT_DIR = PROJECT_ROOT / 'output' / 'regression'


def build_cases_from_dir(test_dir: Path):
    cases = []
    for task_dir in sorted([p for p in test_dir.iterdir() if p.is_dir()]):
        templates = sorted(task_dir.glob('*.xlsx')) + sorted(task_dir.glob('*.docx'))
        if not templates:
            continue
        cases.append({
            'name': task_dir.name,
            'template': str(templates[0]),
            'input_dir': str(task_dir),
        })
    return cases


def run_one_case(case: dict):
    case_name = case['name']
    out_dir = REG_OUT_DIR / case_name
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    cmd = [
        PYTHON, '-u', str(MAIN_RUNNER),
        '--template', case['template'],
        '--input-dir', case['input_dir'],
        '--output-dir', str(out_dir),
    ]
    p = subprocess.run(cmd, capture_output=True, text=True)
    (out_dir / 'stdout.txt').write_text(p.stdout, encoding='utf-8')
    (out_dir / 'stderr.txt').write_text(p.stderr, encoding='utf-8')

    result_path = out_dir / 'result.json'
    bundle_path = out_dir / 'report_bundle.json'
    result = json.loads(result_path.read_text(encoding='utf-8')) if result_path.exists() else {}
    bundle = json.loads(bundle_path.read_text(encoding='utf-8')) if bundle_path.exists() else {}

    return {
        'case': case_name,
        'success': p.returncode == 0,
        'returncode': p.returncode,
        'result': result,
        'runtime_metrics': bundle.get('runtime_metrics', {}),
        'run_summary': bundle.get('run_summary', {}),
        'out_dir': str(out_dir),
    }


def main():
    parser = argparse.ArgumentParser(description='批量回归运行器')
    parser.add_argument('--test-dir', default='data/test_cases', help='测试集目录')
    args = parser.parse_args()

    test_dir = (PROJECT_ROOT / args.test_dir).resolve()
    if not test_dir.exists():
        raise FileNotFoundError(f'测试集目录不存在: {test_dir}')

    REG_OUT_DIR.mkdir(parents=True, exist_ok=True)
    cases = build_cases_from_dir(test_dir)
    if not cases:
        print('[WARN] 未发现可运行任务目录（需要目录内至少包含一个模板文件）')
        return

    summary = []
    for case in cases:
        print(f"[RUN] {case['name']}")
        info = run_one_case(case)
        metrics = info.get('runtime_metrics', {})
        summary.append({
            'case': info['case'],
            'success': info['success'],
            'returncode': info['returncode'],
            'total_seconds': metrics.get('total_seconds'),
            'within_limit_seconds': metrics.get('within_limit_seconds'),
            'limit_seconds': metrics.get('limit_seconds'),
            'out_dir': info['out_dir'],
        })
        print(f"[DONE] success={info['success']} total_seconds={metrics.get('total_seconds')}")

    (REG_OUT_DIR / 'report.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    with open(REG_OUT_DIR / 'report.csv', 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        writer.writeheader()
        writer.writerows(summary)

    print(f'\n回归报告已输出到: {REG_OUT_DIR}')


if __name__ == '__main__':
    main()
