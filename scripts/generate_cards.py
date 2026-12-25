"""Generate the live SVG cards for the profile README.

Cards: projects grid, activity stats, languages, contribution graph, recent activity.
Each comes in a light and a dark version. Runs hourly in GitHub Actions
(.github/workflows/profile.yml) with only the standard library. Locally:

    GITHUB_TOKEN=$(gh auth token) python scripts/generate_cards.py dist
"""

from __future__ import annotations

import datetime as dt
import json
import math
import os
import sys
import textwrap
import urllib.request
from xml.sax.saxutils import escape

LOGIN = os.environ.get("PROFILE_USER", "unlimiteq")
OUT_DIR = sys.argv[1] if len(sys.argv) > 1 else "dist"
MAX_PROJECTS = 4
MAX_ACTIVITY = 6
NOW = dt.datetime.now(dt.timezone.utc)

THEMES = {
    "dark": {
        "bg": "#0d1117", "card": "#0d1117", "border": "#30363d", "title": "#e6edf3",
        "text": "#9198a1", "muted": "#6e7681", "accent": "#a78bfa", "accent2": "#7c3aed",
        "track": "#21262d", "grid": "#21262d", "pill": "#2e1f5e", "pilltext": "#c4b5fd",
    },
    "light": {
        "bg": "#ffffff", "card": "#ffffff", "border": "#d0d7de", "title": "#1f2328",
        "text": "#59636e", "muted": "#818b98", "accent": "#7c3aed", "accent2": "#a78bfa",
        "track": "#eaeef2", "grid": "#eaeef2", "pill": "#ede9fe", "pilltext": "#6d28d9",
    },
}

FONT = "'Segoe UI', -apple-system, BlinkMacSystemFont, Helvetica, Arial, sans-serif"

