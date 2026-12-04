"""Build assets/stats-card.svg from public GitHub data (standard library only)."""
import base64, collections, datetime, html, json, os, re, urllib.request

USER = "vishu-verma1"
TOKEN = os.environ.get("GITHUB_TOKEN")


def get(url, headers=None):
    req = urllib.request.Request(url, headers={"User-Agent": "stats-card", **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as res:
        return res.read().decode()


def api(path):
    auth = {"Authorization": f"Bearer {TOKEN}"} if TOKEN else {}
    return json.loads(get(f"https://api.github.com/{path}", auth))


def contributions(year):
    page = get(f"https://github.com/users/{USER}/contributions?from={year}-01-01&to={year}-12-31",
               {"X-Requested-With": "XMLHttpRequest"})
    match = re.search(r"([\d,]+)\s+contributions?\s+in", page)
    if not match:  # fail the run instead of publishing a wrong number
        raise SystemExit(f"Could not read contributions for {year}")
    return int(match.group(1).replace(",", ""))


user = api(f"users/{USER}")
repos, page = [], 1
while True:
    batch = api(f"users/{USER}/repos?type=owner&per_page=100&page={page}")
    repos += batch
    if len(batch) < 100:
        break
    page += 1

today = datetime.date.today()
total = sum(contributions(y) for y in range(int(user["created_at"][:4]), today.year + 1))
own = [r for r in repos if not r["fork"]]
stats = [("Contributions", total),
         ("Public Repos", user["public_repos"]),
         ("Stars", sum(r["stargazers_count"] for r in own)),
         ("Forks", sum(r["forks_count"] for r in own))]
langs = collections.Counter(r["language"] for r in own if r["language"])
top = langs.most_common(5)
count = sum(n for _, n in top) or 1
colors = ["#C4A7E7", "#7DD3FC", "#FDE68A", "#F9A8D4", "#86EFAC"]

out = []
for i, (label, value) in enumerate(stats):
    x = 60 + i * 275
    out.append(f'<rect x="{x}" y="40" width="255" height="130" rx="14" fill="#000" opacity=".55"/>'
               f'<text x="{x + 127}" y="108" font-size="52" text-anchor="middle" style="fill:{colors[i]}">{value:,}</text>'
               f'<text x="{x + 127}" y="147" font-size="18" text-anchor="middle">{label}</text>')
out.append('<rect x="60" y="195" width="1080" height="165" rx="14" fill="#000" opacity=".55"/>'
           '<text x="90" y="235" font-size="22">Top languages by repository</text>')
x = 90.0
for i, (name, n) in enumerate(top):
    width = 1020 * n / count
    out.append(f'<rect x="{x:.1f}" y="258" width="{width:.1f}" height="18" fill="{colors[i]}"/>')
    x += width
    lx = 90 + i * 205
    out.append(f'<circle cx="{lx + 7}" cy="318" r="7" fill="{colors[i]}"/>'
               f'<text x="{lx + 22}" y="324" font-size="17">{html.escape(name)} {n / count:.0%}</text>')
out.append(f'<text x="1140" y="386" font-size="13" text-anchor="end">Updated {today:%d %b %Y}</text>')

with open("assets/city-bg.jpeg", "rb") as f:
    bg = base64.b64encode(f.read()).decode()
with open("assets/stats-card.svg", "w") as f:
    f.write(f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 400" width="1200" height="400">
<style>text{{font-family:'Segoe UI',Ubuntu,Arial,sans-serif;font-weight:700;fill:#fff}}</style>
<clipPath id="c"><rect width="1200" height="400" rx="16"/></clipPath>
<g clip-path="url(#c)"><image href="data:image/jpeg;base64,{bg}" width="1200" height="400" preserveAspectRatio="xMidYMid slice"/>
<rect width="1200" height="400" fill="#000" opacity=".5"/></g>
{"".join(out)}
</svg>''')
print(stats, top)
