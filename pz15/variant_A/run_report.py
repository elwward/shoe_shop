import argparse
import sys

from core.configuration import load_settings
from core.ingest import load_rows, summarize
from core.exporter import save_report


def main():
    parser = argparse.ArgumentParser(description='Отчёт для внедрения')
    parser.add_argument('--dataset', choices=('current', 'archive'), default='current')
    parser.add_argument('--output-dir', default=None)
    arguments = parser.parse_args()
    try:
        config = load_settings()
        rows = load_rows(config, arguments.dataset)
        count, completed, total = summarize(rows)
        output = save_report(config, arguments.dataset, count, completed, total,
                             requested_output=arguments.output_dir)
        print(f'Отчёт сформирован: {output}')
        return 0
    except Exception as error:
        # Сбой не маскируется под успешное завершение.
        print(f'Сбой: {type(error).__name__}: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
