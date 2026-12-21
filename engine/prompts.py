"""Prompts are files whose sha256 is pinned in PINNED.json and re-checked before every model call (audit R5).

Changing a prompt is deliberate: edit the file, run `python3 -m engine pin-prompts`, and commit both.
A prompt that no longer matches its pin stops the run before any model is called.
"""

import json
from pathlib import Path

from .text import sha256_text

DIR = Path(__file__).with_name("prompt_text")
PIN_FILE = DIR / "PINNED.json"
NAMES = ("plan", "extract", "synthesize", "check", "experiments")


class PromptIntegrityError(RuntimeError):
    pass


def _read(name, base=DIR):
    return (base / f"{name}.md").read_text(encoding="utf-8")


def pins(base=DIR):
    return json.loads((base / "PINNED.json").read_text(encoding="utf-8"))


def load(name, base=DIR):
    """Return (text, sha256). Raises PromptIntegrityError if the file does not match its pin."""
    text = _read(name, base)
    h = sha256_text(text)
    pinned = pins(base).get(name)
    if pinned != h:
        raise PromptIntegrityError(f"prompt {name!r} does not match its pinned hash; review it and re-pin")
    return text, h


def pin_all(base=DIR):
    data = {n: sha256_text(_read(n, base)) for n in NAMES}
    (base / "PINNED.json").write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return data
