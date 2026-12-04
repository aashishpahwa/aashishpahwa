"""Builds every SVG on the profile README, in a light and a dark version.

Run:  python scripts/build.py
Star counts come from the GitHub API (set GITHUB_TOKEN to avoid rate limits).
If the API is unreachable, the counts already in assets/stars.json are reused.
"""

import json
import os
import random
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
USER = "aashishpahwa"

# ------------------------------------------------------------------ pixel font
# 5x7 glyphs. Each char is 5 columns wide, drawn with a 1-column gap.
FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".####"],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."],
    "X": ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "0": [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
    " ": ["....."] * 7,
    ".": [".....", ".....", ".....", ".....", ".....", ".....", "..#.."],
    ",": [".....", ".....", ".....", ".....", ".....", "..#..", ".#..."],
    ":": [".....", "..#..", ".....", ".....", ".....", "..#..", "....."],
    "-": [".....", ".....", ".....", ".###.", ".....", ".....", "....."],
    "+": [".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."],
    "/": ["....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    "@": [".###.", "#...#", "#.###", "#.#.#", "#.###", "#....", ".####"],
    "&": [".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"],
    ">": ["#....", ".#...", "..#..", "...#.", "..#..", ".#...", "#...."],
    "*": [".....", "#.#.#", ".###.", "#####", ".###.", "#.#.#", "....."],
    "'": ["..#..", "..#..", ".....", ".....", ".....", ".....", "....."],
    "·": [".....", ".....", ".....", "..#..", ".....", ".....", "....."],
}


def text_width(text, s):
    return (len(text) * 6 - 1) * s


def pixel_text(text, x, y, s, fill, extra=""):
    """One <path> drawing `text` in the pixel font, each font pixel s units wide."""
    d = []
    for i, ch in enumerate(text.upper()):
        rows = FONT.get(ch, FONT[" "])
        ox = x + i * 6 * s
        for r, row in enumerate(rows):
            c = 0
            while c < 5:  # merge horizontal runs into one rect
                if row[c] == "#":
                    start = c
                    while c < 5 and row[c] == "#":
                        c += 1
                    d.append(f"M{ox + start * s} {y + r * s}h{(c - start) * s}v{s}h-{(c - start) * s}z")
                else:
                    c += 1
    return f'<path d="{"".join(d)}" fill="{fill}"{extra}/>'


def svg(w, h, body, title):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'shape-rendering="crispEdges" role="img" aria-label="{title}"><title>{title}</title>{body}</svg>\n'
    )


SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"

# ------------------------------------------------------------------ palettes
THEMES = {
    "dark": dict(
        sky=["#0a0e22", "#0e1430", "#121a3d", "#17204b", "#1d275a"],
        star="#e9e7ff", orb="#f6efcf", orb_shade="#dcd3a6",
        far="#1a2246", near="#0f1531", win="#ffd36b", win_off="#26305c",
        ground="#090c1c", lane="#39437a", name="#fff4d8", shadow="#ff5c8a",
        sub="#8fd3ff", cloud=None,
        card_bg="#0f1430", card_edge="#2b3566", card_text="#c9cfee", card_title="#fff4d8",
        accent="#ff5c8a", muted="#7d86b8", chip_bg="#141b3d",
    ),
    "light": dict(
        sky=["#8ecfff", "#a3d9ff", "#b9e2ff", "#cfebff", "#e4f4ff"],
        star=None, orb="#ffcd3c", orb_shade="#ffb21f",
        far="#b6c3e6", near="#7b8cc2", win="#fff1b8", win_off="#9fafd9",
        ground="#56659a", lane="#e9edff", name="#161a36", shadow="#ff5c8a",
        sub="#2347b8", cloud="#ffffff",
        card_bg="#ffffff", card_edge="#c9d3ee", card_text="#3b4266", card_title="#161a36",
        accent="#e0336a", muted="#6c76a3", chip_bg="#f2f5ff",
    ),
}

# ------------------------------------------------------------------ header
W, H = 960, 320
GROUND_Y = 272


