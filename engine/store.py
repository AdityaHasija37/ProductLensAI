"""Run persistence. FileStore is used locally and in tests; the hosted version implements the same
interface on Postgres. Every write is atomic (write to a temp file, then rename)."""

import json
import os
import tempfile
from pathlib import Path

from .text import canonical


class StoreError(RuntimeError):
    pass


class FileStore:
    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def _dir(self, run_id):
        if not run_id or "/" in run_id or ".." in run_id:
            raise StoreError("bad run id")
        return self.root / run_id

    def _write(self, path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tmp-")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False))
        os.replace(tmp, path)

    def create(self, run_id, state):
        d = self._dir(run_id)
        if d.exists():
            raise StoreError("run exists")
        self._write(d / "state.json", state)

    def load_state(self, run_id):
        p = self._dir(run_id) / "state.json"
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except FileNotFoundError:
            raise StoreError(f"no run {run_id}")
        except json.JSONDecodeError:
            raise StoreError(f"run {run_id} state is corrupt")  # never silently start fresh

    def save_state(self, run_id, state):
        self._write(self._dir(run_id) / "state.json", state)

    def has_step(self, run_id, step):
        return (self._dir(run_id) / "steps" / f"{step}.json").exists()

    def save_step(self, run_id, step, data):
        self._write(self._dir(run_id) / "steps" / f"{step}.json", data)

    def load_step(self, run_id, step):
        p = self._dir(run_id) / "steps" / f"{step}.json"
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None

    def save_export(self, run_id, name, text):
        p = self._dir(run_id) / "export" / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p

    def step_fingerprint(self, run_id, step):
        data = self.load_step(run_id, step)
        return None if data is None else canonical(data)
