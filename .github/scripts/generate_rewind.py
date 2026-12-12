"""Generate a self-contained profile card from public LeetCode data."""
import base64
import io
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from xml.etree import ElementTree

from PIL import Image, ImageOps

OUTPUT = Path(__file__).resolve().parents[1] / "assets/leetcode_rewind.svg"
QUERY = """
query Rewind {
  matchedUser(username: "zafar_ibrogimov") {
    profile { userAvatar }
    userCalendar(year: 2026) { submissionCalendar }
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
    return payload["data"]["matchedUser"]


def stats(user):
    calendar = json.loads(user["userCalendar"]["submissionCalendar"])
    days = set()
    submissions = 0
    for timestamp, count in calendar.items():
        day = datetime.fromtimestamp(int(timestamp), timezone.utc).date()
        if type(count) is not int or count < 0:
            raise ValueError("Invalid calendar")
        if day.year == 2026 and count:
            days.add(day)
            submissions += count
    solved = {row["difficulty"]: row["count"]
              for row in user["submitStatsGlobal"]["acSubmissionNum"]}
    if (any(type(n) is not int or n < 0 for n in solved.values())
            or solved["All"] != sum(solved[k] for k in ("Easy", "Medium", "Hard"))
            or not days or not solved["All"]):
        raise ValueError("Incomplete statistics for this profile")
    return submissions, len(days), solved


def avatar(url):
    if not url.startswith("https://assets.leetcode.com/"):
        raise ValueError("Unexpected avatar host")
    with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://leetcode.com/"}), timeout=30) as response:
        photo = Image.open(io.BytesIO(response.read(5_000_000)))
        thumbnail = ImageOps.fit(photo.convert("RGB"), (64, 64))
    buffer = io.BytesIO()
    thumbnail.save(buffer, "PNG")
    return base64.b64encode(buffer.getvalue()).decode()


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


def label(x, y, value, scale, color="#ddfaff"):
    path = []
    for char in str(value).upper():
        if char != " ":
            for row, bits in enumerate(bytes.fromhex(FONT[char])):
                for col in range(5):
                    if bits & (16 >> col):
                        path.append(f"M{x+col*scale} {y+row*scale}h{scale}v{scale}h-{scale}Z")
        x += 6 * scale
    return f'<path fill="{color}" d="{"".join(path)}"/>'


def render(user):
    total, days, solved = stats(user)
    photo = avatar(user["profile"]["userAvatar"])
    cyan, mint, blue = "#59e5ff", "#61ffc0", "#91baff"
    parts = [f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"
 width="900" height="424" viewBox="0 0 900 424" role="img">
<title>LeetCode Rewind 2026 — zafar_ibrogimov</title>
<desc>2026 UTC: {total} submissions on {days} days. All time: {solved['All']} solved,
{solved['Easy']} easy, {solved['Medium']} medium, {solved['Hard']} hard.</desc>
<defs>
 <radialGradient id="screen"><stop stop-color="#103361"/><stop offset="1" stop-color="#06132c"/></radialGradient>
 <pattern id="crt" width="4" height="4" patternUnits="userSpaceOnUse">
 <path stroke="#030a20" stroke-opacity=".24" d="M0 3.5H4"/></pattern>
 <pattern id="blocks" width="14" height="22" patternUnits="userSpaceOnUse">
 <rect width="3" height="22" fill="#091e40"/></pattern>
</defs>
<style>
@keyframes load {{from {{transform:scaleX(0)}} to {{transform:scaleX(1)}}}}
@media (prefers-reduced-motion:no-preference) {{.bar {{animation:load 1.6s steps(30) both}}}}
</style>
<rect width="900" height="424" rx="22" fill="#12396c"/>
<rect x="6" y="6" width="888" height="412" rx="18" fill="url(#screen)" stroke="#4789cf" stroke-width="2"/>
<path fill="{cyan}" d="M36 58l22-18v36zM58 58l22-18v36z"/>
<path stroke="#2b5b89" stroke-width="2" d="M36 110H864M366 136V388"/>
<rect x="784" y="22" width="76" height="76" fill="#102950" stroke="{cyan}" stroke-width="2"/>
<image x="790" y="28" width="64" height="64" xlink:href="data:image/png;base64,{photo}"/>
""", label(98, 42, "LeetCode Rewind", 4, cyan), label(474, 42, 2026, 4, mint),
        label(582, 51, "zafar_ibrogimov", 2),
        label(40, 140, "2026 / UTC", 3, cyan),
        label(40, 191, total, 7), label(40, 257, "Submissions", 3, blue),
        label(40, 306, days, 5, mint), label(40, 361, "Active days", 3, blue),
        label(400, 140, "All time", 3, cyan),
        label(400, 188, f"{solved['All']} solved", 4)]
    for i, (name, color) in enumerate(zip(("Easy", "Medium", "Hard"), (mint, cyan, "#ad9dff"))):
        y = 247 + i * 55
        count = solved[name]
        width = round(280 * count / solved["All"], 2)
        parts.extend([label(400, y, name, 3, color),
                      label(866 - len(str(count))*18, y, count, 3),
                      f"""<g transform="translate(532 {y})">
<rect width="280" height="22" fill="#224672"/>
<rect class="bar" width="{width}" height="22" fill="{color}"/>
<rect width="280" height="22" fill="url(#blocks)"/></g>"""])
    parts.append('<rect width="900" height="424" rx="22" fill="url(#crt)"/></svg>\n')
    return "".join(parts)


if __name__ == "__main__":
    svg = render(fetch())
    ElementTree.fromstring(svg)
    if not OUTPUT.exists() or OUTPUT.read_bytes() != svg.encode():
        temporary = OUTPUT.with_suffix(".tmp")
        temporary.write_bytes(svg.encode())
        temporary.replace(OUTPUT)
