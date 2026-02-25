#!/usr/bin/env python3
"""Disk Overview: quick CLI utility to inspect disk usage by directory.

Usage examples:
  python3 disk_overview.py
  python3 disk_overview.py /home/user --depth 2 --top 15
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
from typing import List, Tuple


def human_size(num_bytes: int) -> str:
    units = ["B", "KB", "MB", "GB", "TB", "PB"]
    size = float(num_bytes)
    for unit in units:
        if size < 1024.0 or unit == units[-1]:
            return f"{size:,.1f} {unit}"
        size /= 1024.0
    return f"{num_bytes} B"


def safe_scandir(path: Path):
    try:
        with os.scandir(path) as entries:
            for entry in entries:
                yield entry
    except (PermissionError, FileNotFoundError, NotADirectoryError):
        return


def directory_size(path: Path, max_depth: int) -> int:
    """Return directory size in bytes up to max_depth recursion."""
    if max_depth < 0:
        return 0

    total = 0
    for entry in safe_scandir(path):
        try:
            if entry.is_file(follow_symlinks=False):
                total += entry.stat(follow_symlinks=False).st_size
            elif entry.is_dir(follow_symlinks=False) and max_depth > 0:
                total += directory_size(Path(entry.path), max_depth - 1)
        except (PermissionError, FileNotFoundError, OSError):
            continue
    return total


def collect_sizes(root: Path, depth: int) -> List[Tuple[Path, int]]:
    """Collect direct child directory sizes from root."""
    items: List[Tuple[Path, int]] = []
    for entry in safe_scandir(root):
        if not entry.is_dir(follow_symlinks=False):
            continue
        folder = Path(entry.path)
        size = directory_size(folder, depth)
        items.append((folder, size))
    items.sort(key=lambda x: x[1], reverse=True)
    return items


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Show the largest directories in a path (fast, no external deps)."
    )
    parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Root path to scan (default: current directory)",
    )
    parser.add_argument(
        "--depth",
        type=int,
        default=2,
        help="Recursion depth inside each direct child directory (default: 2)",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=10,
        help="How many largest directories to show (default: 10)",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = Path(args.path).expanduser().resolve()

    if not root.exists() or not root.is_dir():
        print(f"Error: path is not a directory: {root}")
        return 2

    if args.depth < 0 or args.top <= 0:
        print("Error: --depth must be >= 0 and --top must be > 0")
        return 2

    print(f"Scanning: {root}")
    print(f"Depth: {args.depth} | Top: {args.top}\n")

    items = collect_sizes(root, args.depth)
    if not items:
        print("No subdirectories found or no accessible entries.")
        return 0

    shown = items[: args.top]
    width = max(len(str(path.name)) for path, _ in shown)

    total_shown = 0
    for idx, (folder, size) in enumerate(shown, start=1):
        total_shown += size
        print(f"{idx:>2}. {folder.name:<{width}}  {human_size(size):>10}  ({folder})")

    print("\nTotal (shown):", human_size(total_shown))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
