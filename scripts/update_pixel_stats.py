#!/usr/bin/env python3
"""
Generate warm 16-bit pixel-art GitHub activity & coding-time SVGs
(assets/activity-light.svg and assets/activity-dark.svg)
using only the Python 3 standard library.
"""

import datetime
import html
import json
import os
import urllib.request

USERNAME = os.environ.get("GH_USERNAME", "xuanc1120-prog")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")


def api_get(url):
    req = urllib.request.Request(url)
    req.add_header("User-Agent", "xuanc-pixel-stats/1.0")
    req.add_header("Accept", "application/vnd.github+json")
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_graphql_30d():
    if not TOKEN:
        return None
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
              }
            }
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": USERNAME}}).encode("utf-8")
    req = urllib.request.Request("https://api.github.com/graphql", data=payload, method="POST")
    req.add_header("User-Agent", "xuanc-pixel-stats/1.0")
    req.add_header("Content-Type", "application/json")
    req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    return cal["totalContributions"], days[-21:]


def fetch_events_data():
    events = api_get(f"https://api.github.com/users/{USERNAME}/events/public?per_page=100")
    tz8 = datetime.timezone(datetime.timedelta(hours=8))
    now8 = datetime.datetime.now(tz8)
    today = now8.date()

    # 21-day bucket
    day_counts = {}
    for i in range(21):
        d = (today - datetime.timedelta(days=20 - i)).isoformat()
        day_counts[d] = 0

    buckets = {"morning": 0, "afternoon": 0, "evening": 0, "night": 0}
    last_repo = "Xuanc1120-prog"
    last_date = today.isoformat()
    found_last = False

    for ev in events:
        created = ev.get("created_at", "")
        if not created:
            continue
        dt_utc = datetime.datetime.fromisoformat(created.replace("Z", "+00:00"))
        dt8 = dt_utc.astimezone(tz8)
        d_str = dt8.date().isoformat()
        ev_type = ev.get("type", "")
        weight = 1
        if ev_type == "PushEvent":
            commits = ev.get("payload", {}).get("commits", [])
            weight = max(1, len(commits))

        if d_str in day_counts:
            day_counts[d_str] += weight

        h = dt8.hour
        if 6 <= h < 12:
            buckets["morning"] += weight
        elif 12 <= h < 18:
            buckets["afternoon"] += weight
        elif 18 <= h < 24:
            buckets["evening"] += weight
        else:
            buckets["night"] += weight

        if not found_last and ev_type in ("PushEvent", "CreateEvent", "IssuesEvent", "PullRequestEvent"):
            repo_full = ev.get("repo", {}).get("name", "")
            last_repo = repo_full.split("/")[-1] if "/" in repo_full else repo_full
            last_date = dt8.strftime("%m-%d %H:%M")
            found_last = True

    days = [{"date": k, "contributionCount": v} for k, v in day_counts.items()]
    return days, buckets, last_repo, last_date


