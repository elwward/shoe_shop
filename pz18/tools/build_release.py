#!/usr/bin/env python3
"""Учебная сборка платформенно-нейтрального ZIP-релиза; Python >= 3.10."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
VERSION_RE = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$")
IGNORE_DIRS = {".git", ".venv", "venv", "__pycache__", ".pytest_cache", "dist", "build", "reports", "results"}
IGNORE_SUFFIXES = {".pyc", ".pyo", ".log", ".tmp"}
FORBIDDEN_NAMES = {".env", ".env.local", "id_rsa", "credentials.json", "secrets.json", "token.json"}


def sha256_bytes(contents: bytes) -> str:
    return hashlib.sha256(contents).hexdigest()


def check_manifest_source(path: Path, base: Path) -> None:
    """Не допускает выход за корень проекта, ссылок и заведомо лишних файлов."""
    try:
        relative = path.relative_to(base)
    except ValueError as exc:
        raise ValueError(f"Путь вне проекта: {path}") from exc
    if any(p.is_symlink() for p in (path, *path.parents) if p == base or base in p.parents):
        raise ValueError(f"Символические ссылки в поставке запрещены: {relative}")
    if any(part in IGNORE_DIRS for part in relative.parts):
        raise ValueError(f"Служебный каталог в поставке: {relative}")
    if path.name.lower() in FORBIDDEN_NAMES or path.name.lower().endswith((".pem", ".key")):
        raise ValueError(f"Потенциально конфиденциальный файл: {relative}")
    if path.suffix.lower() in IGNORE_SUFFIXES:
        raise ValueError(f"В поставке не должно быть временных файлов: {relative}")


def collect_files(project: Path, includes: list[str]) -> list[Path]:
    """ЗАДАНИЕ 1: обойти include и получить упорядоченный список файлов.

    Нельзя брать абсолютные пути, файлы за пределами проекта, секреты,
    каталоги dist/reports/.git/.venv и служебные *.pyc.
    Для проверки каждого файла доступна функция check_manifest_source().
    """
    found: list[Path] = []
    for pattern in includes:
        target = project / pattern
        if not target.exists():
            raise ValueError(f"В include указан несуществующий путь: {pattern}")
        if target.is_file():
            check_manifest_source(target, project)
            found.append(target)
        elif target.is_dir():
            for path in sorted(target.rglob("*")):
                if path.is_file():
                    rel_posix = path.relative_to(project).as_posix()
                    # Явная защита от служебных каталогов и *.pyc на любой ОС.
                    if "__pycache__" in rel_posix.split("/"):
                        continue
                    if path.suffix.lower() in IGNORE_SUFFIXES:
                        continue
                    check_manifest_source(path, project)
                    found.append(path)
    # Убираем дубликаты и сортируем по относительному пути POSIX для повторяемости.
    unique = {p.relative_to(project).as_posix(): p for p in found}
    return [unique[k] for k in sorted(unique)]


def build_manifest(project: Path, files: list[Path], meta: dict) -> dict:
    """ЗАДАНИЕ 2: сформировать MANIFEST.json.

    Структура: schema, product, version, entry_point, files.
    Каждый элемент files: path (POSIX, относительно project), size, sha256.
    Для хеша используйте sha256_bytes(data).
    """
    file_entries = []
    for path in files:
        data = path.read_bytes()
        rel = path.relative_to(project).as_posix()
        file_entries.append({
            "path": rel,
            "size": len(data),
            "sha256": sha256_bytes(data),
        })
    return {
        "schema": "manifest-1.0",
        "product": meta.get("product", ""),
        "version": meta.get("version", ""),
        "entry_point": meta.get("entry_point", ""),
        "files": file_entries,
    }


def write_zip(project: Path, output: Path, files: list[Path], manifest: dict, folder: str) -> None:
    """ЗАДАНИЕ 3: создать ZIP-поставку.

    Все файлы лежат в корне folder/ внутри ZIP.
    Добавьте MANIFEST.json и используйте zipfile.ZipFile.
    Для повторяемой сборки отсортируйте имена и зафиксируйте ZipInfo.date_time.
    """
    # Фиксированная дата для повторяемой сборки (Year, Month, Day, Hour, Min, Sec).
    FIXED_DATE = (2026, 12, 11, 12, 0, 0)
    manifest_bytes = json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8")
    manifest_rel = f"{folder}/MANIFEST.json"

    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as zf:
        # Добавляем файлы продукта в папку folder/.
        for path in files:
            rel = path.relative_to(project).as_posix()
            arcname = f"{folder}/{rel}"
            data = path.read_bytes()
            info = zipfile.ZipInfo(arcname, date_time=FIXED_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, data)
        # Добавляем MANIFEST.json в корень папки.
        info = zipfile.ZipInfo(manifest_rel, date_time=FIXED_DATE)
        info.compress_type = zipfile.ZIP_DEFLATED
        zf.writestr(info, manifest_bytes)


def run_gate(project: Path) -> None:
    """Автоматический запрет выпуска, если модульные тесты не пройдены."""
    if not (project / "tests").is_dir():
        raise ValueError("Не найден каталог tests: обязательная проверка не выполнена")
    result = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
                            cwd=project, text=True, capture_output=True, check=False)
    DIST.mkdir(exist_ok=True)
    (DIST / "test_gate.log").write_text(
        f"command: {sys.executable} -m unittest discover -s tests -v\n"
        f"exit_code: {result.returncode}\n\n{result.stdout}\n{result.stderr}", encoding="utf-8"
    )
    if result.returncode != 0:
        raise RuntimeError("ОБРАТИТЕ ВНИМАНИЕ: тесты не пройдены. Выпуск заблокирован; см. dist/test_gate.log")


def main() -> int:
    try:
        meta = json.loads((ROOT / "release.json").read_text(encoding="utf-8"))
        if not isinstance(meta, dict):
            raise ValueError("release.json должен содержать объект")
        for key in ("product", "slug", "version", "entry_point", "include"):
            if key not in meta:
                raise ValueError(f"Отсутствует обязательный параметр {key} в release.json")
        if not VERSION_RE.fullmatch(meta["version"]):
            raise ValueError("Некорректный SemVer в release.json")
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", meta["slug"]):
            raise ValueError("slug должен содержать строчные латинские буквы/цифры/дефисы")
        if not isinstance(meta["include"], list) or not meta["include"]:
            raise ValueError("include должен быть непустым списком")
        folder = f"{meta['slug']}-{meta['version']}"
        DIST.mkdir(exist_ok=True)
        archive_path = DIST / f"{folder}.zip"
        checksum_path = DIST / f"{folder}.zip.sha256"
        # Иначе при провале тестов рядом может остаться старый архив с тем же названием.
        archive_path.unlink(missing_ok=True)
        checksum_path.unlink(missing_ok=True)
        run_gate(ROOT)
        files = collect_files(ROOT, meta["include"])
        if meta["entry_point"] not in {p.relative_to(ROOT).as_posix() for p in files}:
            raise ValueError("Точка входа из release.json не включена в поставку")
        manifest = build_manifest(ROOT, files, meta)
        write_zip(ROOT, archive_path, files, manifest, folder)
        checksum = sha256_bytes(archive_path.read_bytes())
        checksum_path.write_text(f"{checksum}  {archive_path.name}\n", encoding="utf-8")
        print(f"RELEASE_OK version={meta['version']} files={len(files)}")
        print(f"ZIP: {archive_path}\nSHA-256: {checksum}\nCHECKSUM FILE: {checksum_path}")
        return 0
    except (OSError, ValueError, TypeError, RuntimeError, json.JSONDecodeError) as exc:
        print(f"RELEASE_BLOCKED: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