# GitHub Octicons (16px), MIT licensed.
ICONS = {
    "repo": "M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 2.486 0 0 1 4.5 9h8ZM5 12.25a.25.25 0 0 1 .25-.25h3.5a.25.25 0 0 1 .25.25v3.25a.25.25 0 0 1-.4.2l-1.45-1.087a.249.249 0 0 0-.3 0L5.4 15.7a.25.25 0 0 1-.4-.2Z",
    "star": "M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 .416 1.279l-3.046 2.97.719 4.192a.751.751 0 0 1-1.088.791L8 12.347l-3.766 1.98a.75.75 0 0 1-1.088-.79l.72-4.194L.818 6.374a.75.75 0 0 1 .416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Zm0 2.445L6.615 5.5a.75.75 0 0 1-.564.41l-3.097.45 2.24 2.184a.75.75 0 0 1 .216.664l-.528 3.084 2.769-1.456a.75.75 0 0 1 .698 0l2.77 1.456-.53-3.084a.75.75 0 0 1 .216-.664l2.24-2.183-3.096-.45a.75.75 0 0 1-.564-.41L8 2.694Z",
    "fork": "M5 5.372v.878c0 .414.336.75.75.75h4.5a.75.75 0 0 0 .75-.75v-.878a2.25 2.25 0 1 1 1.5 0v.878a2.25 2.25 0 0 1-2.25 2.25h-1.5v2.128a2.251 2.251 0 1 1-1.5 0V8.5h-1.5A2.25 2.25 0 0 1 3.5 6.25v-.878a2.25 2.25 0 1 1 1.5 0ZM5 3.25a.75.75 0 1 0-1.5 0 .75.75 0 0 0 1.5 0Zm6.75.75a.75.75 0 1 0 0-1.5.75.75 0 0 0 0 1.5Zm-3 8.75a.75.75 0 1 0-1.5 0 .75.75 0 0 0 1.5 0Z",
    "commit": "M11.93 8.5a4.002 4.002 0 0 1-7.86 0H.75a.75.75 0 0 1 0-1.5h3.32a4.002 4.002 0 0 1 7.86 0h3.32a.75.75 0 0 1 0 1.5Zm-1.43-.75a2.5 2.5 0 1 0-5 0 2.5 2.5 0 0 0 5 0Z",
    "pr": "M1.5 3.25a2.25 2.25 0 1 1 3 2.122v5.256a2.251 2.251 0 1 1-1.5 0V5.372A2.25 2.25 0 0 1 1.5 3.25Zm5.677-.177L9.573.677A.25.25 0 0 1 10 .854V2.5h1A2.5 2.5 0 0 1 13.5 5v5.628a2.251 2.251 0 1 1-1.5 0V5a1 1 0 0 0-1-1h-1v1.646a.25.25 0 0 1-.427.177L7.177 3.427a.25.25 0 0 1 0-.354ZM3.75 2.5a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Zm0 9.5a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Zm8.25.75a.75.75 0 1 0 1.5 0 .75.75 0 0 0-1.5 0Z",
    "calendar": "M4.75 0a.75.75 0 0 1 .75.75V2h5V.75a.75.75 0 0 1 1.5 0V2h1.25c.966 0 1.75.784 1.75 1.75v10.5A1.75 1.75 0 0 1 13.25 16H2.75A1.75 1.75 0 0 1 1 14.25V3.75C1 2.784 1.784 2 2.75 2H4V.75A.75.75 0 0 1 4.75 0ZM2.5 7.5v6.75c0 .138.112.25.25.25h10.5a.25.25 0 0 0 .25-.25V7.5Zm10.75-4H2.75a.25.25 0 0 0-.25.25V6h11V3.75a.25.25 0 0 0-.25-.25Z",
    "tag": "M1 7.775V2.75C1 1.784 1.784 1 2.75 1h5.025c.464 0 .91.184 1.238.513l6.25 6.25a1.75 1.75 0 0 1 0 2.474l-5.026 5.026a1.75 1.75 0 0 1-2.474 0l-6.25-6.25A1.752 1.752 0 0 1 1 7.775Zm1.5 0c0 .066.026.13.073.177l6.25 6.25a.25.25 0 0 0 .354 0l5.025-5.025a.25.25 0 0 0 0-.354l-6.25-6.25a.25.25 0 0 0-.177-.073H2.75a.25.25 0 0 0-.25.25ZM6 5a1 1 0 1 1 0 2 1 1 0 0 1 0-2Z",
    "pulse": "M6 2c.306 0 .582.187.696.471L10 10.731l1.304-3.26A.751.751 0 0 1 12 7h3.25a.75.75 0 0 1 0 1.5h-2.742l-1.812 4.528a.751.751 0 0 1-1.392 0L6 4.77 4.696 8.03A.75.75 0 0 1 4 8.5H.75a.75.75 0 0 1 0-1.5h2.742l1.812-4.529A.751.751 0 0 1 6 2Z",
}

QUERY_MAIN = """
query($login: String!) {
  user(login: $login) {
    id
    createdAt
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC,
                 orderBy: {field: PUSHED_AT, direction: DESC}) {
      totalCount
      nodes {
        name description url stargazerCount forkCount pushedAt isArchived
        primaryLanguage { name color }
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
        releases(first: 1, orderBy: {field: CREATED_AT, direction: DESC}) {
          nodes { tagName name publishedAt url }
        }
      }
    }
  }
}
"""

QUERY_YEAR = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""

QUERY_COMMITS = """
query($owner: String!, $name: String!, $author: ID!) {
  repository(owner: $owner, name: $name) {
    defaultBranchRef {
      target {
        ... on Commit {
          history(first: 10, author: {id: $author}) {
            nodes { messageHeadline committedDate url }
          }
        }
      }
    }
  }
}
"""


def gql(query: str, **variables) -> dict:
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("GITHUB_TOKEN is not set")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-cards"},
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                payload = json.load(resp)
            break
        except OSError:
            if attempt == 2:
                raise
    if payload.get("errors"):
        sys.exit(f"GraphQL errors: {payload['errors']}")
    return payload["data"]


