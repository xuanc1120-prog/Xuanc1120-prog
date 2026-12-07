#!/usr/bin/env python3
"""
Generate warm 16-bit pixel-art Guestbook notice-board SVGs
(assets/guestbook-light.svg and assets/guestbook-dark.svg)
from GitHub Issues labeled 'guestbook'. Zero external dependencies.
"""

import html
import json
import os
import re
import urllib.request

REPO = os.environ.get("GH_REPO", "xuanc1120-prog/Xuanc1120-prog")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")

DEFAULT_NOTES = [
    {
        "author": "xuanc1120-prog",
        "date": "2026-12-07",
        "msg": "欢迎来到我的像素工坊！点击右上角来贴下你的第一张像素便签吧 ★",
    },
    {
        "author": "xuanc1120-prog",
        "date": "2026-12-07",
        "msg": "最近在研究 Agent 编排与长期泛化记忆，欢迎同好交流想法～",
    },
]


def clean_msg(title, body):
    text = (body or "").strip()
    if not text or text.startswith("把你的留言写在这里"):
        text = re.sub(r"^guestbook\s*[:：]\s*", "", (title or "").strip(), flags=re.I)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > 36:
        text = text[:35] + "…"
    return text or "到此一游 ★"


def fetch_notes():
    url = f"https://api.github.com/repos/{REPO}/issues?labels=guestbook&state=all&per_page=8"
    req = urllib.request.Request(url)
    req.add_header("User-Agent", "xuanc-pixel-guestbook/1.0")
    req.add_header("Accept", "application/vnd.github+json")
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    notes = []
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            issues = json.loads(resp.read().decode("utf-8"))
        for iss in issues:
            if "pull_request" in iss:
                continue
            notes.append({
                "author": iss.get("user", {}).get("login", "guest"),
                "date": (iss.get("created_at", "") or "")[:10],
                "msg": clean_msg(iss.get("title", ""), iss.get("body", "")),
            })
            if len(notes) >= 4:
                break
    except Exception:
        pass

    if not notes:
        return DEFAULT_NOTES
    if len(notes) < 2:
        notes.append(DEFAULT_NOTES[0])
    return notes[:4]


def split_two_lines(text, max_chars=22):
    if len(text) <= max_chars:
        return text, ""
    return text[:max_chars], text[max_chars:max_chars * 2]


def render_svg(is_dark, notes):
    bg = "#1E1613" if is_dark else "#FFF8EC"
    dot = "#3A2922" if is_dark else "#EBD4B7"
    ink = "#FFF1DE" if is_dark else "#3B241A"
    sub = "#D4B9A0" if is_dark else "#6E4F3D"
    muted = "#9E826C" if is_dark else "#A6846E"
    orange = "#FF8559" if is_dark else "#E06338"
    gold = "#FFCB5C" if is_dark else "#D98E24"
    green = "#87D69B" if is_dark else "#4D9464"
    brick = "#5C3D2E" if is_dark else "#E6C39A"
    outline = "#D99A6C" if is_dark else "#4A2E20"
    shadow = "#120C0A" if is_dark else "#E6C59C"
    btn_bg = "#331F1A" if is_dark else "#FFE8D6"
    dot_id = "gbDotsD" if is_dark else "gbDotsL"

    note_palettes_light = [
        ("#FFFDF7", "#E06338"),
        ("#FFF3DC", "#D98E24"),
        ("#EDF7EE", "#4D9464"),
        ("#FFEFE5", "#E06338"),
    ]
    note_palettes_dark = [
        ("#2A1E1A", "#FF8559"),
        ("#302418", "#FFCB5C"),
        ("#1E2920", "#87D69B"),
        ("#2E1F1A", "#FF8559"),
    ]
    pal = note_palettes_dark if is_dark else note_palettes_light

    rows = 1 if len(notes) <= 2 else 2
    height = 148 if rows == 1 else 232

    cards = []
    for idx, note in enumerate(notes[:4]):
        col = idx % 2
        row = idx // 2
        nx = 18 + col * 408
        ny = 52 + row * 84
        card_bg, pin_col = pal[idx % 4]
        author = html.escape("@" + note["author"][:16])
        date = html.escape(note["date"])
        l1, l2 = split_two_lines(note["msg"], 24)
        l1 = html.escape(l1)
        l2 = html.escape(l2)

        cards.append(f'''
    <g shape-rendering="crispEdges">
      <rect x="{nx + 4}" y="{ny + 4}" width="394" height="72" fill="{shadow}"/>
      <rect x="{nx}" y="{ny}" width="394" height="72" fill="{card_bg}" stroke="{outline}" stroke-width="1.5"/>
      <!-- Pixel Push-Pin -->
      <rect x="{nx + 10}" y="{ny - 3}" width="8" height="8" fill="{pin_col}" stroke="{outline}" stroke-width="1"/>
    </g>
    <text x="{nx + 26}" y="{ny + 18}" class="px-mono" font-size="12" font-weight="900" fill="{pin_col}">{author}</text>
    <text x="{nx + 380}" y="{ny + 18}" text-anchor="end" class="px-mono" font-size="11" fill="{muted}">{date}</text>
    <text x="{nx + 16}" y="{ny + 40}" class="px-sans" font-size="13.5" fill="{ink}">{l1}</text>
    <text x="{nx + 16}" y="{ny + 58}" class="px-sans" font-size="13.5" fill="{sub}">{l2}</text>''')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="840" height="{height}" viewBox="0 0 840 {height}" fill="none">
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
    <rect x="0" y="0" width="840" height="{height}" fill="{bg}"/>
    <rect x="0" y="0" width="840" height="{height}" fill="url(#{dot_id})" opacity="0.65"/>

    <rect x="0" y="0" width="840" height="2" fill="{brick}"/>
    <rect x="0" y="0" width="130" height="4" fill="{gold}"/>
    <rect x="0" y="{height - 4}" width="840" height="4" fill="{brick}"/>

    <!-- Pixel CTA Button on Top-Right -->
    <rect x="650" y="14" width="174" height="24" fill="{shadow}"/>
    <rect x="646" y="10" width="174" height="24" fill="{btn_bg}" stroke="{outline}" stroke-width="1.5"/>
  </g>

  <text x="18" y="27" class="px-mono" font-size="12.5" font-weight="900" fill="{gold}" letter-spacing="0.8">📌 TAVERN GUESTBOOK // 冒险者像素留言板</text>
  <text x="733" y="26" text-anchor="middle" class="px-mono" font-size="12" font-weight="900" fill="{orange}">+ 贴一张像素便签 ↗</text>

  {''.join(cards)}
</svg>
'''


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    notes = fetch_notes()
    for is_dark, name in [(False, "guestbook-light.svg"), (True, "guestbook-dark.svg")]:
        svg = render_svg(is_dark, notes)
        path = os.path.join(OUT_DIR, name)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(svg)
        print(f"Wrote {path} ({len(notes)} notes)")


if __name__ == "__main__":
    main()
