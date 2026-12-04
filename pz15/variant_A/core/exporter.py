from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def save_report(config, dataset, quantity, done, amount, requested_output=None):
    if requested_output is None:
        destination_dir = BASE_DIR / 'reports'
    else:
        destination_dir = Path(requested_output)
    destination_dir.mkdir(parents=True, exist_ok=True)
    destination = destination_dir / f'{dataset}_summary.txt'
    text = (f"Отчёт: {config['title']}\n"
            f"Выборка: {dataset}\n"
            f"Всего записей: {quantity}\n"
            f"{config['done_label']}: {done}\n"
            f"{config['amount_label']}: {amount:.2f}\n")
    destination.write_text(text, encoding='utf-8')
    return destination