def fetch() -> dict:
    user = gql(QUERY_MAIN, login=LOGIN)["user"]
    user["repositories"]["nodes"] = [
        r for r in user["repositories"]["nodes"]
        if r["name"].lower() != LOGIN.lower() and not r["isArchived"]
    ]

    # All-time contribution calendar, one query per year since the account was created.
    days: dict[str, int] = {}
    total_all_time = 0
    start = dt.datetime.fromisoformat(user["createdAt"].replace("Z", "+00:00"))
    for year in range(start.year, NOW.year + 1):
        frm = max(start, dt.datetime(year, 1, 1, tzinfo=dt.timezone.utc))
        to = min(NOW, dt.datetime(year, 12, 31, 23, 59, 59, tzinfo=dt.timezone.utc))
        cal = gql(QUERY_YEAR, login=LOGIN, **{"from": frm.isoformat(), "to": to.isoformat()})
        cal = cal["user"]["contributionsCollection"]["contributionCalendar"]
        total_all_time += cal["totalContributions"]
        for w in cal["weeks"]:
            for d in w["contributionDays"]:
                days[d["date"]] = d["contributionCount"]
    user["allDays"] = days
    user["totalAllTime"] = total_all_time

    # Recent commits and releases across public repos.
    activity = []
    for repo in user["repositories"]["nodes"][:8]:
        data = gql(QUERY_COMMITS, owner=LOGIN, name=repo["name"], author=user["id"])
        ref = data["repository"]["defaultBranchRef"]
        for c in (ref["target"]["history"]["nodes"] if ref else []):
            activity.append({"kind": "commit", "repo": repo["name"], "text": c["messageHeadline"],
                             "when": c["committedDate"]})
        for rel in repo["releases"]["nodes"]:
            activity.append({"kind": "release", "repo": repo["name"],
                             "text": f"Released {rel['tagName']}", "when": rel["publishedAt"]})
    activity.sort(key=lambda a: a["when"], reverse=True)
    user["activity"] = activity[:MAX_ACTIVITY]
    return user


# ---------- helpers ----------

def icon(name: str, x: float, y: float, color: str, size: int = 16) -> str:
    s = size / 16
    return f'<path transform="translate({x},{y}) scale({s})" fill="{color}" d="{ICONS[name]}"/>'


def svg(w: int, h: int, body: str, title: str, t: dict | None = None) -> str:
    bg = (f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12" '
          f'fill="{t["bg"]}" stroke="{t["border"]}"/>') if t else ""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">
<title>{escape(title)}</title>
<style>
  text {{ font-family: {FONT}; }}
  .fade {{ opacity: 0; animation: fade .6s ease-out forwards; }}
  .draw {{ stroke-dasharray: 1; stroke-dashoffset: 1; animation: draw 1.6s cubic-bezier(.3,0,.2,1) .2s forwards; }}
  .live {{ animation: pulse 2s ease-in-out infinite; }}
  @keyframes fade {{ to {{ opacity: 1; }} }}
  @keyframes draw {{ to {{ stroke-dashoffset: 0; }} }}
  @keyframes pulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: .35; }} }}
  @media (prefers-reduced-motion: reduce) {{
    .fade, .draw, .live {{ animation: none; opacity: 1; stroke-dashoffset: 0; }}
  }}