def sprite(frame, px, color):
    """A tiny walking person. Returns rects for an 8x12 sprite."""
    pal = {"H": "#2a1b14", "S": "#c98d63", "E": "#2a1b14", "T": color, "P": "#2b3566", "G": "#e8ecff"}
    top = [
        "..HHHH..",
        ".HHHHHH.",
        ".HSSSSH.",
        ".GEGGEG.",
        ".SSSSSS.",
        "..SSSS..",
        ".TTTTTT.",
        "TTTTTTTT",
        "S.TTTT.S",
        "..PPPP..",
    ]
    legs = [["..P..P..", ".PP..PP."], ["...PP...", "...PP..."]][frame]
    out = []
    for r, row in enumerate(top + legs):
        for c, ch in enumerate(row):
            if ch != ".":
                out.append(f'<rect x="{c * px}" y="{r * px}" width="{px}" height="{px}" fill="{pal[ch]}"/>')
    return "".join(out)


def header(theme):
    t = THEMES[theme]
    rnd = random.Random(7)
    b = []
    band = GROUND_Y // len(t["sky"])
    for i, c in enumerate(t["sky"]):
        b.append(f'<rect x="0" y="{i * band}" width="{W}" height="{band + 1}" fill="{c}"/>')

    if t["star"]:
        for _ in range(46):
            x, y = rnd.randrange(0, W, 4), rnd.randrange(8, 170, 4)
            s = rnd.choice([2, 2, 4])
            dur = rnd.uniform(2.2, 5.0)
            b.append(
                f'<rect x="{x}" y="{y}" width="{s}" height="{s}" fill="{t["star"]}">'
                f'<animate attributeName="opacity" values="1;0.15;1" dur="{dur:.1f}s" '
                f'begin="{rnd.uniform(0, 4):.1f}s" repeatCount="indefinite"/></rect>'
            )
        # shooting star every 9s
        b.append(
            f'<g opacity="0"><rect x="0" y="0" width="28" height="2" fill="{t["star"]}"/>'
            f'<rect x="-12" y="0" width="12" height="2" fill="{t["star"]}" opacity=".4"/>'
            '<animateTransform attributeName="transform" type="translate" values="120,30;420,110" '
            'keyTimes="0;1" dur="9s" repeatCount="indefinite"/>'
            '<animate attributeName="opacity" values="0;0;1;0;0" keyTimes="0;0.86;0.9;0.96;1" dur="9s" '
            'repeatCount="indefinite"/></g>'
        )

    # moon or sun: a stepped pixel disc
    cx, cy, R, p = 842, 66, 28, 4
    for yy in range(-R, R, p):
        for xx in range(-R, R, p):
            if (xx + p / 2) ** 2 + (yy + p / 2) ** 2 <= R * R:
                shade = theme == "dark" and (xx, yy) in {(-12, -8), (-8, -8), (4, 8), (8, 8), (8, 4), (-4, 12)}
                b.append(f'<rect x="{cx + xx}" y="{cy + yy}" width="{p}" height="{p}" '
                         f'fill="{t["orb_shade"] if shade else t["orb"]}"/>')

    if t["cloud"]:
        for i, (y, w, dur) in enumerate([(28, 96, 70), (92, 64, 95), (150, 120, 120)]):
            cl = (f'<rect x="0" y="8" width="{w}" height="12"/><rect x="12" y="0" width="{w // 2}" height="8"/>'
                  f'<rect x="{w // 3}" y="-6" width="{w // 3}" height="6"/>')
            start = -w - 40 + i * 380
            b.append(
                f'<g fill="{t["cloud"]}" opacity=".95">{cl}'
                f'<animateTransform attributeName="transform" type="translate" from="{start},{y}" '
                f'to="{start + W + w + 80},{y}" dur="{dur}s" repeatCount="indefinite"/></g>'
            )

    # far skyline
    x = 0
    while x < W:
        w = rnd.choice([40, 48, 56, 64])
        h = rnd.randrange(64, 124, 4)
        b.append(f'<rect x="{x}" y="{GROUND_Y - h}" width="{w}" height="{h}" fill="{t["far"]}"/>')
        x += w
    # near skyline with windows
    x = -8
    while x < W:
        w = rnd.choice([48, 56, 64, 72, 80])
        h = rnd.randrange(44, 100, 4)
        top = GROUND_Y - h
        b.append(f'<rect x="{x}" y="{top}" width="{w}" height="{h}" fill="{t["near"]}"/>')
        if rnd.random() < 0.35:  # antenna
            b.append(f'<rect x="{x + w // 2}" y="{top - 12}" width="4" height="12" fill="{t["near"]}"/>')
            b.append(f'<rect x="{x + w // 2}" y="{top - 16}" width="4" height="4" fill="{t["shadow"]}">'
                     f'<animate attributeName="opacity" values="1;0;1" dur="1.6s" repeatCount="indefinite"/></rect>')
        for wy in range(top + 8, GROUND_Y - 10, 14):
            for wx in range(x + 8, x + w - 10, 12):
                lit = rnd.random() < 0.55
                rect = f'<rect x="{wx}" y="{wy}" width="6" height="8" fill="{t["win"] if lit else t["win_off"]}"'
                if lit and rnd.random() < 0.08:
                    rect += (f'><animate attributeName="fill" values="{t["win"]};{t["win_off"]};{t["win"]}" '
                             f'dur="{rnd.uniform(4, 9):.1f}s" begin="{rnd.uniform(0, 5):.1f}s" '
                             f'repeatCount="indefinite" calcMode="discrete"/></rect>')
                else:
                    rect += "/>"
                b.append(rect)
        x += w + rnd.choice([0, 4, 8])

    # street
    b.append(f'<rect x="0" y="{GROUND_Y}" width="{W}" height="{H - GROUND_Y}" fill="{t["ground"]}"/>')
    for lx in range(0, W, 40):
        b.append(f'<rect x="{lx}" y="{GROUND_Y + 28}" width="20" height="4" fill="{t["lane"]}"/>')

    # walker
    px = 2
    b.append(
        f'<g><g>{sprite(0, px, t["shadow"])}'
        '<animate attributeName="opacity" values="1;0" dur="0.5s" calcMode="discrete" repeatCount="indefinite"/></g>'
        f'<g opacity="0">{sprite(1, px, t["shadow"])}'
        '<animate attributeName="opacity" values="0;1" dur="0.5s" calcMode="discrete" repeatCount="indefinite"/></g>'
        f'<animateTransform attributeName="transform" type="translate" from="-24,{GROUND_Y - 4}" '
        f'to="{W + 24},{GROUND_Y - 4}" dur="26s" repeatCount="indefinite"/></g>'
    )

    # name + subtitle
    name, s = "AASHISH PAHWA", 7
    nx = (W - text_width(name, s)) // 2
    b.append(pixel_text(name, nx + 4, 44 + 4, s, t["shadow"]))
    b.append(pixel_text(name, nx, 44, s, t["name"]))
    sub, s2 = "FOUNDER OF KOSO.AI & FEEDOUGH", 3
    sw = text_width(sub, s2)
    sx = (W - sw) // 2
    b.append(f'<clipPath id="type"><rect x="{sx}" y="110" width="0" height="24">'
             f'<animate attributeName="width" values="0;{sw + 12}" dur="2.4s" begin="0.4s" fill="freeze" '
             f'calcMode="discrete" keyTimes="0;1"/></rect></clipPath>')
    # typewriter: reveal one char at a time
    steps = len(sub)
    vals = ";".join(str(int((i / steps) * (sw + 12))) for i in range(steps + 1))
    b[-1] = (f'<clipPath id="type"><rect x="{sx}" y="110" width="0" height="24">'
             f'<animate attributeName="width" values="{vals}" dur="2.4s" begin="0.4s" fill="freeze" '
             f'calcMode="discrete"/></rect></clipPath>')
    b.append(f'<g clip-path="url(#type)">{pixel_text(sub, sx, 112, s2, t["sub"])}</g>')
    b.append(f'<rect x="{sx + sw + 6}" y="112" width="9" height="21" fill="{t["sub"]}">'
             '<animate attributeName="opacity" values="1;0" dur="1s" calcMode="discrete" repeatCount="indefinite"/></rect>')
    return svg(W, H, "".join(b), "Aashish Pahwa, founder of Koso.ai and Feedough")


