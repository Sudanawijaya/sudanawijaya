"""Draws assets/contributions.svg from real GitHub data. Standard library only.

GitHub Actions runs it daily. `--placeholder` and `--demo` need no token.
"""
import datetime as dt
import json
import math
import os
import pathlib
import random
import sys
import urllib.request
from html import escape

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAMP = ["#1A2530", "#5B4A3C", "#94663B", "#D28640", "#FFB66B"]
SHARE = ["#FFA24C", "#C9D6E2", "#7FA0B8", "#94663B", "#50657A"]
QUERY = """query($login:String!){user(login:$login){
  contributionsCollection{contributionCalendar{totalContributions
    weeks{contributionDays{contributionCount date}}}}
  repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){
    nodes{languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}}}"""


def fetch(login, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        {"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        body = json.load(res)
    if body.get("errors") or not body["data"]["user"]:
        sys.exit(f"GitHub API error: {body.get('errors')}")
    user = body["data"]["user"]
    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks = [[(d["date"], d["contributionCount"]) for d in w["contributionDays"]] for w in cal["weeks"]]
    langs = {}
    for repo in user["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    return weeks, langs


def sample(empty):
    rng, day = random.Random(5), dt.date(2026, 1, 4)
    weeks = []
    for w in range(53):
        mood = max(0, math.sin(w / 5) + rng.uniform(-0.3, 0.8))
        weeks.append([((day + dt.timedelta(w * 7 + d)).isoformat(),
                       0 if empty else int(rng.random() ** 1.6 * mood * 11)) for d in range(7)])
    return weeks, {} if empty else {"Python": 52, "Jupyter Notebook": 34, "HTML": 9, "JavaScript": 5}


def streaks(days):
    best = run = 0
    for _, c in days:
        run = run + 1 if c else 0
        best = max(best, run)
    tail = days[:-1] if days and not days[-1][1] else days  # today may still be empty
    now = 0
    for _, c in reversed(tail):
        if not c:
            break
        now += 1
    return now, best


def shade(color, k):
    return "#" + "".join(f"{int(int(color[i:i + 2], 16) * k):02x}" for i in (1, 3, 5))


def draw(weeks, langs, note=""):
    days = [d for w in weeks for d in w]
    peak = max([c for _, c in days] + [1])
    total = sum(c for _, c in days)
    now, best = streaks(days)
    a, b, ox, oy = 17.5, 5.2, 150, 118
    out = []

    def text(x, y, s, size, fill="#E9EEF4", weight=400, anchor="start"):
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
                   f'text-anchor="{anchor}">{escape(str(s))}</text>')

    cells = []
    for w, week in enumerate(weeks):
        for date, count in week:
            d = (dt.date.fromisoformat(date).weekday() + 1) % 7
            cells.append((w + d, w, d, date, count))
    for _, w, d, date, count in sorted(cells):
        x, y = ox + (w - d) * a, oy + (w + d) * b
        lvl = 0 if not count else min(4, 1 + int(3.99 * math.sqrt(count / peak)))
        h = 4 + (88 * math.sqrt(count / peak) if count else 0)
        A, B, c, t = a * .9, b * .9, RAMP[lvl], y - h
        grow = ""
        if count:
            grow = (f'<animateTransform attributeName="transform" type="translate" values="0 {h * .22:.1f};0 0;0 {h * .22:.1f}" '
                    f'dur="7s" begin="-{(w * .13 + d * .2) % 7:.1f}s" calcMode="spline" keyTimes="0;.5;1" '
                    f'keySplines=".4 0 .6 1;.4 0 .6 1" repeatCount="indefinite"/>')
        out.append(
            f'<g><path fill="{shade(c, .5)}" d="M{x - A:.1f} {t:.1f}L{x:.1f} {t + B:.1f}V{y + B:.1f}L{x - A:.1f} {y:.1f}Z"/>'
            f'<path fill="{shade(c, .7)}" d="M{x + A:.1f} {t:.1f}L{x:.1f} {t + B:.1f}V{y + B:.1f}L{x + A:.1f} {y:.1f}Z"/>'
            f'<path fill="{c}" d="M{x:.1f} {t - B:.1f}L{x + A:.1f} {t:.1f}L{x:.1f} {t + B:.1f}L{x - A:.1f} {t:.1f}Z"/>{grow}</g>')

    if note:
        text(1156, 62, note, 21, "#93A1B1", anchor="end")
    if total:
        top = 116 if note else 66
        for i, (value, label) in enumerate([(f"{total:,}", "contributions"), (now, "day streak"), (best, "longest streak")]):
            text(706 + i * 225, top, value, 40, "#FFB66B" if i == 0 else "#E9EEF4", 700, "end")
            text(706 + i * 225, top + 30, label, 19, "#93A1B1", anchor="end")
    size = sum(langs.values())
    if size:
        ranked = sorted(langs.items(), key=lambda kv: -kv[1])[:5]
        shown, x = sum(v for _, v in ranked), 44.0
        for (_, v), color in zip(ranked, SHARE):
            w = 400 * v / shown
            out.append(f'<rect x="{x:.1f}" y="340" width="{max(w - 3, 1):.1f}" height="10" rx="2" fill="{color}"/>')
            x += w
        for i, ((name, v), color) in enumerate(zip(ranked, SHARE)):
            y = 378 + i * 27
            out.append(f'<rect x="44" y="{y - 12}" width="12" height="12" rx="3" fill="{color}"/>')
            text(66, y, name, 19)
            text(330, y, f"{100 * v / size:.0f}%", 19, "#93A1B1", anchor="end")
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 510" width="1200" height="510" role="img" '
            'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"><title>Contributions in the last year</title>'
            '<rect x=".75" y=".75" width="1198.5" height="508.5" rx="15" fill="#0B1016" stroke="#263341" stroke-width="1.5"/>'
            + "".join(out) + "</svg>")


def main():
    path = ROOT / "assets" / "contributions.svg"
    if "--demo" in sys.argv:
        print(draw(*sample(False), note="sample data"))
        return
    if "--placeholder" in sys.argv:
        path.write_text(draw(*sample(True), note="Fills in after the first Actions run"), encoding="utf-8")
        return
    login = os.environ["GITHUB_REPOSITORY_OWNER"]
    path.write_text(draw(*fetch(login, os.environ["GITHUB_TOKEN"])), encoding="utf-8")


if __name__ == "__main__":
    main()
