import os
import platform
from pathlib import Path

from .base import PlatformAdapter

_ARCH_NORMALIZATION = {
    "X86_64": "x86_64",
    "AMD64": "x86_64",
    "AARCH64": "arm64",
    "ARM64": "arm64",
}


def _normalize_architecture(machine: str) -> str:
    return _ARCH_NORMALIZATION.get(machine.upper(), machine)


def _read_os_release() -> dict:
    """Читает /etc/os-release и возвращает словарь ключ-значение."""
    info = {}
    path = Path("/etc/os-release")
    if path.exists():
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                key, _, value = line.partition("=")
                info[key.strip()] = value.strip().strip('"')
    return info


class LinuxAdapter(PlatformAdapter):
    """Сведения о Linux и пользовательские пути."""

    def describe_os(self) -> dict:
        machine = platform.machine()
        release_info = _read_os_release()
        # Приоритет PRETTY_NAME, затем NAME + VERSION, затем platform.release().
        os_version = (
            release_info.get("PRETTY_NAME")
            or f"{release_info.get('NAME', 'Linux')} {release_info.get('VERSION', '')}".strip()
            or platform.release()
        )
        return {
            "os_family": "Linux",
            "os_version": os_version,
            "architecture": _normalize_architecture(machine),
        }

    def get_user_data_directory(self) -> Path:
        # XDG_DATA_HOME или ~/.local/share, подкаталог агента.
        base = os.environ.get("XDG_DATA_HOME")
        if base:
            return Path(base) / "readiness_agent"
        return Path.home() / ".local" / "share" / "readiness_agent"

    def required_command(self) -> str:
        return "sh"
