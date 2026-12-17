#!/usr/bin/env python3
"""Generate every profile section as an animated SVG (dark + light), from live GitHub data.

Standard library only. Runs daily in GitHub Actions with GITHUB_TOKEN.
Static inputs live in assets/data/: icons.json (simple-icons paths) and portrait.json (pixel grid).
"""
import base64
import datetime as dt
import html
import json
import os
import pathlib
import re
import urllib.request

USER = "byluckyy17"
NAME = "LUCKY"
TAGLINE = "Web & mobile developer"
LOCATION = "Indonesia"
# Isi nilai yang kosong untuk menampilkan ikon sosial tersebut.
# ---- Konfigurasi sosial: isi username/link di bawah.
# Kosongkan ("") untuk menyembunyikan ikon tersebut sepenuhnya.
PORTFOLIO_URL = "https://luckyu.dev"  # isi/kosongkan (""), tampil otomatis jika terisi
SOCIAL_LINKS = {
    "github": "https://github.com/byluckyy17",
    "instagram": "",   # contoh: "https://www.instagram.com/username"
    "linkedin": "",    # contoh: "https://www.linkedin.com/in/username"
    "email": "",       # contoh: "mailto:nama@email.com"
    "portfolio": PORTFOLIO_URL,
}
SOCIAL_META = [  # (key, label, icon key). Tidak perlu diubah.
    ("github", "GitHub", "github"),
    ("instagram", "Instagram", "instagram"),
    ("linkedin", "LinkedIn", "linkedin"),
    ("email", "Email", "gmail"),
    ("portfolio", "Portfolio", "globe"),
]

CHAR_W = 9.0      # lebar karakter monospace 15px (perkiraan 0.6em)
RIGHT_CW = 7.8    # lebar karakter monospace 13px

# ---- Proyek yang ditampilkan (urutan = urutan tampil). Ganti di sini kalau mau.
FEATURED_REPOS = ["SakuSales", "Patungin", "Fintrack", "Cemiloo"]
# Cadangan jika salah satu di atas tidak ditemukan atau tidak bisa diakses.
FALLBACK_REPOS = ["luckyu.dev", "attendance-system"]

# ---- Efek header & status (ubah di sini)
TYPING_PHRASES = [
    "Web & Mobile Developer",
    "Next.js & Flutter Enthusiast",
    "Building apps from Indonesia",
]
CURRENT_PROJECT = "SakuSales"
TYPE_WINDOW = 4.0    # detik tampil per frasa
TYPE_STEP = 0.09     # detik per huruf saat mengetik
TYPE_CHAR_W = 13.2   # lebar huruf monospace 22px

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
DATA = ASSETS / "data"
TOKEN = os.environ.get("GITHUB_TOKEN", "")

MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"

THEMES = {
    "dark": dict(
        bg="#0d1117", border="#30363d", text="#e6edf3", muted="#8b949e",
        empty="#161b22", accent="#60a5fa",
        ramp=["#1e3a8a", "#2563eb", "#3b82f6", "#60a5fa", "#bfdbfe"],
        portrait=["#060c1e", "#14284f", "#2563eb", "#60a5fa", "#dbeafe"],
    ),
    "light": dict(
        bg="#ffffff", border="#d0d7de", text="#0b1f3a", muted="#57606a",
        empty="#e6eefb", accent="#1d4ed8",
        ramp=["#93c5fd", "#3b82f6", "#2563eb", "#1d4ed8", "#1e3a8a"],
        portrait=["#0b1f3a", "#1e3a8a", "#2563eb", "#60a5fa", "#dbeafe"],
    ),
}

for _k, _v in THEMES.items():
    _v["name"] = _k

# Warna khusus per ikon (dark, light). Ikon lain memakai warna palet biru.
ICON_COLORS = {
    "Vercel": {"dark": "#FFFFFF", "light": "#000000"},
    "Nuxt.js": {"dark": "#00DC82", "light": "#00DC82"},
}

# 5x7 pixel font for the header name.
FONT = {
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
}

