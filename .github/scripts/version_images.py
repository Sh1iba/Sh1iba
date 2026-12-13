"""Use new image URLs when the SVGs change, including after GitHub redirects."""
import hashlib
import re
from pathlib import Path

root = Path(__file__).resolve().parents[2]
readme = root / "README.md"
text = readme.read_text(encoding="utf-8")
for name in ("leetcode_rewind", "dev_quote"):
    source = root / ".github/assets" / f"{name}.svg"
    data = source.read_bytes()
    version = hashlib.sha256(data).hexdigest()[:12]
    path = f".github/assets/{name}"
    text, matches = re.subn(
        rf'src="{re.escape(path)}(?:-[0-9a-f]{{12}})?\.svg(?:\?v=[0-9a-f]+)?"',
        f'src="{path}-{version}.svg"', text,
    )
    if matches != 1:
        raise ValueError(f"Expected one README image for {path}")
    target = source.with_name(f"{name}-{version}.svg")
    target.write_bytes(data)
    for old in source.parent.glob(f"{name}-*.svg"):
        if old != target and re.fullmatch(rf"{name}-[0-9a-f]{{12}}\.svg", old.name):
            old.unlink()
readme.write_text(text, encoding="utf-8")
