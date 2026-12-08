import os
import platform
from pathlib import Path

from .base import PlatformAdapter

_ARCH_NORMALIZATION = {
    "AMD64": "x86_64",
    "X86_64": "x86_64",
    "ARM64": "arm64",
    "AARCH64": "arm64",
}


def _normalize_architecture(machine: str) -> str:
    return _ARCH_NORMALIZATION.get(machine.upper(), machine)


class WindowsAdapter(PlatformAdapter):
    """Сведения о Windows и пользовательские пути."""

    def describe_os(self) -> dict:
        machine = platform.machine()
        return {
            "os_family": "Windows",
            "os_version": platform.release(),
            "architecture": _normalize_architecture(machine),
        }

    def get_user_data_directory(self) -> Path:
        # Каталог пользовательских данных без прав администратора.
        return Path.home() / "AppData" / "Local" / "ReadinessAgent"

    def required_command(self) -> str:
        return "cmd.exe"