CSS = (
    "@keyframes pop{from{opacity:0;transform:translateY(3px)}to{opacity:1;transform:none}}"
    "@keyframes blink{to{visibility:hidden}}"
    "@keyframes glow{0%,100%{transform:scale(1);opacity:.5}50%{transform:scale(2.4);opacity:0}}"
    ".glow{transform-box:fill-box;transform-origin:center;animation:glow 2.4s ease-in-out infinite}"
    "@keyframes pulse{0%{transform:scale(1);opacity:.7}100%{transform:scale(2.6);opacity:0}}"
    ".pulse{transform-box:fill-box;transform-origin:center;animation:pulse 1.8s ease-out infinite}"
    "@keyframes sweep{0%{transform:translateX(-700px)}40%{transform:translateX(1200px)}100%{transform:translateX(1200px)}}"
    ".shimmer{animation:sweep 5.5s ease-in-out infinite}"
    ".pop{animation:pop .5s ease-out both}"
    ".cur{animation:blink 1s steps(2,start) infinite}"
    "@media (prefers-reduced-motion:reduce){.pop,.cur,.glow,.pulse,.shimmer{animation:none}}"
)

PROFILE_QUERY = """
query($login: String!) {
  user(login: $login) {
    pinnedItems(first: 6, types: REPOSITORY) {
      nodes { ... on Repository { name description url stargazerCount primaryLanguage { name color } } }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""


# ---------------------------------------------------------------- data fetch

def _request(url, payload=None):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-svg"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    body = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(payload).encode()
    with urllib.request.urlopen(urllib.request.Request(url, data=body, headers=headers), timeout=30) as r:
        return json.load(r)


def rest(path):
    return _request(f"https://api.github.com{path}")


def graphql(query, variables):
    out = _request("https://api.github.com/graphql", {"query": query, "variables": variables})
    if "errors" in out:
        raise RuntimeError(out["errors"])
    return out["data"]


def fetch():
    user = graphql(PROFILE_QUERY, {"login": USER})["user"]
    cc = user["contributionsCollection"]
    cal = cc["contributionCalendar"]
    weeks = [w["contributionDays"] for w in cal["weeks"]][-53:]

    profile = rest(f"/users/{USER}")
    repos = rest(f"/users/{USER}/repos?per_page=100&type=owner&sort=pushed")
    own = [r for r in repos if not r["fork"]]

    projects = []
    for name in FEATURED_REPOS + FALLBACK_REPOS:
        if len(projects) == 4:
            break
        try:
            r = rest(f"/repos/{USER}/{name}")
        except Exception:
            continue
        projects.append({
            "name": r["name"],
            "description": r["description"] or "Repository on GitHub",
            "url": r["html_url"],
            "stargazerCount": r["stargazers_count"],
            "primaryLanguage": {"name": r["language"], "color": None} if r["language"] else None,
        })

    langs = {}
    for r in own:
        try:
            for name, size in rest(f"/repos/{USER}/{r['name']}/languages").items():
                langs[name] = langs.get(name, 0) + size
        except Exception:
            pass

    commits = []
    for name in FEATURED_REPOS:
        try:
            for c in rest(f"/repos/{USER}/{name}/commits?per_page=3"):
                if c["commit"]["message"].startswith("chore: daily profile update"):
                    continue
                commits.append({
                    "repo": name, "sha": c["sha"][:7],
                    "msg": c["commit"]["message"].split("\n")[0],
                    "date": c["commit"]["author"]["date"][:10],
                })
                break
        except Exception:
            pass
    commits = sorted(commits, key=lambda c: c["date"], reverse=True)[:4]

    return {
        "total": cal["totalContributions"],
        "commits": cc["totalCommitContributions"],
        "prs": cc["totalPullRequestContributions"],
        "issues": cc["totalIssueContributions"],
        "stars": sum(r["stargazers_count"] for r in own),
        "repos": profile["public_repos"],
        "weeks": weeks,
        "projects": projects,
        "langs": langs,
        "commits_recent": commits,
    }


def streaks(weeks):
    today = dt.date.today().isoformat()
    days = [d for w in weeks for d in w if d["date"] <= today]
    rev = list(reversed(days))
    i = 1 if rev and rev[0]["contributionCount"] == 0 else 0
    current = 0
    while i < len(rev) and rev[i]["contributionCount"] > 0:
        current += 1
        i += 1
    best = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] > 0 else 0
        best = max(best, run)
    return current, best


# ---------------------------------------------------------------- svg helpers

def esc(s):
    return html.escape(str(s), quote=True)


def pop(delay):
    return f'class="pop" style="animation-delay:{delay:.2f}s"'


def text(x, y, s, size, fill, anchor="start", weight="normal", cls=""):
    c = f' class="{cls}"' if cls else ""
    return (
        f'<text x="{x}" y="{y}" font-family="{MONO}" font-size="{size}" fill="{fill}" '
        f'text-anchor="{anchor}" font-weight="{weight}"{c}>{esc(s)}</text>'
    )


def doc(w, h, T, title, body):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{esc(title)}"><style>{CSS}</style>'
        f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="12" fill="{T["bg"]}" '
        f'stroke="{T["border"]}"/>{"".join(body)}</svg>'
    )


def trunc_dots(s, n):
    s = s or ""
    return s if len(s) <= n else s[: n - 3] + "..."


def truncate(s, n):
    s = s or "—"
    return s if len(s) <= n else s[: n - 1] + "…"


# ---------------------------------------------------------------- sections

def build_header(T, D, portrait):
    W, H = 860, 300
    body = []
    c = 5
    gw, gh, grid = portrait["w"], portrait["h"], portrait["grid"]
    px, py = 30, (H - gh * c) // 2
    for y, row in enumerate(grid):
        x = 0
        while x < gw:
            level = row[x]
            j = x
            while j < gw and row[j] == level:
                j += 1
            body.append(
                f'<rect x="{px + x * c}" y="{py + y * c}" width="{(j - x) * c}" height="{c}" '
                f'fill="{T["portrait"][level]}" {pop(0.04 * y)}/>'
            )
            x = j
    P, ox, oy = 16, 300, 60
    for li, ch in enumerate(NAME):
        for r, bits in enumerate(FONT[ch]):
            for col, bit in enumerate(bits):
                if bit == "1":
                    body.append(
                        f'<rect x="{ox + col * P}" y="{oy + r * P}" width="{P - 2}" height="{P - 2}" '
                        f'fill="{T["accent"]}" {pop(0.25 + 0.12 * li + 0.03 * r)}/>'
                    )
        ox += 5 * P + 16
    body.extend(typing_block(T))
    body.append(text(300, 236, f"{LOCATION}  ·  @{USER}", 16, T["muted"]))
    body.extend(shimmer_block(T, W, H))
    return doc(W, H, T, f"{NAME} header", body)


def _track(events, total):
    merged = {}
    for t, v in events:
        merged[round(t, 4)] = v  # kejadian terakhir pada waktu yang sama yang menang
    items = sorted(merged.items())
    key_times = ";".join(f"{t / total:.4f}" for t, _ in items)
    return key_times, [v for _, v in items]


def typing_block(T):
    """Efek mengetik: setiap frasa diungkap per huruf lewat mask, kursor mengikuti ujung teks."""
    X0, Y = 300, 205
    n = len(TYPING_PHRASES)
    total = n * TYPE_WINDOW
    out = []
    for i, phrase in enumerate(TYPING_PHRASES):
        start = i * TYPE_WINDOW
        end_hide = start + TYPE_WINDOW - 0.4
        L = len(phrase)
        width_ev = [(0.0, 0.0)]
        width_ev += [(start + k * TYPE_STEP, k * TYPE_CHAR_W) for k in range(L + 1)]
        width_ev.append((end_hide, 0.0))
        kt, vals = _track(width_ev, total)
        vstr = ";".join(f"{v:.1f}" for v in vals)
        out.append(
            f'<mask id="tm{i}" maskUnits="userSpaceOnUse" x="{X0 - 4}" y="{Y - 32}" width="{L * TYPE_CHAR_W + 12:.0f}" height="46">'
            f'<rect x="{X0}" y="{Y - 30}" width="{(L * TYPE_CHAR_W if i == 0 else 0):.1f}" height="44" fill="#fff">'
            f'<animate attributeName="width" calcMode="discrete" dur="{total}s" repeatCount="indefinite" '
            f'keyTimes="{kt}" values="{vstr}"/></rect></mask>'
        )
        out.append(
            f'<text mask="url(#tm{i})" x="{X0}" y="{Y}" font-family="{MONO}" font-size="22" '
            f'font-weight="bold" fill="{T["text"]}">{esc(phrase)}</text>'
        )
        op_ev = [(0.0, 0.0), (start, 1.0), (end_hide, 0.0)]
        okt, ovals = _track(op_ev, total)
        # kursor memakai jadwal yang sama dengan ujung teks
        cstr = ";".join(f"{v:.1f} 0" for v in vals)
        out.append(
            f'<g opacity="0"><animate attributeName="opacity" calcMode="discrete" dur="{total}s" repeatCount="indefinite" '
            f'keyTimes="{okt}" values="{";".join(str(int(v)) for v in ovals)}"/>'
            f'<g><animateTransform attributeName="transform" type="translate" calcMode="discrete" '
            f'dur="{total}s" repeatCount="indefinite" keyTimes="{kt}" values="{cstr}"/>'
            f'<rect class="cur" x="{X0}" y="{Y - 22}" width="11" height="24" fill="{T["accent"]}"/></g></g>'
        )
    return out


def shimmer_block(T, W, H):
    dark = T["name"] == "dark"
    col, alpha = ("#60a5fa", 0.16) if dark else ("#2563eb", 0.10)
    return [
        f'<defs><clipPath id="card-clip"><rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12"/></clipPath>'
        f'<linearGradient id="shine" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0" stop-color="{col}" stop-opacity="0"/>'
        f'<stop offset="0.5" stop-color="{col}" stop-opacity="{alpha}"/>'
        f'<stop offset="1" stop-color="{col}" stop-opacity="0"/></linearGradient></defs>'
        f'<g clip-path="url(#card-clip)"><g transform="rotate(-18 {W / 2} {H / 2})">'
        f'<rect class="shimmer" x="-260" y="-200" width="260" height="{H + 400}" fill="url(#shine)"/>'
        f'</g></g>'
    ]


def build_about(T, D):
    W = 860
    commits = D["commits_recent"] or [
        {"repo": "", "sha": "0000000", "msg": "init: full stack developer, Indonesia", "date": ""}
    ]
    H = 90 + 56 * len(commits) + 20
    body = [text(30, 40, "about $ git log --oneline --graph", 15, T["muted"])]
    gx, top = 40, 78
    last_y = top + 56 * (len(commits) - 1)
    body.append(
        f'<line x1="{gx}" y1="{top}" x2="{gx}" y2="{last_y}" stroke="{T["accent"]}" stroke-width="2" '
        f'{pop(0.2)}/>'
    )
    for i, cm in enumerate(commits):
        y = top + 56 * i
        d = 0.2 + 0.15 * i
        if i == 0:
            body.append(f'<circle class="glow" cx="{gx}" cy="{y}" r="6" fill="{T["accent"]}"/>')
        body.append(f'<circle cx="{gx}" cy="{y}" r="6" fill="{T["accent"]}" {pop(d)}/>')
        head = cm["sha"] + (" (HEAD -> main)" if i == 0 else "")
        right = f'{trunc_dots(cm["repo"], 14)}  {cm["date"]}' if cm["repo"] else ""
        msg_x = 66 + len(head) * CHAR_W + 12
        right_x = W - 30 - len(right) * RIGHT_CW
        room = (right_x - 36 - msg_x) if right else (W - 30 - msg_x)
        msg = trunc_dots(cm["msg"], max(20, min(48, int(room // CHAR_W))))
        tag = (
            f'<tspan fill="{T["accent"]}" font-weight="bold" dx="8">(HEAD -&gt; main)</tspan>'
            if i == 0 else ""
        )
        body.append(
            f'<text x="66" y="{y + 5}" font-family="{MONO}" font-size="15" {pop(d)}>'
            f'<tspan fill="{T["accent"]}">{esc(cm["sha"])}</tspan>{tag}'
            f'<tspan dx="12" fill="{T["text"]}">{esc(msg)}</tspan></text>'
        )
        if right:
            body.append(text(W - 30, y + 5, right, 13, T["muted"], anchor="end"))
    body.append(f'<rect x="66" y="{H - 40}" width="9" height="16" fill="{T["accent"]}" class="cur"/>')
    return doc(W, H, T, "About", body)


STACK = [
    ("Next.js", "nextdotjs"), ("Nuxt.js", None), ("React", "react"), ("Tailwind CSS", "tailwindcss"),
    ("CSS", "css"), ("Flutter", "flutter"), ("React Native", "react"), ("Node.js", "nodedotjs"),
    ("NestJS", "nestjs"), ("Laravel", "laravel"), ("FastAPI", "fastapi"),
    ("JavaScript", "javascript"), ("TypeScript", "typescript"), ("MySQL", "mysql"),
    ("PostgreSQL", "postgresql"), ("Redis", "redis"), ("Git", "git"), ("GitHub", "github"),
    ("Vercel", "vercel"), ("Figma", "figma"), ("Postman", "postman"),
]


def build_stack(T, D, icons):
    W, H = 860, 250
    body = [text(30, 40, "stack $ ls ~/stack", 15, T["muted"])]
    body.append(f'<rect x="{30 + len("stack $ ls ~/stack") * CHAR_W + 4:.0f}" y="26" width="9" height="16" fill="{T["accent"]}" class="cur"/>')
    by_label = {i["label"]: i for i in icons["icons"]}
    labels = [label for label, _ in STACK]
    assert len(labels) == len(set(labels)), "label stack ganda"
    rows = [STACK[:11], STACK[11:]]
    col_w = (W - 60) / 11
    size = 34
    for r, row in enumerate(rows):
        for c, (label, _slug) in enumerate(row):
            cx = 30 + col_w * c + col_w / 2
            y = 70 + r * 100
            d = 0.1 * (r * 11 + c)
            icon = by_label.get(label, {})
            if icon.get("d"):
                s = size / 24
                fill = ICON_COLORS.get(label, {}).get(T["name"], T["accent"])
                body.append(
                    f'<g transform="translate({cx - size / 2:.1f},{y}) scale({s:.4f})"><g {pop(d)}>'
                    f'<path d="{icon["d"]}" fill="{fill}"/></g></g>'
                )
            else:
                body.append(
                    f'<rect x="{cx - size / 2:.1f}" y="{y}" width="{size}" height="{size}" rx="8" '
                    f'fill="{T["accent"]}" {pop(d)}/>'
                )
                body.append(text(f"{cx:.1f}", y + 22, "NX", 11, T["bg"], anchor="middle", weight="bold"))
            body.append(text(f"{cx:.1f}", y + 56, label, 12, T["muted"], anchor="middle"))
    return doc(W, H, T, "Stack", body)


MAX_BLOCKS = 12  # bar maksimal 12 kotak (12 * 15px = 180px), jauh dari kolom angka


def build_status(T):
    W, H = 860, 44
    body = [
        f'<circle class="pulse" cx="26" cy="22" r="5" fill="{T["accent"]}"/>',
        f'<circle cx="26" cy="22" r="5" fill="{T["accent"]}"/>',
        text(44, 27, "Currently building: ", 15, T["muted"]),
        text(44 + len("Currently building: ") * CHAR_W, 27, CURRENT_PROJECT, 15, T["accent"], weight="bold"),
    ]
    return doc(W, H, T, "Currently building", body)


def build_stats(T, D):
    W, H = 430, 230
    body = [text(24, 36, "stats $ gh api users/byluckyy17", 14, T["muted"])]
    rows = [
        ("commits", D["commits"]), ("PRs", D["prs"]), ("issues", D["issues"]),
        ("stars", D["stars"]), ("repos", D["repos"]),
    ]
    peak = max((v for _, v in rows), default=1) or 1
    for i, (label, value) in enumerate(rows):
        y = 70 + i * 30
        body.append(text(24, y + 12, label, 14, T["text"]))
        n = 0 if value == 0 else max(1, round(value / peak * MAX_BLOCKS))
        for k in range(n):
            body.append(
                f'<rect x="{120 + k * 15}" y="{y}" width="12" height="12" rx="2" fill="{T["accent"]}" '
                f'{pop(0.05 * i + 0.03 * k)}/>'
            )
        body.append(text(406, y + 12, f"{value:,}", 14, T["text"], anchor="end", weight="bold"))
    return doc(W, H, T, "Stats", body)


# Bahasa yang tidak dihitung sebagai bahasa pemrograman utama.
EXCLUDED_LANGUAGES = ["HTML", "CSS", "SCSS"]
# Gradasi biru dari cyan es sampai navy; urutan = bahasa terbesar ke terkecil.
LANG_COLORS = {
    "dark": ["#67e8f9", "#38bdf8", "#2563eb", "#1e3a8a"],
    "light": ["#0891b2", "#0284c7", "#1d4ed8", "#1e3a8a"],
}
OTHER_COLOR = {"dark": "#94a3b8", "light": "#64748b"}


def build_languages(T, D):
    W, H = 430, 230
    body = [text(24, 36, "languages $ gh api repos/*/languages", 14, T["muted"])]
    langs = sorted(
        ((n, v) for n, v in D["langs"].items() if n not in EXCLUDED_LANGUAGES),
        key=lambda kv: kv[1], reverse=True,
    )
    total = sum(v for _, v in langs) or 1
    top = langs[:4]
    other = sum(v for _, v in langs[4:])
    entries = [(n, v / total) for n, v in top]
    if other:
        entries.append(("Other", other / total))
    palette = LANG_COLORS[T["name"]]

    def color_for(i, name):
        return OTHER_COLOR[T["name"]] if name == "Other" else palette[i]

    colors = [color_for(i, n) for i, (n, _) in enumerate(entries)]
    cells = 100
    slots = []
    for color, (_, share) in zip(colors, entries):
        slots += [color] * round(share * cells)
    slots = (slots + [T["empty"]] * cells)[:cells]
    for k, color in enumerate(slots):
        r, c = divmod(k, 10)
        body.append(
            f'<rect x="{24 + c * 17}" y="{60 + r * 17}" width="14" height="14" rx="2" fill="{color}" '
            f'{pop(0.02 * k)}/>'
        )
    for idx, ((name, share), color) in enumerate(zip(entries, colors)):
        y = 90 + idx * 30
        body.append(f'<circle cx="240" cy="{y}" r="6" fill="{color}"/>')
        body.append(text(256, y + 5, name, 14, T["text"]))
        body.append(text(406, y + 5, f"{share * 100:.1f}%", 14, T["text"], anchor="end", weight="bold"))
    return doc(W, H, T, "Languages", body)


def day_word(n):
    return "day" if n == 1 else "days"


def build_streak(T, D):
    W, H = 860, 190
    cur, best = streaks(D["weeks"])
    body = [text(24, 36, "streak $ git log --since=\"1 year ago\" --stat", 14, T["muted"])]
    weeks = D["weeks"]
    peak = max((d["contributionCount"] for w in weeks for d in w), default=1) or 1
    for x, week in enumerate(weeks):
        for y, day in enumerate(week):
            count = day["contributionCount"]
            if count == 0:
                color = T["empty"]
            else:
                idx = min(4, max(0, int((count / peak) * 4)))
                color = T["ramp"][idx]
            body.append(
                f'<rect x="{24 + x * 13}" y="{60 + y * 13}" width="10" height="10" rx="2" fill="{color}" '
                f'{pop(0.01 * x)}/>'
            )
    x0 = 730
    body.append(text(x0, 72, "Total", 13, T["muted"]))
    body.append(text(x0, 96, f"{D['total']:,}", 26, T["accent"], weight="bold"))
    body.append(text(x0, 124, f"Current  {cur} {day_word(cur)}", 14, T["text"]))
    body.append(text(x0, 146, f"Longest  {best} {day_word(best)}", 14, T["text"]))
    return doc(W, H, T, "Streak", body)


PREVIEW_DIR = ASSETS / "projects"
IMG_MIME = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp"}


def find_preview(name):
    for ext, mime in IMG_MIME.items():
        f = PREVIEW_DIR / f"{name}{ext}"
        if f.exists():
            return f"data:{mime};base64," + base64.b64encode(f.read_bytes()).decode("ascii")
    return None


def build_projects(T, D):
    W, CARD_H, THUMB_H = 860, 260, 150
    cards = D["projects"]
    rows = (len(cards) + 1) // 2
    H = 60 + rows * (CARD_H + 16)
    body = [text(30, 40, "projects $ gh repo list --pinned", 15, T["muted"])]
    for i, repo in enumerate(cards):
        x = 30 + (i % 2) * 410
        y = 60 + (i // 2) * (CARD_H + 16)
        d = 0.15 * i
        body.append(
            f'<rect x="{x}" y="{y}" width="400" height="{CARD_H}" rx="10" fill="{T["bg"]}" '
            f'stroke="{T["border"]}" {pop(d)}/>'
        )
        uri = find_preview(repo["name"])
        if uri:
            body.append(
                f'<clipPath id="thumb{i}"><rect x="{x}" y="{y}" width="400" height="{THUMB_H}" rx="10"/></clipPath>'
                f'<image x="{x}" y="{y}" width="400" height="{THUMB_H}" preserveAspectRatio="xMidYMid slice" '
                f'href="{uri}" clip-path="url(#thumb{i})"/>'
            )
        else:
            body.append(
                f'<rect x="{x}" y="{y}" width="400" height="{THUMB_H}" rx="10" fill="{T["empty"]}"/>'
                f'<rect x="{x}" y="{y + THUMB_H - 10}" width="400" height="10" fill="{T["empty"]}"/>'
            )
            body.append(text(x + 200, y + 72, repo["name"], 16, T["accent"], anchor="middle", weight="bold"))
            body.append(text(x + 200, y + 96, "Add preview image", 12, T["muted"], anchor="middle"))
        ty = y + THUMB_H
        body.append(text(x + 18, ty + 32, repo["name"], 17, T["accent"], weight="bold"))
        body.append(
            f'<rect x="{x + 400 - 78}" y="{ty + 14}" width="60" height="20" rx="10" fill="none" '
            f'stroke="{T["accent"]}"/>'
        )
        body.append(text(x + 400 - 48, ty + 28, "Public", 11, T["accent"], anchor="middle"))
        body.append(text(x + 18, ty + 60, truncate(repo.get("description"), 52), 13, T["text"]))
        lang = repo.get("primaryLanguage") or {}
        body.append(f'<circle cx="{x + 24}" cy="{ty + 94}" r="5" fill="{T["accent"]}"/>')
        body.append(text(x + 36, ty + 98, lang.get("name") or "—", 13, T["muted"]))
        body.append(text(x + 382, ty + 98, f"★ {repo.get('stargazerCount', 0)}", 13, T["muted"], anchor="end"))
    return doc(W, H, T, "Projects", body)


def active_social():
    return [(k, label, icon, SOCIAL_LINKS[k]) for k, label, icon in SOCIAL_META if SOCIAL_LINKS.get(k)]


def build_social_item(T, label, icon_key, icons):
    W, H = 172, 60
    icon, gap, char_w = 26, 10, 9.0          # ukuran ikon, jarak, lebar karakter 15px
    x0 = (W - (icon + gap + len(label) * char_w)) / 2   # konten ditengah secara horizontal
    y0 = (H - icon) / 2                                  # ikon ditengah secara vertikal
    body = []
    if icon_key == "globe":
        k = icon / 24
        body.append(
            f'<g transform="translate({x0:.1f},{y0:.1f}) scale({k:.4f})" fill="none" '
            f'stroke="{T["accent"]}" stroke-width="2" stroke-linecap="round">'
            f'<circle cx="12" cy="12" r="10"/><ellipse cx="12" cy="12" rx="4.5" ry="10"/>'
            f'<line x1="2" y1="12" x2="22" y2="12"/><path d="M4 7h16M4 17h16"/></g>'
        )
    elif icon_key == "linkedin":
        lk = icons["linkedin"]
        body.append(f'<svg x="{x0:.1f}" y="{y0:.1f}" width="{icon}" height="{icon}" viewBox="{lk["viewBox"]}">{lk["inner"]}</svg>')
    else:
        path = icons["social"].get(icon_key, "")
        body.append(
            f'<g transform="translate({x0:.1f},{y0:.1f}) scale({icon / 24:.4f})">'
            f'<path d="{path}" fill="{T["accent"]}"/></g>'
        )
    body.append(
        f'<text x="{x0 + icon + gap:.1f}" y="{H / 2:.1f}" dominant-baseline="central" '
        f'font-family="{MONO}" font-size="15" fill="{T["text"]}">{esc(label)}</text>'
    )
    return doc(W, H, T, label, body)


def social_html(items):
    if not items:
        return ""
    cells = []
    for key, label, _icon, url in items:
        picture = (
            f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/social-{key}-dark.svg">'
            f'<source media="(prefers-color-scheme: light)" srcset="assets/social-{key}-light.svg">'
            f'<img src="assets/social-{key}-light.svg" alt="{label}" width="172"></picture>'
        )
        cells.append(f'<td align="center"><a href="{url}">{picture}</a></td>')
    return '<table align="center"><tr>' + "".join(cells) + "</tr></table>"


def build_footer(T, D):
    W, H = 860, 56
    line = f"$ git push origin main  ·  updated {dt.datetime.now(dt.timezone.utc):%Y-%m-%d}"
    body = [
        f'<circle cx="28" cy="28" r="6" fill="{T["accent"]}"/>',
        f'<circle cx="48" cy="28" r="6" fill="{T["accent"]}" opacity="0.6"/>',
        f'<circle cx="68" cy="28" r="6" fill="{T["accent"]}" opacity="0.3"/>',
        text(100, 34, line, 14, T["muted"]),
        f'<rect x="{100 + len(line) * 8.4 + 6:.0f}" y="18" width="9" height="18" fill="{T["accent"]}" class="cur"/>',
    ]
    return doc(W, H, T, "Footer", body)


# ---------------------------------------------------------------- main

def build_all(D):
    icons = json.loads((DATA / "icons.json").read_text(encoding="utf-8"))
    portrait = json.loads((DATA / "portrait.json").read_text(encoding="utf-8"))
    ASSETS.mkdir(parents=True, exist_ok=True)
    sections = {
        "header": lambda T: build_header(T, D, portrait),
        "status": lambda T: build_status(T),
        "about": lambda T: build_about(T, D),
        "stack": lambda T: build_stack(T, D, icons),
        "stats": lambda T: build_stats(T, D),
        "languages": lambda T: build_languages(T, D),
        "streak": lambda T: build_streak(T, D),
        "projects": lambda T: build_projects(T, D),
        "footer": lambda T: build_footer(T, D),
    }
    active = active_social()
    active_keys = {k for k, *_ in active}
    written = []
    for theme, T in THEMES.items():
        for name, make in sections.items():
            path = ASSETS / f"{name}-{theme}.svg"
            path.write_text(make(T), encoding="utf-8")
            written.append(path.name)
        for key, label, icon_key, _url in active:
            path = ASSETS / f"social-{key}-{theme}.svg"
            path.write_text(build_social_item(T, label, icon_key, icons), encoding="utf-8")
            written.append(path.name)
        for key, *_ in SOCIAL_META:
            if key not in active_keys:
                stale = ASSETS / f"social-{key}-{theme}.svg"
                if stale.exists():
                    stale.unlink()
    return written


def replace_block(text_, name, content):
    pattern = re.compile(rf"(<!-- {name}:START -->).*?(<!-- {name}:END -->)", re.S)
    return pattern.sub(lambda m: f"{m.group(1)}\n{content}\n{m.group(2)}", text_)


def update_readme():
    readme = ROOT / "README.md"
    content = readme.read_text(encoding="utf-8")
    content = replace_block(content, "SOCIAL", social_html(active_social()))
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d%H%M")
    content = re.sub(r"(assets/[\w.-]+\.svg)(\?v=\d+)?", lambda m: f"{m.group(1)}?v={stamp}", content)
    readme.write_text(content, encoding="utf-8")


def main():
    written = build_all(fetch())
    update_readme()
    print(f"wrote {len(written)} files: {', '.join(written)}")


if __name__ == "__main__":
    main()
