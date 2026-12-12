def _version_tuple(version_string: str) -> tuple:
    """Разобрать строку версии в кортеж целых чисел для безопасного сравнения."""
    parts = []
    for part in str(version_string).split("."):
        try:
            parts.append(int(part))
        except ValueError:
            parts.append(0)
    return tuple(parts)


def _version_satisfies(actual: str, minimum: str) -> bool:
    """Сравнение версий по числовым компонентам (3.9 < 3.10, не лексикографически)."""
    return _version_tuple(actual) >= _version_tuple(minimum)


_ARCH_NORMALIZATION = {
    "AMD64": "x86_64",
    "X86_64": "x86_64",
    "ARM64": "arm64",
    "AARCH64": "arm64",
}


def _normalize_architecture(value: str | None) -> str | None:
    if value is None:
        return None
    return _ARCH_NORMALIZATION.get(value.upper(), value)


def evaluate_checks(observations: dict, profile: dict) -> list[dict]:
    """Вернуть 6 проверок с id, status, expected, actual, message.

    Идентификаторы: os, architecture, python_version, disk_space,
    data_dir_access, command. Статусы: PASS, FAIL, UNKNOWN.
    Архитектуры AMD64/x86_64 и ARM64/aarch64 нормализуются.
    """
    supported_os = profile.get("supported_os", [])
    supported_architectures = profile.get("supported_architectures", [])
    minimum_python = profile.get("minimum_python", "0")
    minimum_free_disk_mb = profile.get("minimum_free_disk_mb", 0)

    checks = []

    # 1. Семейство ОС.
    os_family = observations.get("os_family")
    if os_family is None:
        checks.append({
            "id": "os",
            "status": "UNKNOWN",
            "expected": ", ".join(supported_os),
            "actual": None,
            "message": "Не удалось определить семейство операционной системы",
        })
    elif os_family in supported_os:
        checks.append({
            "id": "os",
            "status": "PASS",
            "expected": ", ".join(supported_os),
            "actual": os_family,
            "message": "Семейство ОС поддерживается",
        })
    else:
        checks.append({
            "id": "os",
            "status": "FAIL",
            "expected": ", ".join(supported_os),
            "actual": os_family,
            "message": "Семейство ОС не входит в поддерживаемые",
        })

    # 2. Архитектура.
    architecture = _normalize_architecture(observations.get("architecture"))
    if architecture is None:
        checks.append({
            "id": "architecture",
            "status": "UNKNOWN",
            "expected": ", ".join(supported_architectures),
            "actual": None,
            "message": "Не удалось определить архитектуру процессора",
        })
    elif architecture in supported_architectures:
        checks.append({
            "id": "architecture",
            "status": "PASS",
            "expected": ", ".join(supported_architectures),
            "actual": architecture,
            "message": "Архитектура поддерживается",
        })
    else:
        checks.append({
            "id": "architecture",
            "status": "FAIL",
            "expected": ", ".join(supported_architectures),
            "actual": architecture,
            "message": "Архитектура не входит в поддерживаемые",
        })

    # 3. Версия Python.
    python_version = observations.get("python_version")
    if python_version is None:
        checks.append({
            "id": "python_version",
            "status": "UNKNOWN",
            "expected": f"не ниже {minimum_python}",
            "actual": None,
            "message": "Не удалось определить версию Python",
        })
    elif _version_satisfies(python_version, minimum_python):
        checks.append({
            "id": "python_version",
            "status": "PASS",
            "expected": f"не ниже {minimum_python}",
            "actual": python_version,
            "message": "Версия Python соответствует требованию",
        })
    else:
        checks.append({
            "id": "python_version",
            "status": "FAIL",
            "expected": f"не ниже {minimum_python}",
            "actual": python_version,
            "message": "Версия Python ниже минимально требуемой",
        })

    # 4. Свободное место на диске.
    free_disk_mb = observations.get("free_disk_mb")
    if free_disk_mb is None:
        checks.append({
            "id": "disk_space",
            "status": "UNKNOWN",
            "expected": f"не менее {minimum_free_disk_mb} МБ",
            "actual": None,
            "message": "Не удалось определить свободное место на диске",
        })
    elif free_disk_mb >= minimum_free_disk_mb:
        checks.append({
            "id": "disk_space",
            "status": "PASS",
            "expected": f"не менее {minimum_free_disk_mb} МБ",
            "actual": f"{free_disk_mb} МБ",
            "message": "Достаточно свободного места на диске",
        })
    else:
        checks.append({
            "id": "disk_space",
            "status": "FAIL",
            "expected": f"не менее {minimum_free_disk_mb} МБ",
            "actual": f"{free_disk_mb} МБ",
            "message": "Недостаточно свободного места на диске",
        })

    # 5. Доступ на запись в каталог пользовательских данных.
    data_dir_writable = observations.get("data_dir_writable")
    if data_dir_writable is None:
        checks.append({
            "id": "data_dir_access",
            "status": "UNKNOWN",
            "expected": "каталог доступен для записи",
            "actual": None,
            "message": "Не удалось проверить право записи в пользовательский каталог",
        })
    elif data_dir_writable is True:
        checks.append({
            "id": "data_dir_access",
            "status": "PASS",
            "expected": "каталог доступен для записи",
            "actual": observations.get("data_directory", ""),
            "message": "Право записи в пользовательский каталог подтверждено",
        })
    else:
        checks.append({
            "id": "data_dir_access",
            "status": "FAIL",
            "expected": "каталог доступен для записи",
            "actual": observations.get("data_directory", ""),
            "message": "Нет права записи в пользовательский каталог",
        })

    # 6. Наличие системной команды.
    command_present = observations.get("command_present")
    if command_present is None:
        checks.append({
            "id": "command",
            "status": "UNKNOWN",
            "expected": f"команда {observations.get('required_command', '')} доступна",
            "actual": None,
            "message": "Не удалось проверить наличие системной команды",
        })
    elif command_present is True:
        checks.append({
            "id": "command",
            "status": "PASS",
            "expected": f"команда {observations.get('required_command', '')} доступна",
            "actual": observations.get("required_command", ""),
            "message": "Системная команда найдена",
        })
    else:
        checks.append({
            "id": "command",
            "status": "FAIL",
            "expected": f"команда {observations.get('required_command', '')} доступна",
            "actual": observations.get("required_command", ""),
            "message": "Системная команда не найдена",
        })

    return checks


def aggregate_conclusion(checks: list[dict]) -> str:
    """Приоритет: FAIL -> NOT_READY, затем UNKNOWN -> UNDETERMINED, иначе READY."""
    statuses = {check["status"] for check in checks}
    if "FAIL" in statuses:
        return "NOT_READY"
    if "UNKNOWN" in statuses:
        return "UNDETERMINED"
    return "READY"
