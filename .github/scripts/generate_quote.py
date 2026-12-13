"""Reflow the existing quote feed into a standalone, scalable SVG."""
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
from textwrap import wrap
from urllib.request import urlopen
from xml.etree import ElementTree as ET

URL = "https://quotes-github-readme.vercel.app/api?type=horizontal&theme=dark"
OUTPUT = Path(__file__).resolve().parents[1] / "assets/dev_quote.svg"


def parse(data):
    source = ET.fromstring(data)
    lines = wrap(source.findtext(".//{*}h3", ""), 49)
    credit = wrap(source.findtext(".//{*}p", ""), 49)
    if not lines or not credit:
        raise ValueError("Incomplete quote")
    return lines, credit


def render(lines, credit, day):
    height = 52 + 25 * (len(lines) + len(credit))
    svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", width="600",
                     height=str(height), viewBox=f"0 0 600 {height}",
                     style="font:17px monospace")
    svg.set("data-day", day)
    ET.SubElement(svg, "rect", width="100%", height="100%", rx="10", fill="#151515")
    ET.SubElement(svg, "text", x="12", y="38", fill="#79ff97", style="font-size:28px").text = "“"
    for i, line in enumerate(lines):
        ET.SubElement(svg, "text", x="36", y=str(37 + i*25), fill="#bcbcbc").text = line
    for i, line in enumerate(credit):
        y = 50 + (len(lines) + i) * 25
        ET.SubElement(svg, "text", {"text-anchor": "end"}, x="572", y=str(y), fill="white").text = line
    ET.indent(svg)
    return ET.tostring(svg, encoding="unicode") + "\n"


def refresh(day):
    current = ET.parse(OUTPUT).getroot() if OUTPUT.exists() else None
    if current is not None and current.get("data-day") == day:
        return
    old = [] if current is None else [
        node.text for node in current.findall("{*}text") if node.get("x") == "36"
    ]
    for attempt in range(3):
        with urlopen(f"{URL}&day={day}&try={attempt}", timeout=15) as response:
            lines, credit = parse(response.read(256_000))
        if lines != old:
            svg = render(lines, credit, day)
            ET.fromstring(svg)
            OUTPUT.write_text(svg, encoding="utf-8")
            return
    raise ValueError("Quote feed repeated yesterday's quote")


if __name__ == "__main__":
    refresh(datetime.now(ZoneInfo("Europe/Moscow")).date().isoformat())
