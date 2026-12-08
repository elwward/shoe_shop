import json
from pathlib import Path


def save_reports(report: dict, output_dir: Path) -> tuple[Path, Path]:
    """Записать summary.json и summary.txt в UTF-8; вернуть оба пути.

    JSON: сохранить все поля report без потери кириллицы.
    TXT: название, среда, режим REAL/SIMULATION, результаты 6 проверок,
    итоговое заключение. Каталог создать при необходимости.
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    json_path = output_dir / "summary.json"
    text_path = output_dir / "summary.txt"

    json_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    lines = []
    lines.append(f"Агент проверки готовности рабочего места")
    lines.append(f"Профиль: {report.get('profile', 'Без названия')}")
    lines.append(f"Время проверки (UTC): {report.get('generated_at_utc', '')}")
    lines.append(f"Режим: {report.get('mode', 'REAL')}")
    if report.get("scenario"):
        lines.append(f"Сценарий: {report['scenario']}")
    lines.append("")

    env = report.get("environment", {})
    lines.append("Среда:")
    lines.append(f"  ОС: {env.get('os_family', '')} {env.get('os_version', '')}")
    lines.append(f"  Архитектура: {env.get('architecture', '')}")
    lines.append(f"  Python: {env.get('python_version', '')}")
    lines.append(f"  Каталог данных: {env.get('data_directory', '')}")
    lines.append(f"  Команда: {env.get('required_command', '')}")
    lines.append("")

    lines.append("Результаты проверок:")
    for check in report.get("checks", []):
        status = check.get("status", "UNKNOWN")
        lines.append(
            f"  [{status}] {check.get('id', '')}: "
            f"ожидалось={check.get('expected', '')}, "
            f"фактически={check.get('actual', '')} — {check.get('message', '')}"
        )
    lines.append("")

    conclusion = report.get("conclusion", "UNKNOWN")
    lines.append(f"Итоговое заключение: {conclusion}")
    lines.append("")

    text_path.write_text("\n".join(lines), encoding="utf-8")

    return json_path, text_path
