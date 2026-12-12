"""Reflow the existing quote feed into a standalone, scalable SVG."""
from pathlib import Path
from textwrap import wrap
from urllib.request import urlopen
from xml.etree import ElementTree as ET

URL = "https://quotes-github-readme.vercel.app/api?type=horizontal&theme=dark"
OUTPUT = Path(__file__).resolve().parents[1] / "assets/dev_quote.svg"


def render(data):
    source = ET.fromstring(data)
    lines = wrap(source.findtext(".//{*}h3", ""), 49)
    credit = wrap(source.findtext(".//{*}p", ""), 49)
    if not lines or not credit:
        raise ValueError("Incomplete quote")
    height = 52 + 25 * (len(lines) + len(credit))
    svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", width="600",
                     height=str(height), viewBox=f"0 0 600 {height}",
                     style="font:17px monospace")
    ET.SubElement(svg, "rect", width="100%", height="100%", rx="10", fill="#151515")
    ET.SubElement(svg, "text", x="12", y="38", fill="#79ff97", style="font-size:28px").text = "“"
    for i, line in enumerate(lines):
        ET.SubElement(svg, "text", x="36", y=str(37 + i*25), fill="#bcbcbc").text = line
    for i, line in enumerate(credit):
        y = 50 + (len(lines) + i) * 25
        ET.SubElement(svg, "text", {"text-anchor": "end"}, x="572", y=str(y), fill="white").text = line
    ET.indent(svg)
    return ET.tostring(svg, encoding="unicode") + "\n"


if __name__ == "__main__":
    with urlopen(URL, timeout=20) as response:
        svg = render(response.read(256_000))
    ET.fromstring(svg)
    OUTPUT.write_text(svg, encoding="utf-8")