# ------------------------------------------------------------------ section titles
def section(label, theme):
    t = THEMES[theme]
    s = 3
    body = [pixel_text(">", 4, 9, s, t["accent"]), pixel_text(label, 28, 9, s, t["card_title"])]
    x0 = 28 + text_width(label, s) + 18
    for x in range(x0, 956, 12):
        body.append(f'<rect x="{x}" y="19" width="6" height="3" fill="{t["card_edge"]}"/>')
    return svg(960, 40, "".join(body), label.title())


# ------------------------------------------------------------------ project cards
LANG_COLORS = {"TypeScript": "#3178c6", "Python": "#3572A5", "JavaScript": "#f1e05a"}


def wrap(text, limit):
    lines, cur = [], ""
    for word in text.split():
        if len(cur) + len(word) + 1 > limit and cur:
            lines.append(cur)
            cur = word
        else:
            cur = f"{cur} {word}".strip()
    lines.append(cur)
    return lines


def card(p, theme, stars):
    t = THEMES[theme]
    cw, ch = 470, 190
    b = [
        f'<rect x="4" y="4" width="{cw - 8}" height="{ch - 8}" fill="{t["card_bg"]}"/>',
        # pixel border: straight edges with notched corners
        f'<path d="M8 0h{cw - 16}v4H8zM8 {ch - 4}h{cw - 16}v4H8zM0 8h4v{ch - 16}H0zM{cw - 4} 8h4v{ch - 16}h-4z'
        f'M4 4h4v4H4zM{cw - 8} 4h4v4h-4zM4 {ch - 8}h4v4H4zM{cw - 8} {ch - 8}h4v4h-4z" fill="{t["card_edge"]}"/>',
        f'<rect x="4" y="4" width="{cw - 8}" height="6" fill="{p["color"]}"/>',
        pixel_text(p["title"], 26, 30, 3, t["card_title"]),
    ]
    tag = p["tag"]
    tw = text_width(tag, 2) + 16
    b.append(f'<rect x="{cw - 26 - tw}" y="28" width="{tw}" height="24" fill="{p["color"]}"/>')
    b.append(pixel_text(tag, cw - 26 - tw + 8, 33, 2, "#ffffff"))
    for i, line in enumerate(wrap(p["desc"], 54)[:3]):
        b.append(f'<text x="26" y="{86 + i * 22}" font-family="{SANS}" font-size="15" '
                 f'fill="{t["card_text"]}" shape-rendering="auto">{line}</text>')
    fy = ch - 26
    b.append(f'<rect x="26" y="{fy - 10}" width="10" height="10" fill="{LANG_COLORS.get(p["lang"], t["muted"])}"/>')
    b.append(f'<text x="44" y="{fy}" font-family="{SANS}" font-size="13" fill="{t["muted"]}" '
             f'shape-rendering="auto">{p["lang"]}</text>')
    right = p.get("site", "")
    if p.get("repo"):
        n = stars.get(p["repo"], 0)
        right = f"★ {n}" + (f"  ·  {right}" if right else "")
    b.append(f'<text x="{cw - 26}" y="{fy}" text-anchor="end" font-family="{SANS}" font-size="13" '
             f'fill="{t["muted"]}" shape-rendering="auto">{right}</text>')
    return svg(cw, ch, "".join(b), p["title"].title())


