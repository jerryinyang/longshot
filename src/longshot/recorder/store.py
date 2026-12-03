"""Append-only zstd JSONL storage with hourly rotation and a free-disk guard.

Layout: {root}/{stream}/YYYY-MM-DD/HH.jsonl.zst
Every write() call appends one *complete* zstd frame, so a crash can never corrupt earlier data and
concatenated frames decode as a single stream (`zstd -dc`, or `read_stream` below).
"""
from __future__ import annotations

import io
import json
import os
import shutil
import threading
import time

import zstandard as zstd


class DiskGuard:
    """Refuse writes when the filesystem holding `root` has less than `min_free_gb` free."""

    def __init__(self, root: str, min_free_gb: float):
        self.root, self.min_free = root, min_free_gb * 1e9
        self._t, self._ok = 0.0, True

    def ok(self) -> bool:
        if time.time() - self._t > 60:
            self._ok = shutil.disk_usage(self.root).free >= self.min_free
            self._t = time.time()
        return self._ok


class Stream:
    def __init__(self, root: str, name: str, guard: DiskGuard | None = None, level: int = 10):
        self.dir = os.path.join(root, name)
        self.name, self.guard = name, guard
        self._c = zstd.ZstdCompressor(level=level)
        self._lock = threading.Lock()
        self.bytes_written = 0
        self.rows_written = 0
        self.dropped = 0

    def path_for(self, ts: float) -> str:
        g = time.gmtime(ts)
        return os.path.join(self.dir, time.strftime("%Y-%m-%d", g), time.strftime("%H", g) + ".jsonl.zst")

    def hour_key(self, ts: float) -> str:
        return time.strftime("%Y-%m-%dT%H", time.gmtime(ts))

    def write(self, rows: list[dict], ts: float | None = None) -> int:
        if not rows:
            return 0
        if self.guard is not None and not self.guard.ok():
            self.dropped += len(rows)
            return 0
        ts = ts or time.time()
        path = self.path_for(ts)
        raw = "".join(json.dumps(r, separators=(",", ":")) + "\n" for r in rows).encode()
        frame = self._c.compress(raw)
        with self._lock:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "ab") as f:
                f.write(frame)
        self.bytes_written += len(frame)
        self.rows_written += len(rows)
        return len(rows)


def read_stream(path: str):
    """Yield dict rows from one .jsonl.zst file (multi-frame safe; tolerates a truncated tail frame)."""
    d = zstd.ZstdDecompressor()
    with open(path, "rb") as f:
        reader = io.TextIOWrapper(d.stream_reader(f, read_across_frames=True), encoding="utf-8")
        try:
            for line in reader:
                if line.strip():
                    yield json.loads(line)
        except (zstd.ZstdError, json.JSONDecodeError):
            return
