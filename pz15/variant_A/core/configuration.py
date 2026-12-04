from pathlib import Path
import json

BASE_DIR = Path(__file__).resolve().parent.parent


def load_settings():
    # Настройки хранятся в каталоге проекта и не зависят от текущего каталога.
    config_path = BASE_DIR / 'config' / 'settings.json'
    return json.loads(config_path.read_text(encoding='utf-8'))
