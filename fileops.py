from __future__ import annotations

import errno
import os
import shutil
import stat
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List


@dataclass
class EntryInfo:
    path: Path
    name: str
    is_dir: bool
    size: int
    modified: str
    permissions: str


def permission_string(mode: int) -> str:
    return stat.filemode(mode)


def format_timestamp(ts: float) -> str:
    return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")


def map_os_error(exc: OSError, path: str | Path | None = None) -> str:
    target = f"\nPath: {path}" if path else ""
    err = exc.errno
    if err == errno.EACCES:
        return f"Permission denied. You do not have permission to access this file or directory.{target}"
    if err == errno.ENOENT:
        return f"File or directory not found.{target}"
    if err == errno.EEXIST:
        return f"A file or directory with that name already exists.{target}"
    if err == errno.EISDIR:
        return f"That operation expected a file but found a directory instead.{target}"
    if err == errno.ENOTDIR:
        return f"That operation expected a directory but found a file instead.{target}"
    if err == errno.ENOSPC:
        return f"Not enough disk space is available.{target}"
    if err == errno.EROFS:
        return f"This file system is read-only. Changes are not allowed.{target}"
    if err == errno.EMFILE:
        return f"Too many files are open. Close some files and try again.{target}"
    if err == errno.EINVAL:
        return f"The file name or path is invalid.{target}"
    return f"{type(exc).__name__}: {exc}{target}"


class FileOps:
    def list_directory(self, directory: str | Path) -> List[EntryInfo]:
        directory = Path(directory).expanduser().resolve()
        items: List[EntryInfo] = []
        for entry in os.scandir(directory):
            stats = entry.stat(follow_symlinks=False)
            items.append(
                EntryInfo(
                    path=Path(entry.path),
                    name=entry.name,
                    is_dir=entry.is_dir(follow_symlinks=False),
                    size=0 if entry.is_dir(follow_symlinks=False) else stats.st_size,
                    modified=format_timestamp(stats.st_mtime),
                    permissions=permission_string(stats.st_mode),
                )
            )
        items.sort(key=lambda item: (not item.is_dir, item.name.lower()))
        return items

    def read_text_file(self, path: str | Path) -> str:
        file_path = Path(path)
        if file_path.is_dir():
            raise IsADirectoryError(str(file_path))
        with open(file_path, "r", encoding="utf-8", errors="replace") as handle:
            return handle.read()

    def create_file(self, path: str | Path, content: str = "") -> None:
        file_path = Path(path)
        if file_path.exists():
            raise FileExistsError(str(file_path))
        file_path.parent.mkdir(parents=True, exist_ok=True)
        with open(file_path, "x", encoding="utf-8") as handle:
            handle.write(content)

    def update_file(self, path: str | Path, content: str) -> None:
        file_path = Path(path)
        if file_path.is_dir():
            raise IsADirectoryError(str(file_path))
        with open(file_path, "w", encoding="utf-8") as handle:
            handle.write(content)

    def delete_path(self, path: str | Path) -> None:
        target = Path(path)
        if target.is_dir():
            shutil.rmtree(target)
        else:
            target.unlink()

    def rename_path(self, src: str | Path, new_name: str) -> Path:
        source = Path(src)
        destination = source.with_name(new_name)
        os.rename(source, destination)
        return destination

    def create_directory(self, path: str | Path) -> None:
        Path(path).mkdir(parents=False, exist_ok=False)

    def copy_path(self, src: str | Path, dest_dir: str | Path) -> Path:
        source = Path(src)
        destination_dir = Path(dest_dir)
        destination_dir.mkdir(parents=True, exist_ok=True)
        destination = destination_dir / source.name
        if source.is_dir():
            shutil.copytree(source, destination)
        else:
            shutil.copy2(source, destination)
        return destination

    def move_path(self, src: str | Path, dest_dir: str | Path) -> Path:
        source = Path(src)
        destination_dir = Path(dest_dir)
        destination_dir.mkdir(parents=True, exist_ok=True)
        destination = destination_dir / source.name
        return Path(shutil.move(str(source), str(destination)))

    def get_metadata(self, path: str | Path) -> dict:
        target = Path(path)
        stats = target.stat()
        return {
            "name": target.name,
            "path": str(target.resolve()),
            "type": "Directory" if target.is_dir() else "File",
            "size": stats.st_size,
            "modified": format_timestamp(stats.st_mtime),
            "created": format_timestamp(stats.st_ctime),
            "permissions": permission_string(stats.st_mode),
            "readable": os.access(target, os.R_OK),
            "writable": os.access(target, os.W_OK),
            "executable": os.access(target, os.X_OK),
        }
