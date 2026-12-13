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


LEVELS = {"Easy": "#8edbc8", "Medium": "#edc891", "Hard": "#e9a1ae"}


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
 <radialGradient id="sky" cx="92%" cy="0%" r="110%">
  <stop stop-color="#293e60"/><stop offset=".6" stop-color="#17253d"/><stop offset="1" stop-color="#101a2d"/>
 </radialGradient>
 <linearGradient id="edge" x2="1" y2="1">
  <stop stop-color="#536888"/><stop offset="1" stop-color="#293953"/>
 </linearGradient>
</defs>
<style>
text {{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif;fill:#f4f7fc;font-variant-numeric:tabular-nums}}
.secondary {{fill:#afc0d8;font-size:26px}}
@keyframes reveal {{from {{opacity:0}} to {{opacity:1}}}}
@media (prefers-reduced-motion:no-preference) {{.progress {{animation:reveal 1s ease-out}}}}
</style>
<rect x="1" y="1" width="838" height="338" rx="36" fill="url(#sky)" stroke="url(#edge)" stroke-width="2"/>
<g text-anchor="middle">
 <text x="179" y="167" font-size="{min(76, 300//len(str(total)))}" font-weight="600">{total}</text>
 <text x="179" y="214" class="secondary">Solved</text>
</g>
<path d="M367 125H788M367 215H788" stroke="#afc0d8" stroke-opacity=".16" stroke-width="1.5"/>"""]
    # One third per difficulty. Each brighter segment shows solved / available.
    for i, (name, color) in enumerate(LEVELS.items()):
        y = 80 + i * 90
        n = solved[name]
        length = 110 * n / available[name]
        arc = (f'<circle cx="179" cy="170" r="123" pathLength="360" '
               f'transform="rotate({-85 + i*120} 179 170)" fill="none" '
               f'stroke="{color}" stroke-width="14" stroke-linecap="round"')
        parts.append(f'{arc} stroke-opacity=".57" stroke-dasharray="110 360"/>')
        if n:
            parts.append(f'{arc} class="progress" stroke-dasharray="{length:.4f} 360"/>')
        parts.append(f"""<g transform="translate(0 {y})">
 <circle cx="376" r="8" fill="{color}"/>
 <text x="410" y="10" font-size="30" font-weight="500">{name}</text>
 <text x="682" y="11" text-anchor="end" font-size="32" font-weight="600">{n}</text>
 <text x="695" y="9" class="secondary">/</text>
 <text x="789" y="9" text-anchor="end" class="secondary">{available[name]}</text>
</g>""")
    return "\n".join(parts + ["</svg>", ""])


if __name__ == "__main__":
    svg = render(fetch())
    ElementTree.fromstring(svg)
    if not OUTPUT.exists() or OUTPUT.read_bytes() != svg.encode():
        temporary = OUTPUT.with_suffix(".tmp")
        temporary.write_bytes(svg.encode())
        temporary.replace(OUTPUT)
