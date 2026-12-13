"""Change only the README image URLs whose SVG contents changed."""
import hashlib
import re
from pathlib import Path

root = Path(__file__).resolve().parents[2]
readme = root / "README.md"
text = readme.read_text(encoding="utf-8")
for name in ("leetcode_rewind", "dev_quote"):
    path = f".github/assets/{name}.svg"
    version = hashlib.sha256((root / path).read_bytes()).hexdigest()[:12]
    text, matches = re.subn(
        rf'src="{re.escape(path)}(?:\?v=[0-9a-f]+)?"',
        f'src="{path}?v={version}"', text,
    )
    if matches != 1:
        raise ValueError(f"Expected one README image for {path}")
readme.write_text(text, encoding="utf-8")
