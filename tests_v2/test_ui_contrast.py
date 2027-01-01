"""Text colours in the 2.0 design tokens meet WCAG AA contrast (4.5:1 for normal text) on the backgrounds they
are used on. Reads web_v2/src/styles.css directly, so a token change that breaks contrast fails here.
Run: python3 -m unittest tests_v2.test_ui_contrast -v"""

import re
import unittest
from pathlib import Path

CSS = Path(__file__).resolve().parents[1] / "web_v2" / "src" / "styles.css"

# (text token or hex, background token or hex): every pairing the stylesheet uses for text.
PAIRS = [
    ("ink", "bg"), ("ink-2", "bg"), ("ink-2", "surface"), ("muted", "bg"), ("muted", "surface"), ("muted", "surface-2"),
    ("subtle", "bg"), ("subtle", "surface"), ("subtle", "surface-2"), ("subtle", "accent-soft"),
    ("accent", "bg"), ("accent-ink", "accent-soft"), ("danger", "bg"), ("warn-ink", "warn-soft"),
    ("verified", "verified-bg"), ("interp", "interp-bg"), ("hypo", "hypo-bg"), ("unknown", "unknown-bg"),
    ("#ffffff", "accent"), ("#e9eaf0", "ink"), ("#5f3e00", "warn-soft"), ("#7a1a12", "danger-soft"),
]


def luminance(hex_colour):
    c = [int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    hi, lo = sorted([luminance(a), luminance(b)], reverse=True)
    return (hi + 0.05) / (lo + 0.05)


class TestContrast(unittest.TestCase):
    def test_text_tokens_meet_aa(self):
        tokens = dict(re.findall(r"--([\w-]+):\s*(#[0-9a-fA-F]{6})", CSS.read_text()))
        resolve = lambda x: x if x.startswith("#") else tokens[x]
        for fg, bg in PAIRS:
            ratio = contrast(resolve(fg), resolve(bg))
            self.assertGreaterEqual(ratio, 4.5, f"{fg} on {bg}: {ratio:.2f}:1")


if __name__ == "__main__":
    unittest.main()