</style>
{bg}
{body}
</svg>
"""


def fmt(n: int) -> str:
    return f"{n / 1000:.1f}k" if n >= 1000 else str(n)


def ago(iso: str) -> str:
    then = dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))
    s = max(0, (NOW - then).total_seconds())
    for unit, secs in (("y", 31536000), ("mo", 2592000), ("w", 604800), ("d", 86400), ("h", 3600), ("m", 60)):
        if s >= secs:
            return f"{int(s // secs)}{unit} ago"
    return "just now"


def clip(text: str, n: int) -> str:
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def streaks(days: dict[str, int]) -> tuple[int, int]:
    today = NOW.date()
    ordered = sorted((d, c) for d, c in days.items() if d <= today.isoformat())
    longest = run = 0
    prev = None
    for d, c in ordered:
        date = dt.date.fromisoformat(d)
        if c > 0:
            run = run + 1 if prev and (date - prev).days == 1 and run else 1
            longest = max(longest, run)
        else:
            run = 0
        prev = date
    current = 0
    day = today if days.get(today.isoformat(), 0) > 0 else today - dt.timedelta(days=1)
    while days.get(day.isoformat(), 0) > 0:
        current += 1
        day -= dt.timedelta(days=1)
    return current, longest


def updated_stamp() -> str:
    return NOW.strftime("Updated %b %-d, %H:%M UTC") if os.name != "nt" else NOW.strftime("Updated %b %d, %H:%M UTC")


# ---------- cards ----------

def projects_card(user: dict, t: dict) -> str:
    repos = sorted(user["repositories"]["nodes"],
                   key=lambda r: (-r["stargazerCount"], -dt.datetime.fromisoformat(
                       r["pushedAt"].replace("Z", "+00:00")).timestamp()))[:MAX_PROJECTS]
    cw, ch, gap = 432, 160, 16
    rows = max(1, math.ceil(len(repos) / 2))
    W, H = 880, rows * ch + (rows - 1) * gap
    body = []
    for i, repo in enumerate(repos):
        x0, y0 = (i % 2) * (cw + gap), (i // 2) * (ch + gap)
        g = [f'<rect x="{x0 + .5}" y="{y0 + .5}" width="{cw - 1}" height="{ch - 1}" rx="12" fill="{t["card"]}" stroke="{t["border"]}"/>',
             icon("repo", x0 + 22, y0 + 22, t["text"]),
             f'<text x="{x0 + 46}" y="{y0 + 35}" font-size="16" font-weight="600" fill="{t["accent"]}">{escape(clip(repo["name"], 26))}</text>']
        rel = repo["releases"]["nodes"]
        if rel:
            tag = clip(rel[0]["tagName"], 12)
            pw = 16 + len(tag) * 7
            g.append(f'<rect x="{x0 + cw - 22 - pw}" y="{y0 + 20}" width="{pw}" height="22" rx="11" fill="{t["pill"]}"/>')
            g.append(f'<text x="{x0 + cw - 22 - pw / 2}" y="{y0 + 35}" font-size="11.5" font-weight="600" fill="{t["pilltext"]}" text-anchor="middle">{escape(tag)}</text>')
        wrapped = textwrap.wrap(repo["description"] or "No description yet.", 58)
        lines = wrapped[:3]
        if len(wrapped) > 3:
            lines[-1] = lines[-1].rstrip(".,; ") + "…"
        for j, line in enumerate(lines):
            g.append(f'<text x="{x0 + 22}" y="{y0 + 64 + j * 20}" font-size="13" fill="{t["text"]}">{escape(line)}</text>')
        fy, x = y0 + ch - 22, x0 + 22
        lang = repo["primaryLanguage"]
        if lang:
            g.append(f'<circle cx="{x + 6}" cy="{fy - 4}" r="6" fill="{lang["color"] or t["muted"]}"/>')
            g.append(f'<text x="{x + 18}" y="{fy}" font-size="12" fill="{t["text"]}">{escape(lang["name"])}</text>')
            x += 30 + len(lang["name"]) * 7.5
        g.append(icon("star", x, fy - 12, t["text"], 14))
        g.append(f'<text x="{x + 20}" y="{fy}" font-size="12" fill="{t["text"]}">{fmt(repo["stargazerCount"])}</text>')
        x += 48
        g.append(icon("fork", x, fy - 12, t["text"], 14))
        g.append(f'<text x="{x + 20}" y="{fy}" font-size="12" fill="{t["text"]}">{fmt(repo["forkCount"])}</text>')
        g.append(f'<text x="{x0 + cw - 22}" y="{fy}" font-size="12" fill="{t["muted"]}" text-anchor="end">Updated {ago(repo["pushedAt"])}</text>')
        body.append(f'<g class="fade" style="animation-delay:{i * 0.12:.2f}s">{"".join(g)}</g>')
    return svg(W, H, "\n".join(body), "Featured projects")


def stats_card(user: dict, t: dict) -> str:
    cc = user["contributionsCollection"]
    repos = user["repositories"]
    stars = sum(r["stargazerCount"] for r in repos["nodes"])
    current, longest = streaks(user["allDays"])
    rows = [
        ("pulse", "Contributions (all time)", user["totalAllTime"]),
        ("calendar", "Contributions (past year)", cc["contributionCalendar"]["totalContributions"]),
        ("commit", "Commits (past year)", cc["totalCommitContributions"]),
        ("pr", "Pull requests (past year)", cc["totalPullRequestContributions"]),
        ("star", "Stars earned", stars),
    ]
    body = [f'<text x="28" y="40" font-size="16" font-weight="600" fill="{t["title"]}">GitHub activity</text>']
    for i, (ic, label, val) in enumerate(rows):
        y = 74 + i * 26
        body.append(
            f'<g class="fade" style="animation-delay:{0.1 + i * 0.08:.2f}s">'
            f'{icon(ic, 28, y - 12, t["accent"])}'
            f'<text x="54" y="{y}" font-size="13" fill="{t["text"]}">{label}</text>'
            f'<text x="270" y="{y}" font-size="13" font-weight="600" fill="{t["title"]}" text-anchor="end">{fmt(val)}</text></g>'
        )
    cx, cy, r = 360, 112, 44
    circ = 2 * math.pi * r
    frac = 0 if not current else (1 if current >= longest else max(current / longest, 0.04))
    active_today = user["allDays"].get(NOW.date().isoformat(), 0) > 0
    body.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{t["track"]}" stroke-width="7"/>')
    body.append(
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{t["accent"]}" stroke-width="7" stroke-linecap="round" '
        f'stroke-dasharray="{circ:.1f}" stroke-dashoffset="{circ:.1f}" transform="rotate(-90 {cx} {cy})">'
        f'<animate attributeName="stroke-dashoffset" from="{circ:.1f}" to="{circ * (1 - frac):.1f}" dur="1s" fill="freeze" calcMode="spline" keySplines="0.3 0 0.2 1" keyTimes="0;1"/></circle>'
    )
    body.append(f'<text x="{cx}" y="{cy + 2}" font-size="26" font-weight="700" fill="{t["title"]}" text-anchor="middle">{current}</text>')
    body.append(f'<text x="{cx}" y="{cy + 20}" font-size="11" fill="{t["text"]}" text-anchor="middle">day streak</text>')
    body.append(f'<text x="{cx}" y="{cy + 70}" font-size="11" fill="{t["muted"]}" text-anchor="middle">Best: {longest} days</text>')
    if active_today:
        body.append(f'<circle class="live" cx="{cx + 34}" cy="{cy - 34}" r="5" fill="#3fb950"/>')
    return svg(440, 220, "\n".join(body), "GitHub activity", t)


def languages_card(user: dict, t: dict) -> str:
    totals: dict[str, list] = {}
    for repo in user["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            name, color = e["node"]["name"], e["node"]["color"] or "#8b949e"
            totals.setdefault(name, [0, color])[0] += e["size"]
    top = sorted(totals.items(), key=lambda kv: -kv[1][0])[:8]
    total = sum(v[0] for _, v in top) or 1
    body = [f'<text x="28" y="40" font-size="16" font-weight="600" fill="{t["title"]}">Most used languages</text>']
    bar_x, bar_w = 28, 384
    body.append(f'<clipPath id="bar"><rect x="{bar_x}" y="60" width="{bar_w}" height="10" rx="5"/></clipPath>')
    body.append(f'<rect x="{bar_x}" y="60" width="{bar_w}" height="10" rx="5" fill="{t["track"]}"/>')
    x, segs = bar_x, []
    for name, (size, color) in top:
        w = bar_w * size / total
        segs.append(f'<rect x="{x:.2f}" y="60" width="{w + 0.5:.2f}" height="10" fill="{color}"/>')
        x += w
    body.append(f'<g clip-path="url(#bar)" class="fade">{"".join(segs)}</g>')
    for i, (name, (size, color)) in enumerate(top):
        col, row = i % 2, i // 2
        lx, ly = 28 + col * 200, 102 + row * 30
        body.append(
            f'<g class="fade" style="animation-delay:{0.15 + i * 0.07:.2f}s">'
            f'<circle cx="{lx + 5}" cy="{ly - 4}" r="5" fill="{color}"/>'
            f'<text x="{lx + 18}" y="{ly}" font-size="13" fill="{t["title"]}">{escape(clip(name, 16))}</text>'
            f'<text x="{lx + 180}" y="{ly}" font-size="13" fill="{t["text"]}" text-anchor="end">{100 * size / total:.1f}%</text></g>'
        )
    return svg(440, 220, "\n".join(body), "Most used languages", t)


def smooth_path(pts: list[tuple[float, float]], floor: float) -> str:
    """Catmull-Rom spline through the points, as cubic Bezier segments, never dipping below floor."""
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for i in range(len(pts) - 1):
        p0, p1, p2 = pts[max(i - 1, 0)], pts[i], pts[i + 1]
        p3 = pts[min(i + 2, len(pts) - 1)]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, min(floor, p1[1] + (p2[1] - p0[1]) / 6))
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, min(floor, p2[1] - (p3[1] - p1[1]) / 6))
        if p1[1] == floor or p2[1] == floor:  # keep flat stretches flat
            c1 = (c1[0], max(c1[1], min(p1[1], p2[1])))
            c2 = (c2[0], max(c2[1], min(p1[1], p2[1])))
        d += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
    return d


def graph_card(user: dict, t: dict) -> str:
    W, H = 880, 244
    left, right, top, bottom = 48, 852, 84, 206
    today = NOW.date()
    weeks = []  # 52 weekly totals ending today
    for k in range(51, -1, -1):
        end = today - dt.timedelta(days=7 * k)
        total = sum(user["allDays"].get((end - dt.timedelta(days=i)).isoformat(), 0) for i in range(7))
        weeks.append((end, total))
    peak = max(w[1] for w in weeks)
    ymax = max(4, math.ceil(peak / 4) * 4)
    step = (right - left) / (len(weeks) - 1)
    pts = [(left + i * step, bottom - (bottom - top) * v / ymax) for i, (_, v) in enumerate(weeks)]
    line = smooth_path(pts, bottom)
    area = f"{line} L{right},{bottom} L{left},{bottom} Z"
    year_total = user["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    body = [
        f'<defs><linearGradient id="fill" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{t["accent"]}" stop-opacity=".35"/>'
        f'<stop offset="1" stop-color="{t["accent"]}" stop-opacity="0"/></linearGradient></defs>',
        f'<text x="28" y="40" font-size="16" font-weight="600" fill="{t["title"]}">Contribution activity</text>',
        f'<text x="852" y="40" font-size="13" fill="{t["text"]}" text-anchor="end">'
        f'<tspan font-weight="600" fill="{t["title"]}">{year_total}</tspan> contributions in the last year</text>',
        f'<text x="852" y="58" font-size="10.5" fill="{t["muted"]}" text-anchor="end">{updated_stamp()}</text>',
    ]
    for i in range(5):
        y = bottom - (bottom - top) * i / 4
        body.append(f'<line x1="{left}" y1="{y:.1f}" x2="{right}" y2="{y:.1f}" stroke="{t["grid"]}" stroke-width="1"/>')
        body.append(f'<text x="{left - 10}" y="{y + 4:.1f}" font-size="10.5" fill="{t["muted"]}" text-anchor="end">{ymax * i // 4}</text>')
    last_month = None
    for i, (end, _) in enumerate(weeks):
        if end.month != last_month and i > 0 and i < len(weeks) - 2:
            body.append(f'<text x="{pts[i][0]:.1f}" y="{bottom + 20}" font-size="10.5" fill="{t["muted"]}" text-anchor="middle">{end.strftime("%b")}</text>')
        last_month = end.month
    body.append(f'<path class="fade" style="animation-delay:.6s" d="{area}" fill="url(#fill)"/>')
    body.append(f'<path class="draw" pathLength="1" d="{line}" fill="none" stroke="{t["accent"]}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>')
    if peak:
        i = max(range(len(weeks)), key=lambda k: weeks[k][1])
        px, py = pts[i]
        anchor = "end" if px > right - 80 else ("start" if px < left + 80 else "middle")
        body.append(f'<g class="fade" style="animation-delay:1.4s"><circle cx="{px:.1f}" cy="{py:.1f}" r="4.5" fill="{t["bg"]}" stroke="{t["accent"]}" stroke-width="2.5"/>'
                    f'<text x="{px:.1f}" y="{py - 12:.1f}" font-size="11" font-weight="600" fill="{t["title"]}" text-anchor="{anchor}">Peak: {weeks[i][1]} / week</text></g>')
    lx, ly = pts[-1]
    body.append(f'<circle class="live" cx="{lx:.1f}" cy="{ly:.1f}" r="4" fill="{t["accent"]}"/>')
    return svg(W, H, "\n".join(body), "Contribution activity", t)


def activity_card(user: dict, t: dict) -> str:
    items = user["activity"]
    W, H = 880, 66 + max(len(items), 1) * 36 + 10
    body = [f'<text x="28" y="40" font-size="16" font-weight="600" fill="{t["title"]}">Recent activity</text>',
            f'<circle class="live" cx="170" cy="35" r="4" fill="#3fb950"/>']
    if not items:
        body.append(f'<text x="28" y="84" font-size="13" fill="{t["text"]}">Nothing public yet. Check back soon.</text>')
    for i, a in enumerate(items):
        y = 84 + i * 36
        ic = "tag" if a["kind"] == "release" else "commit"
        body.append(
            f'<g class="fade" style="animation-delay:{0.1 + i * 0.08:.2f}s">'
            + (f'<line x1="36" y1="{y + 8}" x2="36" y2="{y + 26}" stroke="{t["border"]}" stroke-width="2"/>' if i < len(items) - 1 else "")
            + icon(ic, 28, y - 12, t["accent"])
            + f'<text x="56" y="{y}" font-size="13" fill="{t["title"]}">{escape(clip(a["text"], 70))}</text>'
            f'<text x="700" y="{y}" font-size="12.5" font-weight="600" fill="{t["accent"]}" text-anchor="end">{escape(clip(a["repo"], 20))}</text>'
            f'<text x="852" y="{y}" font-size="12" fill="{t["muted"]}" text-anchor="end">{ago(a["when"])}</text></g>'
        )
    return svg(W, H, "\n".join(body), "Recent activity", t)


def main() -> None:
    user = fetch()
    os.makedirs(OUT_DIR, exist_ok=True)
    outputs = {}
    for theme, t in THEMES.items():
        outputs[f"projects-{theme}.svg"] = projects_card(user, t)
        outputs[f"stats-{theme}.svg"] = stats_card(user, t)
        outputs[f"languages-{theme}.svg"] = languages_card(user, t)
        outputs[f"graph-{theme}.svg"] = graph_card(user, t)
        outputs[f"activity-{theme}.svg"] = activity_card(user, t)
    for fname, content in outputs.items():
        with open(os.path.join(OUT_DIR, fname), "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
    print(f"Wrote {len(outputs)} cards to {OUT_DIR}/")


if __name__ == "__main__":
    main()
