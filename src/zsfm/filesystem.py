"""Filesystem helpers for ZSFM."""
from __future__ import annotations

import os
import shutil
from pathlib import Path


def list_entries(directory: Path, show_hidden: bool = False) -> list[Path]:
    """Return directory entries, directories first, sorted case-insensitively."""
    entries = []
    try:
        with os.scandir(directory) as scan:
            for item in scan:
                if not show_hidden and item.name.startswith("."):
                    continue
                entries.append(Path(item.path))
    except OSError:
        return []

    def sort_key(path: Path):
        try:
            is_dir = path.is_dir()
        except OSError:
            is_dir = False
        return (not is_dir, path.name.casefold())

    return sorted(entries, key=sort_key)


def readable_size(path: Path) -> str:
    """Return a compact size label; directories are shown as <DIR>."""
    try:
        if path.is_dir():
            return "<DIR>"
        size = path.stat().st_size
    except OSError:
        return "?"
    units = ("B", "KB", "MB", "GB", "TB")
    value = float(size)
    for unit in units:
        if value < 1024 or unit == units[-1]:
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    return "?"


def copy_path(source: Path, destination: Path) -> None:
    """Copy a file or directory to a new destination."""
    if source.resolve() == destination.resolve():
        raise ValueError("Source and destination are the same.")
    if destination.exists():
        raise FileExistsError(f"Destination already exists: {destination}")
    if source.is_dir():
        shutil.copytree(source, destination)
    else:
        shutil.copy2(source, destination)


def move_path(source: Path, destination: Path) -> None:
    """Move a file or directory to a new destination."""
    if source.resolve() == destination.resolve():
        raise ValueError("Source and destination are the same.")
    if destination.exists():
        raise FileExistsError(f"Destination already exists: {destination}")
    shutil.move(str(source), str(destination))


def delete_path(target: Path) -> None:
    """Delete a file or directory. Caller must obtain confirmation first."""
    if target.is_dir() and not target.is_symlink():
        shutil.rmtree(target)
    else:
        target.unlink()


def rename_path(source: Path, new_name: str) -> Path:
    """Rename a path within its current parent directory."""
    if not new_name or new_name in {".", ".."} or "/" in new_name or "\0" in new_name:
        raise ValueError("Enter a valid name without directory separators.")
    destination = source.with_name(new_name)
    if destination.exists():
        raise FileExistsError(f"An item named {new_name!r} already exists.")
    return source.rename(destination)


def preview_text(path: Path, max_bytes: int = 12000) -> str:
    """Read a bounded text preview; do not attempt to render binary data."""
    if path.is_dir():
        return "This is a directory."
    data = path.read_bytes()[:max_bytes]
    if b"\0" in data:
        return "Binary file preview is not available."
    return data.decode("utf-8", errors="replace")
