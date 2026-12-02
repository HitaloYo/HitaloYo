"""Gera assets/activity-{dark,light}.svg com as contribuições dos últimos 60 dias.

Roda na Action diária. Usa só a biblioteca padrão.
Token: GH_STATS_TOKEN (opcional, conta também contribuições privadas) ou GITHUB_TOKEN.
"""
import json
import os
import urllib.request
from datetime import date
from pathlib import Path

USER = "HitaloYo"
DAYS = 60
OUT = Path(__file__).resolve().parents[2] / "assets"

QUERY = """query($login:String!){user(login:$login){contributionsCollection{
contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""

THEMES = {
    "dark": dict(bg="#0d1117", border="#30363d", ink="#e6edf3", muted="#7d8590", grid="#21262d"),
    "light": dict(bg="#ffffff", border="#d0d7de", ink="#1f2328", muted="#59636e", grid="#eaeef2"),
}
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()


def fetch():
    token = os.environ.get("GH_STATS_TOKEN") or os.environ["GITHUB_TOKEN"]
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        weeks = json.load(r)["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    return [(date.fromisoformat(d["date"]), d["contributionCount"]) for d in days][-DAYS:]


def label(d):
    return f"{d.day:02d} {MESES[d.month - 1]}"


def svg(days, t):
    W, H = 900, 300
    L, R, T, B = 56, 24, 64, 44
    pw, ph = W - L - R, H - T - B
    top = max(4, max(c for _, c in days))
    top = ((top + 3) // 4) * 4  # eixo em múltiplos de 4
    n = len(days)
    pts = [(L + pw * i / (n - 1), T + ph * (1 - c / top)) for i, (_, c) in enumerate(days)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = f"M{L},{T + ph} L" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + f" L{L + pw},{T + ph} Z"
    total = sum(c for _, c in days)

    grid, ylab = [], []
    for k in range(5):
        v = top * k // 4
        y = T + ph * (1 - k / 4)
        grid.append(f'<line x1="{L}" x2="{L + pw}" y1="{y:.1f}" y2="{y:.1f}"/>')
        ylab.append(f'<text x="{L - 10}" y="{y + 4:.1f}" text-anchor="end">{v}</text>')
    xlab = []
    for i in range(0, n, 10):
        x = L + pw * i / (n - 1)
        xlab.append(f'<text x="{x:.1f}" y="{H - 18}" text-anchor="middle">{label(days[i][0])}</text>')
    dots = "".join(
        f'<rect x="{x - 2.5:.1f}" y="{y - 2.5:.1f}" width="5" height="5"/>'
        for (x, y), (_, c) in zip(pts, days) if c
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs>
  <pattern id="d" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="2" height="2" fill="{t['ink']}"/></pattern>
  <linearGradient id="f" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
  <mask id="m"><rect x="0" y="0" width="{W}" height="{H}" fill="url(#f)"/></mask>
</defs>
<style>text{{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:11px;fill:{t['muted']}}}
.t{{font-size:13px;fill:{t['ink']}}}</style>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="8" fill="{t['bg']}" stroke="{t['border']}"/>
<text x="{L}" y="34" class="t">contribuições · últimos {n} dias</text>
<text x="{L + pw}" y="34" class="t" text-anchor="end">{total}</text>
<g stroke="{t['grid']}" stroke-width="1">{''.join(grid)}</g>
<g>{''.join(ylab)}{''.join(xlab)}</g>
<path d="{area}" fill="url(#d)" mask="url(#m)"/>
<polyline points="{line}" fill="none" stroke="{t['ink']}" stroke-width="2" stroke-linejoin="round"/>
<g fill="{t['ink']}">{dots}</g>
</svg>
"""


def main():
    days = fetch()
    OUT.mkdir(exist_ok=True)
    for name, t in THEMES.items():
        (OUT / f"activity-{name}.svg").write_text(svg(days, t), encoding="utf-8")


if __name__ == "__main__":
    main()
