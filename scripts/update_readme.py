#!/usr/bin/env python3
"""Daily refresh for the profile README: stats, featured projects, blue contribution graph.

Uses only the Python standard library. Runs in GitHub Actions with GITHUB_TOKEN.
"""
import datetime as dt
import json
import os
import pathlib
import re
import urllib.request

USER = "byluckyy17"
FEATURED = [
    "gpest-company-profile",
    "SakuSales",
    "Patungin",
    "Fintrack",
    "Cemiloo",
    "attendance-system",
    "E-commerce.mini",
    "luckyu.dev",
]

ROOT = pathlib.Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
ASSETS = ROOT / "assets"
TOKEN = os.environ.get("GITHUB_TOKEN", "")

# Blue palette: empty cell, then four levels from dark to light.
LEVELS = ["#111a2e", "#1e3a8a", "#2563eb", "#60a5fa", "#bfdbfe"]

CAL_QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""


def _headers(extra=None):
    h = {"Accept": "application/vnd.github+json", "User-Agent": "profile-updater"}
    if TOKEN:
        h["Authorization"] = f"Bearer {TOKEN}"
    if extra:
        h.update(extra)
    return h


def rest(path):
    req = urllib.request.Request(f"https://api.github.com{path}", headers=_headers())
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def graphql(query, variables):
    body = json.dumps({"query": query, "variables": variables}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers=_headers({"Content-Type": "application/json"}),
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        out = json.load(r)
    if "errors" in out:
        raise RuntimeError(out["errors"])
    return out["data"]


def fetch_calendar():
    data = graphql(CAL_QUERY, {"login": USER})
    cal = data["user"]["contributionsCollection"]["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    return cal["totalContributions"], days


def streaks(days):
    today = dt.date.today().isoformat()
    days = [d for d in days if d["date"] <= today]
    rev = list(reversed(days))
    i = 1 if rev and rev[0]["contributionCount"] == 0 else 0  # today may still be empty
    current = 0
    while i < len(rev) and rev[i]["contributionCount"] > 0:
        current += 1
        i += 1
    best = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] > 0 else 0
        best = max(best, run)
    return current, best


def contribution_svg(days):
    cell, gap, pad = 10, 3, 8
    weeks = [days[i:i + 7] for i in range(0, len(days), 7)]
    peak = max((d["contributionCount"] for d in days), default=1) or 1

    def level(count):
        if count == 0:
            return 0
        ratio = count / peak
        if ratio <= 0.25:
            return 1
        if ratio <= 0.5:
            return 2
        if ratio <= 0.75:
            return 3
        return 4

    width = len(weeks) * (cell + gap) - gap + 2 * pad
    height = 7 * (cell + gap) - gap + 2 * pad
    rects = []
    for x, week in enumerate(weeks):
        for y, day in enumerate(week):
            fill = LEVELS[level(day["contributionCount"])]
            rects.append(
                f'<rect x="{pad + x * (cell + gap)}" y="{pad + y * (cell + gap)}" '
                f'width="{cell}" height="{cell}" rx="2" fill="{fill}">'
                f'<title>{day["date"]}: {day["contributionCount"]}</title></rect>'
            )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">'
        f'<rect width="100%" height="100%" rx="10" fill="#0b1120"/>'
        + "".join(rects)
        + "</svg>"
    )


def projects_table(repos):
    lines = ["| Project | Deskripsi | Bahasa | ⭐ |", "| --- | --- | --- | --- |"]
    for r in repos:
        desc = (r.get("description") or "—").replace("|", "\\|")
        lang = r.get("language") or "—"
        lines.append(
            f"| [{r['name']}]({r['html_url']}) | {desc} | {lang} | {r['stargazers_count']} |"
        )
    return "\n".join(lines)


def replace_block(text, name, content):
    pattern = re.compile(rf"(<!-- {name}:START -->).*?(<!-- {name}:END -->)", re.S)
    return pattern.sub(lambda m: f"{m.group(1)}\n{content}\n{m.group(2)}", text)


def main():
    ASSETS.mkdir(exist_ok=True)
    total, days = fetch_calendar()
    current, best = streaks(days)
    repos = [rest(f"/repos/{USER}/{name}") for name in FEATURED]

    (ASSETS / "contributions.svg").write_text(contribution_svg(days), encoding="utf-8")

    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    stats = (
        f"- 🔥 Streak sekarang: **{current} hari**\n"
        f"- 🏆 Streak terpanjang: **{best} hari**\n"
        f"- 📈 Kontribusi setahun terakhir: **{total}**\n"
        f"- 🕒 Terakhir diperbarui: {now}"
    )

    text = README.read_text(encoding="utf-8")
    text = replace_block(text, "STATS", stats)
    text = replace_block(text, "PROJECTS", projects_table(repos))
    README.write_text(text, encoding="utf-8")
    print(f"ok: streak {current}/{best}, contributions {total}, repos {len(repos)}")


if __name__ == "__main__":
    main()
