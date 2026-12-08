import os
import shutil
import sys
import tempfile
from pathlib import Path

from .platforms.base import PlatformAdapter


def collect_observations(adapter: PlatformAdapter) -> dict:
    """Безопасно собрать реальные измерения.

    Обязательные поля: python_version, free_disk_mb, data_dir_writable,
    data_directory, required_command, command_present.
    Если значение определить не удалось — None и диагностика, без подмены успехом.
    """
    data_dir = adapter.get_user_data_directory()
    command = adapter.required_command()

    # Python-версия как строка "major.minor.micro".
    try:
        python_version = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    except Exception:  # pragma: no cover - защита на всякий случай
        python_version = None

    # Свободное место на диске в каталоге пользовательских данных (МБ).
    free_disk_mb = None
    try:
        # Убедимся, что каталог существует для измерения.
        data_dir.mkdir(parents=True, exist_ok=True)
        usage = shutil.disk_usage(str(data_dir))
        free_disk_mb = round(usage.free / (1024 * 1024), 1)
    except OSError:
        free_disk_mb = None

    # Доступность системной команды.
    try:
        command_present = shutil.which(command) is not None
    except (OSError, ValueError):
        command_present = None

    # Права записи в пользовательский каталог (временный файл).
    data_dir_writable = None
    try:
        data_dir.mkdir(parents=True, exist_ok=True)
        probe_path = data_dir / ".readiness_agent_probe"
        try:
            with tempfile.NamedTemporaryFile(
                dir=str(data_dir), prefix=".readiness_agent_", delete=False
            ) as tmp:
                probe_path = Path(tmp.name)
            probe_path.unlink()
            data_dir_writable = True
        except OSError:
            data_dir_writable = False
    except OSError:
        data_dir_writable = None

    return {
        "python_version": python_version,
        "free_disk_mb": free_disk_mb,
        "data_dir_writable": data_dir_writable,
        "data_directory": str(data_dir),
        "required_command": command,
        "command_present": command_present,
    }
