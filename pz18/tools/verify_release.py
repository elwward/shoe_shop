#!/usr/bin/env python3
"""Проверка внешнего SHA-256 и содержимого поставки по MANIFEST.json."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys
import zipfile


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_manifest(data: bytes) -> list[dict]:
    manifest = json.loads(data.decode("utf-8"))
    if not isinstance(manifest, dict) or not isinstance(manifest.get("files"), list):
        raise ValueError("Неверная структура MANIFEST.json")
    paths = []
    for entry in manifest["files"]:
        if not isinstance(entry, dict) or not isinstance(entry.get("path"), str):
            raise ValueError("Некорректный элемент перечня файлов")
        rel = PurePosixPath(entry["path"])
        if rel.is_absolute() or ".." in rel.parts or str(rel) == ".":
            raise ValueError(f"Опасный относительный путь: {rel}")
        if not isinstance(entry.get("size"), int) or entry["size"] < 0:
            raise ValueError(f"Неверный размер: {rel}")
        if not isinstance(entry.get("sha256"), str) or not re.fullmatch(r"[0-9a-f]{64}", entry["sha256"]):
            raise ValueError(f"Неверная SHA-256: {rel}")
        paths.append(entry["path"])
    if len(set(paths)) != len(paths):
        raise ValueError("Дублирующиеся файлы в MANIFEST.json")
    return manifest["files"]


def check_archive(archive_path: Path, checksum_path: Path) -> None:
    expected_line = checksum_path.read_text(encoding="utf-8").strip().split()
    if len(expected_line) != 2 or expected_line[1] != archive_path.name or not re.fullmatch(r"[0-9a-f]{64}", expected_line[0]):
        raise ValueError("Неверное содержимое файла .sha256")
    actual_sum = digest(archive_path.read_bytes())
    if actual_sum != expected_line[0]:
        raise ValueError(f"Контрольная сумма ZIP не совпадает: {actual_sum} != {expected_line[0]}")
    with zipfile.ZipFile(archive_path) as z:
        if z.testzip() is not None:
            raise ValueError("Ошибка CRC одного из файлов ZIP")
        names = z.namelist()
        if len(names) != len(set(names)):
            raise ValueError("Дублирующиеся имена файлов в ZIP")
        for n in names:
            p = PurePosixPath(n)
            if p.is_absolute() or ".." in p.parts or "\\" in n or len(p.parts) < 2:
                raise ValueError(f"Недопустимое имя внутри архива: {n}")
        root = PurePosixPath(names[0]).parts[0]
        if any(PurePosixPath(n).parts[0] != root for n in names):
            raise ValueError("Файлы архива находятся в разных корнях")
        manifest_path = f"{root}/MANIFEST.json"
        if manifest_path not in names:
            raise ValueError("MANIFEST.json отсутствует")
        entries = load_manifest(z.read(manifest_path))
        expected_names = {f"{root}/{e['path']}" for e in entries} | {manifest_path}
        if set(names) != expected_names:
            raise ValueError("Состав ZIP не совпадает с перечнем MANIFEST.json")
        for e in entries:
            data = z.read(f"{root}/{e['path']}")
            if len(data) != e["size"] or digest(data) != e["sha256"]:
                raise ValueError(f"Повреждён или подменён файл: {e['path']}")
    print(f"VERIFY_OK archive={archive_path.name} files={len(entries)} sha256={actual_sum}")


def check_directory(directory: Path) -> None:
    entries = load_manifest((directory / "MANIFEST.json").read_bytes())
    for e in entries:
        path = directory.joinpath(*PurePosixPath(e["path"]).parts)
        if not path.is_file() or path.is_symlink():
            raise ValueError(f"Файл отсутствует или заменён ссылкой: {e['path']}")
        data = path.read_bytes()
        if len(data) != e["size"] or digest(data) != e["sha256"]:
            raise ValueError(f"Данные файла изменились: {e['path']}")
    print(f"VERIFY_OK directory={directory} files={len(entries)}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Верификация SHA-256 и MANIFEST.json поставки")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--archive", type=Path)
    mode.add_argument("--directory", type=Path)
    parser.add_argument("--checksum", type=Path, help="Обязателен вместе с --archive")
    args = parser.parse_args()
    try:
        if args.archive:
            if not args.checksum:
                parser.error("--archive требует --checksum")
            check_archive(args.archive, args.checksum)
        else:
            check_directory(args.directory)
        return 0
    except (ValueError, OSError, zipfile.BadZipFile, KeyError, json.JSONDecodeError) as error:
        print(f"VERIFY_FAIL: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