PROJECTS = [
    dict(slug="svg-logo-generator", title="SVG LOGO GENERATOR", tag="LIVE", color="#7c5cff",
         repo="svg-logo-generator", site="svglogogenerator.com", lang="TypeScript",
         desc="Describe your company, get an AI logo, download it as a clean, editable SVG. "
              "Also image to SVG, icons, favicons, patterns and QR codes."),
    dict(slug="okom", title="OKOM", tag="BETA", color="#ff5c8a",
         repo="okom-ai", site="okom.ai", lang="Python",
         desc="Cold outreach run by agents. Describe a campaign in plain words and an agent "
              "builds it as an editable flowchart, then a worker runs it."),
    dict(slug="reel-transcriber", title="REEL TRANSCRIBER", tag="OSS", color="#22b573",
         repo="instagram-reel-transcriber", lang="Python",
         desc="Self-hosted Instagram Reel transcriber. Downloads Reels, transcribes them "
              "locally with Whisper, shows likes and comments alongside."),
    dict(slug="ai-news-daily", title="AI NEWS DAILY", tag="DAILY", color="#ff9f1c",
         repo="Horizon", site="live digest", lang="Python",
         desc="About a hundred AI sources read, scored and filtered every morning, "
              "then published as one short digest. Runs on GitHub Actions."),
]

