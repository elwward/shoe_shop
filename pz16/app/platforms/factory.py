import platform
import sys

from .base import PlatformAdapter


def get_adapter(system_name: str | None = None) -> PlatformAdapter:
    """Выбрать подходящий адаптер. При None определить текущую ОС."""
    if system_name is None:
        system_name = platform.system()
    normalized = system_name.strip().lower()
    if normalized == "windows":
        from .windows import WindowsAdapter
        return WindowsAdapter()
    if normalized == "linux":
        from .linux import LinuxAdapter
        return LinuxAdapter()
    raise ValueError(f"Неподдерживаемая операционная система: {system_name!r}")
