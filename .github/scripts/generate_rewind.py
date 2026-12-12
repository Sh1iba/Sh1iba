"""Generate a self-contained profile card from public LeetCode data."""
import base64
from xml.sax.saxutils import escape
import qrcode
import io
import json
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from xml.etree import ElementTree

from PIL import Image, ImageOps

OUTPUT = Path(__file__).resolve().parents[1] / "assets/leetcode_rewind.svg"
QUERY = """
query Rewind {
  matchedUser(username: "zafar_ibrogimov") {
    profile { userAvatar ranking }
    languageProblemCount { languageName problemsSolved }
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
    return submissions, days, solved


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


def render(user):
    total, days, solved = stats(user)
    photo = avatar(user["profile"]["userAvatar"])
    language = max(user["languageProblemCount"], key=lambda item: item["problemsSolved"])
    longest = run = 0
    previous = None
    for day in sorted(days):
        run = run + 1 if previous and (day - previous).days == 1 else 1
        longest = max(longest, run)
        previous = day

    qr = qrcode.QRCode(box_size=1, border=4)
    qr.add_data("https://leetcode.com/rewind/2026/?source=zafar_ibrogimov")
    matrix = qr.get_matrix()
    modules = "".join(f"M{x} {y}h1v1h-1Z" for y, row in enumerate(matrix)
                      for x, filled in enumerate(row) if filled)
    now = datetime.now(timezone.utc).date()
    elapsed = min(365, max(0, (now - date(2026, 1, 1)).days))
    moonlight = "#aec3dc"
    parts = [f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"
 width="900" height="1100" viewBox="0 0 900 1100" role="img">
<title>Sh1iba — LeetCode Rewind 2026</title>
<desc>2026 UTC: {total} submissions on {len(days)} days. All time: {solved['All']} solved.</desc>
<defs>
 <radialGradient id="sky" cx="100%" cy="0%" r="118%">
  <stop stop-color="#6884aa"/><stop offset=".54" stop-color="#213152"/><stop offset="1" stop-color="#0c101d"/>
 </radialGradient>
 <pattern id="grid" width="106" height="87" patternUnits="userSpaceOnUse">
 <path d="M106 0H0V87" fill="none" stroke="#88a2c2" stroke-opacity=".14" stroke-width="2"/></pattern>
 <pattern id="crt" width="5" height="5" patternUnits="userSpaceOnUse">
 <path stroke="#000" stroke-opacity=".12" d="M0 4H5"/></pattern>
 <pattern id="blocks" width="14" height="22" patternUnits="userSpaceOnUse">
 <rect width="4" height="22" fill="#1a2948"/></pattern>
 <clipPath id="face"><circle cx="124" cy="174" r="47"/></clipPath>
 <filter id="glow" x="-30%" y="-30%" width="160%" height="160%">
 <feGaussianBlur stdDeviation="7"/></filter>
</defs>
<style>
text {{font-family:Menlo,Consolas,monospace;font-size:24px;fill:#ffffff}}
.muted {{fill:#aec3dc;font-size:21px}}
.value {{font-size:30px;font-weight:bold}}
@keyframes load {{from {{transform:scaleX(0)}} to {{transform:scaleX(1)}}}}
@media (prefers-reduced-motion:no-preference) {{.bar {{animation:load 1.6s steps(40) both}}}}
</style>
<rect width="900" height="1100" fill="url(#sky)"/>
<text x="36" y="58" style="font-size:29px"><tspan fill="#aec3dc">$</tspan> cat rewind.json</text>
<rect x="28" y="86" width="844" height="877" stroke="#9bb4d0" stroke-width="6" fill="none" filter="url(#glow)" opacity=".31"/>
<rect x="28" y="86" width="844" height="877" stroke="#88a2c2" stroke-width="3" fill="url(#grid)"/>
<circle cx="124" cy="174" r="51" fill="{moonlight}"/>
<image x="77" y="127" width="94" height="94" clip-path="url(#face)" style="image-rendering:pixelated" xlink:href="data:image/png;base64,{photo}"/>
""", label(205, 146, "SH1IBA", 5), label(205, 194, "PLAYER 1 . 2026", 2, moonlight)]
    for x, title, number in [(68, "DAYS", len(days)), (275, "SUBMITS", total)]:
        parts.append(label(x, 252, title, 2, "#aec3dc"))
        digits = label(x, 286, number, min(8, 86 // len(str(number))))
        parts.extend([f'<g filter="url(#glow)" opacity=".25">{digits}</g>', digits])
    parts.append('<text x="832" y="268" text-anchor="end" class="muted">2026 / UTC</text>')
    parts.append(label(68, 367, f"ALL TIME / {solved['All']} SOLVED", 2, moonlight))
    for i, (name, color) in enumerate(zip(("Easy", "Medium", "Hard"), ("#aec3dc", "#88a2c2", "#7792b6"))):
        y = 404 + i * 49
        count = solved[name]
        width = round(546 * count / solved["All"], 2)
        parts.append(f"""<text x="68" y="{y+19}">{name}</text>
<g transform="translate(204 {y})">
<rect class="bar" width="{width}" height="21" fill="{color}"/>
<rect width="546" height="21" fill="url(#blocks)"/></g>
<text x="832" y="{y+19}" text-anchor="end">{count}</text>""")

    cells = [
        ("Best streak '26", f"{longest}d", "041416373f1e"),
        ("Months '26", len({day.month for day in days}), "123f213f213f"),
        ("Last day '26", max(days).strftime("%m/%d"), "1e212529211e"),
        ("Global rank", user["profile"]["ranking"], "3f331e0c0c1e"),
        ("Languages", len(user["languageProblemCount"]), "1e121e121e1e"),
        ("Top language", language["languageName"], "001221211200"),
    ]
    for i, (title, value, icon) in enumerate(cells):
        x, y = 68 + i % 3 * 259, 552 + i // 3 * 124
        pixels = "".join(f"M{col} {row}h1v1h-1Z" for row, bits in enumerate(bytes.fromhex(icon))
                         for col in range(6) if bits & (32 >> col))
        size = min(30, 270 // len(str(value)))
        parts.append(f"""<g transform="translate({x} {y})">
<rect width="246" height="110" fill="#1a2948e6" stroke="#5a759b" stroke-width="2"/>
<text x="18" y="36" class="muted">{title}</text>
<path transform="translate(20 62) scale(3)" fill="{moonlight}" d="{pixels}"/>
<text x="53" y="82" class="value" style="font-size:{size}px">{escape(str(value))}</text></g>""")

    parts.append(f"""<text x="216" y="861" class="value">2026</text>
<g transform="translate(312 838)">
<rect width="182" height="22" fill="#31476c"/>
<rect class="bar" width="{182*(elapsed*100//365)/100:.2f}" height="22" fill="{moonlight}"/>
<rect width="182" height="22" fill="url(#blocks)"/></g>
<text x="510" y="861" class="value">{elapsed*100//365}%</text>
<text x="216" y="901" class="muted">Scan for your LeetCode Rewind 2026</text>
<rect x="28" y="979" width="844" height="111" stroke="#456085" fill="none" stroke-width="2"/>
<path fill="#aec3dc" d="M62 1010l14-10v20zM76 1010l14-10v20z"/>
{label(62, 1028, 26, 4, '#aec3dc')}
<text x="132" y="1024" class="value">Rewind 2026</text>
<text x="132" y="1062" class="muted">Your Top List Over the Year</text>
<text x="818" y="1045" style="fill:#aec3dc">↗</text>
<rect width="900" height="1100" fill="url(#crt)"/>
<rect x="68" y="807" width="130" height="130" fill="white" stroke="{moonlight}" stroke-width="3"/>
<path transform="translate(68 807) scale({130/len(matrix)})" shape-rendering="crispEdges" d="{modules}"/>
</svg>\n""")
    return "".join(parts)


if __name__ == "__main__":
    svg = render(fetch())
    ElementTree.fromstring(svg)
    if not OUTPUT.exists() or OUTPUT.read_bytes() != svg.encode():
        temporary = OUTPUT.with_suffix(".tmp")
        temporary.write_bytes(svg.encode())
        temporary.replace(OUTPUT)