# ------------------------------------------------------------------ inventory
STACK = ["TYPESCRIPT", "PYTHON", "REACT", "NODE.JS", "FASTAPI", "POSTGRES", "SUPABASE",
         "CLAUDE CODE", "MCP", "WHISPER", "GITHUB ACTIONS", "WORDPRESS"]


def inventory(theme):
    t = THEMES[theme]
    s, pad, gap, rowh = 2, 12, 10, 34
    x, y, b = 0, 0, []
    for item in STACK:
        w = text_width(item, s) + pad * 2
        if x + w > 960:
            x, y = 0, y + rowh + gap
        b.append(f'<rect x="{x}" y="{y}" width="{w}" height="{rowh}" fill="{t["chip_bg"]}"/>')
        b.append(f'<path d="M{x} {y}h{w}v2H{x}zM{x} {y + rowh - 2}h{w}v2H{x}zM{x} {y}h2v{rowh}h-2zM{x + w - 2} {y}h2v{rowh}h-2z" '
                 f'fill="{t["card_edge"]}"/>')
        b.append(pixel_text(item, x + pad, y + 10, s, t["card_text"]))
        x += w + gap
    return svg(960, y + rowh, "".join(b), "Tools I use")


# ------------------------------------------------------------------ footer
def footer(theme):
    t = THEMES[theme]
    b = [f'<rect x="0" y="40" width="960" height="40" fill="{t["ground"]}"/>']
    for lx in range(0, 960, 40):
        b.append(f'<rect x="{lx}" y="58" width="20" height="4" fill="{t["lane"]}"/>')
    msg = "THANKS FOR VISITING. SEE YOU NEXT LEVEL!"
    b.append(pixel_text(msg, (960 - text_width(msg, 2)) // 2, 10, 2, t["muted"]))
    b.append(
        f'<g><g>{sprite(0, 2, t["shadow"])}'
        '<animate attributeName="opacity" values="1;0" dur="0.5s" calcMode="discrete" repeatCount="indefinite"/></g>'
        f'<g opacity="0">{sprite(1, 2, t["shadow"])}'
        '<animate attributeName="opacity" values="0;1" dur="0.5s" calcMode="discrete" repeatCount="indefinite"/></g>'
        '<animateTransform attributeName="transform" type="translate" from="984,36" to="-24,36" '
        'dur="20s" repeatCount="indefinite"/></g>'
    )
    return svg(960, 80, "".join(b), "Thanks for visiting")


# ------------------------------------------------------------------ stars
def fetch_stars():
    cache = ASSETS / "stars.json"
    old = json.loads(cache.read_text()) if cache.exists() else {}
    stars = dict(old)
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-readme-build"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    for p in PROJECTS:
        if not p.get("repo"):
            continue
        try:
            req = urllib.request.Request(f"https://api.github.com/repos/{USER}/{p['repo']}", headers=headers)
            with urllib.request.urlopen(req, timeout=15) as r:
                stars[p["repo"]] = json.load(r)["stargazers_count"]
        except Exception as e:  # keep the cached count
            print(f"stars for {p['repo']}: {e}")
    cache.write_text(json.dumps(stars, indent=2, sort_keys=True) + "\n")
    return stars


def main():
    ASSETS.mkdir(exist_ok=True)
    stars = fetch_stars()
    for theme in THEMES:
        out = {
            f"header-{theme}.svg": header(theme),
            f"inventory-{theme}.svg": inventory(theme),
            f"footer-{theme}.svg": footer(theme),
        }
        for key, label in [("player", "PLAYER 1"), ("quests", "MAIN QUESTS"),
                           ("loot", "THINGS I SHIPPED"), ("inventory", "INVENTORY")]:
            out[f"title-{key}-{theme}.svg"] = section(label, theme)
        for p in PROJECTS:
            out[f"card-{p['slug']}-{theme}.svg"] = card(p, theme, stars)
        for name, content in out.items():
            (ASSETS / name).write_text(content, encoding="utf-8", newline="\n")
    print("built", len(list(ASSETS.glob("*.svg"))), "svgs")


if __name__ == "__main__":
    main()
