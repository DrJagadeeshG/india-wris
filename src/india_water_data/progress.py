"""Lightweight resumable-progress tracker, persisted as JSON on disk."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path


class Progress:
    def __init__(self, path: Path):
        self.path = path
        self._state: dict = {"completed": {}, "last_updated": None}
        if path.exists():
            try:
                self._state = json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                pass

    def is_done(self, key: str) -> bool:
        return key in self._state["completed"]

    def mark_done(self, key: str, records: int = 0) -> None:
        self._state["completed"][key] = {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "records": records,
        }
        self.save()

    def total_completed(self) -> int:
        return len(self._state["completed"])

    def total_records(self) -> int:
        return sum(v.get("records", 0) for v in self._state["completed"].values())

    def save(self) -> None:
        self._state["last_updated"] = datetime.now().isoformat(timespec="seconds")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self._state, indent=2), encoding="utf-8")
