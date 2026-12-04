import csv
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DATE_FIELD = 'opened'
STATUS_FIELD = 'status'
AMOUNT_FIELD = 'hours'
DONE_STATUS = 'закрыта'


def load_rows(config, dataset):
    # Путь строится от каталога проекта, разделители каталогов — кроссплатформенные.
    filename = BASE_DIR / config['datasets'][dataset]
    with filename.open('r', encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream, delimiter=';'))


def _parse_amount(value):
    # В файлах десятичный разделитель — запятая; разбор не зависит от локали.
    return float(value.strip().replace(',', '.'))


def summarize(rows):
    total = 0.0
    done = 0
    for row in rows:
        datetime.strptime(row[DATE_FIELD].strip(), '%d.%m.%Y')
        total += _parse_amount(row[AMOUNT_FIELD])
        if row[STATUS_FIELD].strip().casefold() == DONE_STATUS:
            done += 1
    return len(rows), done, total
