"""Самопроверка ПЗ № 15. Никаких сторонних библиотек."""
from __future__ import annotations
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def execute(base: Path, dataset: str, cwd: Path, output_dir: Path | None = None):
    command = [sys.executable, str(base / 'run_report.py'), '--dataset', dataset]
    if output_dir is not None:
        command.extend(['--output-dir', str(output_dir)])
    return subprocess.run(command, cwd=cwd, text=True, capture_output=True, encoding='utf-8', errors='replace')


def inspect_result(result, target: Path, expected: dict, dataset: str):
    if result.returncode != 0:
        return False, f'код завершения {result.returncode}: {result.stderr[-180:]}'
    if not target.is_file():
        return False, f'нет файла {target}'
    try:
        text = target.read_text(encoding='utf-8')
    except (UnicodeError, OSError) as error:
        return False, f'отчёт не читается как UTF-8: {error}'
    required = [f'Выборка: {dataset}', f"Всего записей: {expected['rows']}",
                f"{expected['done_label']}: {expected['done']}",
                f"{expected['amount_label']}: {expected['amount']:.2f}"]
    missing = [x for x in required if x not in text]
    if missing:
        return False, 'неверные показатели или содержимое: ' + '; '.join(missing)
    return True, 'результаты и UTF-8 подтверждены'


def main():
    expected = json.loads((ROOT / 'checks' / 'expected.json').read_text(encoding='utf-8'))
    failures = 0
    with tempfile.TemporaryDirectory(prefix='pz15_') as tmp:
        dst = Path(tmp) / 'project'
        shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns('reports', '__pycache__', '.pytest_cache'))
        (dst / 'reports').mkdir(exist_ok=True)
        cases = [
            ('current, каталог проекта', 'current', dst, None),
            ('archive, посторонний cwd', 'archive', Path(tmp), None),
            ('current, отдельный каталог', 'current', Path(tmp), Path(tmp)/'custom_out'),
        ]
        for title, dataset, cwd, alternate in cases:
            result = execute(dst, dataset, cwd, alternate)
            output = (alternate if alternate else dst/'reports') / f'{dataset}_summary.txt'
            ok, description = inspect_result(result, output, expected[dataset], dataset)
            print(('PASS' if ok else 'FAIL') + ': ' + title + ' — ' + description)
            failures += not ok
        # controlled negative test: missing source must be reported as failure
        src=dst / expected['current']['source']
        relocated=src.with_suffix('.disabled')
        src.rename(relocated)
        try:
            (dst/'reports'/'current_summary.txt').unlink(missing_ok=True)
            result = execute(dst,'current',dst)
            combined = (result.stdout + '\n' + result.stderr).lower()
            ok = result.returncode != 0 and 'успешно' not in combined and 'сформирован' not in combined
            print(('PASS' if ok else 'FAIL')+': отсутствующий исходный файл — '+
                  ('ошибка корректно отражена' if ok else 'требуются ненулевой код и честное сообщение об ошибке'))
            failures += not ok
        finally:
            relocated.rename(src)
    print(f'Результат самопроверки: {4-failures}/4. Выполните проверки на Windows и Linux отдельно.')
    return int(bool(failures))


if __name__ == '__main__':
    raise SystemExit(main())