def render_svg(is_dark, days, buckets, total_recent, last_repo, last_date):
    bg = "#1E1613" if is_dark else "#FFF8EC"
    dot = "#3A2922" if is_dark else "#EBD4B7"
    ink = "#FFF1DE" if is_dark else "#3B241A"
    sub = "#D4B9A0" if is_dark else "#7A5643"
    muted = "#9E826C" if is_dark else "#A6846E"
    orange = "#FF8559" if is_dark else "#E06338"
    gold = "#FFCB5C" if is_dark else "#D98E24"
    green = "#87D69B" if is_dark else "#4D9464"
    brick = "#5C3D2E" if is_dark else "#E6C39A"
    grid = "#33241D" if is_dark else "#EFE0CB"
    bar_bg = "#33241D" if is_dark else "#EFE0CB"
    area_fill = "#FF8559" if is_dark else "#E06338"
    dot_id = "actDotsD" if is_dark else "actDotsL"

    # Chart geometry (Left 520px)
    x0, y0, cw, ch = 22, 56, 488, 108
    max_val = max([d["contributionCount"] for d in days] + [4])
    n = len(days)
    step_x = cw / max(1, n - 1)

    pts = []
    for i, d in enumerate(days):
        px = round(x0 + i * step_x)
        val = d["contributionCount"]
        py = round(y0 + ch - (val / max_val) * (ch - 14))
        pts.append((px, py, val, d["date"]))

    # Build stepped pixel polyline + area polygon
    poly_parts = []
    for i, (px, py, _, _) in enumerate(pts):
        if i == 0:
            poly_parts.append(f"M{px} {py}")
        else:
            prev_x, prev_y = pts[i - 1][0], pts[i - 1][1]
            mid_x = round((prev_x + px) / 2)
            poly_parts.append(f"H{mid_x} V{py} H{px}")
    line_d = " ".join(poly_parts)
    area_d = f"{line_d} V{y0 + ch} H{x0} Z"

    # Square pixel markers on non-zero peaks
    markers = []
    for px, py, val, _ in pts:
        if val > 0:
            c = gold if val == max_val else orange
            markers.append(f'<rect x="{px - 3}" y="{py - 3}" width="6" height="6" fill="{c}" stroke="{bg}" stroke-width="1"/>')

    # Coding-time distribution bars (Right panel x=546..820)
    total_b = sum(buckets.values())
    if total_b == 0:
        buckets = {"morning": 15, "afternoon": 35, "evening": 35, "night": 15}
        total_b = 100

    labels = [
        ("MORNING", "06-12", buckets["morning"], gold),
        ("AFTERNOON", "12-18", buckets["afternoon"], orange),
        ("EVENING", "18-24", buckets["evening"], green),
        ("MIDNIGHT", "00-06", buckets["night"], orange),
    ]
    top_slot = max(labels, key=lambda item: item[2])[0]
    persona_map = {
        "MORNING": "EARLY BIRD",
        "AFTERNOON": "SUNSET CODER",
        "EVENING": "EVENING BUILDER",
        "MIDNIGHT": "NIGHT OWL",
    }
    persona = persona_map[top_slot]

    time_rows = []
    for idx, (name, hrs, cnt, col) in enumerate(labels):
        ry = 76 + idx * 28
        pct = int(round((cnt / total_b) * 100))
        bar_w = max(8, int(round((pct / 100.0) * 126)))
        time_rows.append(
            f'<text x="546" y="{ry}" class="px-mono" font-size="11.5" font-weight="700" fill="{sub}">{name}</text>'
            f'<rect x="634" y="{ry - 9}" width="126" height="10" fill="{bar_bg}" shape-rendering="crispEdges"/>'
            f'<rect x="634" y="{ry - 9}" width="{bar_w}" height="10" fill="{col}" shape-rendering="crispEdges"/>'
            f'<text x="820" y="{ry}" text-anchor="end" class="px-mono" font-size="11.5" font-weight="700" fill="{ink}">{pct}%</text>'
        )

    first_day = days[0]["date"][5:] if days else ""
    last_day = days[-1]["date"][5:] if days else ""
    safe_repo = html.escape(last_repo[:22])
    safe_date = html.escape(last_date)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="840" height="218" viewBox="0 0 840 218" fill="none">
  <defs>
    <pattern id="{dot_id}" width="16" height="16" patternUnits="userSpaceOnUse">
      <rect x="0" y="0" width="2" height="2" fill="{dot}"/>
    </pattern>
  </defs>
  <style>
    .px-mono {{ font-family: 'JetBrains Mono', 'Fira Code', 'Consolas', 'Courier New', monospace; }}
    .px-sans {{ font-family: 'Segoe UI', 'PingFang SC', 'Microsoft YaHei', sans-serif; }}
  </style>

  <g shape-rendering="crispEdges">
    <rect x="0" y="0" width="840" height="218" fill="{bg}"/>
    <rect x="0" y="0" width="840" height="218" fill="url(#{dot_id})" opacity="0.65"/>

    <rect x="0" y="0" width="840" height="2" fill="{brick}"/>
    <rect x="0" y="0" width="140" height="4" fill="{orange}"/>
    <rect x="546" y="0" width="120" height="4" fill="{gold}"/>
    <rect x="0" y="214" width="840" height="4" fill="{brick}"/>

    <!-- Vertical Divider -->
    <line x1="528" y1="20" x2="528" y2="196" stroke="{brick}" stroke-width="2" stroke-dasharray="4 4"/>

    <!-- Horizontal Chart Gridlines -->
    <line x1="{x0}" y1="{y0}" x2="{x0 + cw}" y2="{y0}" stroke="{grid}" stroke-width="1" stroke-dasharray="3 3"/>
    <line x1="{x0}" y1="{y0 + ch // 2}" x2="{x0 + cw}" y2="{y0 + ch // 2}" stroke="{grid}" stroke-width="1" stroke-dasharray="3 3"/>
    <line x1="{x0}" y1="{y0 + ch}" x2="{x0 + cw}" y2="{y0 + ch}" stroke="{brick}" stroke-width="2"/>

    <!-- Stepped Pixel Area & Curve -->
    <path d="{area_d}" fill="{area_fill}" fill-opacity="0.16"/>
    <path d="{line_d}" stroke="{orange}" stroke-width="2.5" fill="none"/>
    {''.join(markers)}
  </g>

  <!-- Left Header -->
  <text x="20" y="28" class="px-mono" font-size="12.5" font-weight="900" fill="{orange}" letter-spacing="0.8">★ 21-DAY PIXEL ACTIVITY GRAPH</text>
  <text x="510" y="28" text-anchor="end" class="px-mono" font-size="12" font-weight="700" fill="{gold}">RECENT: {total_recent} ACTS</text>
  <text x="20" y="184" class="px-mono" font-size="11" fill="{muted}">{first_day}</text>
  <text x="510" y="184" text-anchor="end" class="px-mono" font-size="11" fill="{muted}">{last_day} (UTC+8)</text>
  <text x="20" y="202" class="px-mono" font-size="11.5" fill="{sub}">LAST ACTIVE: <tspan fill="{green}" font-weight="700">{safe_repo}</tspan>  ·  {safe_date}</text>

  <!-- Right Header: Coding Hours -->
  <text x="546" y="28" class="px-mono" font-size="12.5" font-weight="900" fill="{gold}" letter-spacing="0.8">⏰ CODING RHYTHM</text>
  <text x="546" y="48" class="px-mono" font-size="12" font-weight="700" fill="{green}">TYPE // {persona}</text>
  {''.join(time_rows)}
  <text x="546" y="198" class="px-mono" font-size="11" fill="{muted}">AUTO-SYNCED VIA GITHUB ACTIONS</text>
</svg>
'''


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    days, buckets, last_repo, last_date = fetch_events_data()
    total_recent = sum(d["contributionCount"] for d in days)

    try:
        gql = fetch_graphql_30d()
        if gql:
            _, gql_days = gql
            days = gql_days
            total_recent = sum(d["contributionCount"] for d in days)
    except Exception:
        pass

    for is_dark, name in [(False, "activity-light.svg"), (True, "activity-dark.svg")]:
        svg = render_svg(is_dark, days, buckets, total_recent, last_repo, last_date)
        path = os.path.join(OUT_DIR, name)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(svg)
        print(f"Wrote {path}")


if __name__ == "__main__":
    main()
