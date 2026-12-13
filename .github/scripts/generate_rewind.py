"""Generate a self-contained profile card from public LeetCode data."""
import json
from pathlib import Path
from urllib.request import Request, urlopen
from xml.etree import ElementTree


OUTPUT = Path(__file__).resolve().parents[1] / "assets/leetcode_rewind.svg"
QUERY = """
query ProfileStats {
  allQuestionsCount { difficulty count }
  matchedUser(username: "zafar_ibrogimov") {
    submitStatsGlobal { acSubmissionNum { difficulty count } }
  }
}
"""


def fetch():
    request = Request("https://leetcode.com/graphql/",
                      json.dumps({"query": QUERY}).encode(),
                      {"Content-Type": "application/json", "Referer": "https://leetcode.com/",
                       "User-Agent": "Mozilla/5.0"})
    with urlopen(request, timeout=30) as response:
        payload = json.load(response)
    if payload.get("errors"):
        raise ValueError(payload["errors"])
    return payload["data"]


# Five-bit rows, seven pixels high. Paths keep the lettering portable.
FONT = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-./_", """
0e11111f111111 1e11111e11111e 0f10101010100f 1e11111111111e
1f10101e10101f 1f10101e101010 0f10101711110f 1111111f111111
1f04040404041f 0702020212120c 11121418141211 1010101010101f
111b1515111111 11191513111111 0e11111111110e 1e11111e101010
0e11111115120d 1e11111e141211 0f10100e01011e 1f040404040404
1111111111110e 11111111110a04 11111115151b11 11110a040a1111
11110a04040404 1f01020408101f 0e11131519110e 040c040404040e
0e11010204081f 1e01010e01011e 02060a121f0202 1f10101e01011e
0e10101e11110e 1f010204080808 0e11110e11110e 0e11110f01010e
0000001f000000 00000000000606 01010204081010 0000000000001f
""".split()))


def label(x, y, value, scale, color="#e1e9f2"):
    path = []
    for char in str(value).upper():
        if char != " ":
            for row, bits in enumerate(bytes.fromhex(FONT[char])):
                for col in range(5):
                    if bits & (16 >> col):
                        path.append(f"M{x+col*scale} {y+row*scale}h{scale}v{scale}h-{scale}Z")
        x += 6 * scale
    return f'<path fill="{color}" d="{"".join(path)}"/>'


LEVELS = {"Easy": "#69dfbd", "Medium": "#ffcb68", "Hard": "#ff818b"}


def counts(rows):
    result = {row["difficulty"]: row["count"] for row in rows}
    if (any(type(n) is not int or n < 0 for n in result.values())
            or result["All"] != sum(result[level] for level in LEVELS)):
        raise ValueError("Inconsistent LeetCode counts")
    return result


def render(data):
    solved = counts(data["matchedUser"]["submitStatsGlobal"]["acSubmissionNum"])
    available = counts(data["allQuestionsCount"])
    if any(not 0 < available[k] or solved[k] > available[k] for k in LEVELS):
        raise ValueError("Invalid problem totals")
    total = solved["All"]
    parts = [f"""<svg xmlns="http://www.w3.org/2000/svg" width="840" height="340" viewBox="0 0 840 340" role="img">
<title>zafar_ibrogimov — LeetCode, all time</title>
<desc>{total} solved out of {available['All']}. Easy {solved['Easy']}, Medium {solved['Medium']}, Hard {solved['Hard']}.</desc>
<defs>
 <radialGradient id="sky" cx="100%" cy="0%" r="115%">
  <stop stop-color="#456085"/><stop offset=".54" stop-color="#213152"/><stop offset="1" stop-color="#0c101d"/>
 </radialGradient>
 <pattern id="crt" width="5" height="5" patternUnits="userSpaceOnUse">
  <path stroke="#000" stroke-opacity=".12" d="M0 4H5"/>
 </pattern>
</defs>
<style>
text {{font:26px monospace;fill:#aec3dc}}
@keyframes reveal {{from {{stroke-dashoffset: 101}} to {{stroke-dashoffset: 0}}}}
@media (prefers-reduced-motion:no-preference) {{.arc {{animation:reveal 1.2s ease-out}}}}
</style>
<rect x="2" y="2" width="836" height="336" rx="22" fill="url(#sky)" stroke="#6884aa" stroke-width="3"/>
<circle cx="168" cy="170" r="127" fill="none" stroke="#31476c" stroke-width="16"/>
"""]
    offset = 0
    for i, (name, color) in enumerate(LEVELS.items()):
        n = solved[name]
        y = 52 + i * 95
        if n:
            portion = 100 * n / total
            length = portion - min(1.2, portion / 5)
            parts.append(f'<circle class="arc" cx="168" cy="170" r="127" pathLength="100" '
                         f'transform="rotate({offset * 3.6 - 90:.3f} 168 170)" fill="none" '
                         f'stroke="{color}" stroke-width="16" stroke-dasharray="{length:.4f} 101"/>')
            offset += portion
        parts.extend([label(354, y, name, 4, color),
                      f'<text x="796" y="{y+25}" text-anchor="end">'
                      f'<tspan fill="white" font-weight="bold">{n}</tspan> / {available[name]}</text>',
                      f'<rect x="354" y="{y+46}" width="442" height="10" rx="5" fill="#456085"/>',
                      f'<rect x="354" y="{y+46}" width="{442*n/available[name]:.3f}" height="10" rx="3" fill="{color}"/>'])
    scale = min(9, 28 // len(str(total)))
    parts.extend([label(168 - (6*len(str(total))-1)*scale//2, 101, total, scale),
                  f'<text x="168" y="201" text-anchor="middle">/ {available["All"]}</text>',
                  label(116, 225, "Solved", 3, "#aec3dc"),
                  '<rect width="840" height="340" rx="22" fill="url(#crt)"/></svg>'])
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    svg = render(fetch())
    ElementTree.fromstring(svg)
    if not OUTPUT.exists() or OUTPUT.read_bytes() != svg.encode():
        temporary = OUTPUT.with_suffix(".tmp")
        temporary.write_bytes(svg.encode())
        temporary.replace(OUTPUT)
