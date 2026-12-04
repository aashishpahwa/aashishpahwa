"""Builds the profile README's SVGs in aashishpahwa.com's look: Anton headings, Inter text,
cream panels with a hard ink shadow, lime accents. Light and dark versions of each.

The header (assets/header.gif) is filmed from the town itself: see scripts/capture-header.js.

Run:  pip install fonttools brotli && python scripts/build.py
Star counts come from the GitHub API (set GITHUB_TOKEN to avoid rate limits). If the API
can't be reached, the counts in assets/stars.json are reused.
"""

import base64
import io
import json
import os
import urllib.request
from html import escape
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FONTS = ASSETS / "fonts"
USER = "aashishpahwa"

INK = "#0f1f1a"
CREAM = "#f5f2ea"
LIME = "#c9f558"

THEMES = {
    # light: GitHub's white page. dark: GitHub's #0d1117 page.
    "light": dict(head=INK, sub="#3d4a45", rule=INK, panel=CREAM, panel_text=INK, panel_muted="#55625c",
                  shadow=INK, edge=INK),
    "dark": dict(head=CREAM, sub="#b9c2bd", rule=CREAM, panel="#14211c", panel_text=CREAM, panel_muted="#a3ada8",
                 shadow=LIME, edge="#2d3b36"),
}


# ------------------------------------------------------------------ fonts
def font_face(family, file, text, weight="400"):
    """@font-face carrying only the glyphs in `text`, so each SVG stays a few KB."""
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga"]
    font = TTFont(FONTS / file, recalcTimestamp=False)  # keep output identical run to run
    sub = subset.Subsetter(opts)
    sub.populate(text=text + " ")
    sub.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff2"
    font.save(buf)
    b64 = base64.b64encode(buf.getvalue()).decode()
    return (f"@font-face{{font-family:'{family}';font-weight:{weight};"
            f"src:url(data:font/woff2;base64,{b64}) format('woff2')}}")


def svg(w, h, body, title, anton="", inter=""):
    faces = []
    if anton:
        faces.append(font_face("Anton", "anton-latin.woff2", anton))
    if inter:
        faces.append(font_face("Inter", "inter-latin.woff2", inter, "400 600"))
    style = f"<style>{''.join(faces)}</style>" if faces else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'role="img" aria-label="{escape(title)}"><title>{escape(title)}</title>{style}{body}</svg>\n')


A = "font-family=\"Anton,Impact,'Arial Narrow',sans-serif\""
I = "font-family=\"Inter,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif\""


def panel(x, y, w, h, t, shadow=5):
    """The site's button: flat panel, 2px ink edge, hard offset shadow."""
    return (f'<rect x="{x + shadow}" y="{y + shadow}" width="{w}" height="{h}" fill="{t["shadow"]}"/>'
            f'<rect x="{x + 1}" y="{y + 1}" width="{w - 2}" height="{h - 2}" fill="{t["panel"]}" '
            f'stroke="{t["edge"]}" stroke-width="2"/>')


# ------------------------------------------------------------------ section titles
def section(label, kicker, theme):
    t = THEMES[theme]
    body = (f'<text x="0" y="22" {I} font-size="12" font-weight="600" letter-spacing="2.4" fill="{t["sub"]}">'
            f'{escape(kicker.upper())}</text>'
            f'<text x="0" y="66" {A} font-size="40" fill="{t["head"]}">{escape(label.upper())}</text>'
            + (f'<rect x="3" y="83" width="56" height="8" fill="{INK}"/>' if theme == "light" else "")
            + f'<rect x="0" y="80" width="56" height="8" fill="{LIME}"/>')
    return svg(960, 96, body, label.title(), anton=label.upper(), inter=kicker.upper())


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
    cw, ch = 470, 236
    b = [panel(0, 0, cw - 8, ch - 8, t, shadow=7)]
    b.append(f'<text x="24" y="58" {A} font-size="34" fill="{t["panel_text"]}">{escape(p["title"].upper())}</text>')
    tag = p["tag"].upper()
    tw = len(tag) * 9 + 18
    tx = cw - 8 - 24 - tw
    b.append(f'<rect x="{tx}" y="24" width="{tw}" height="24" fill="{LIME}" stroke="{INK}" stroke-width="2"/>')
    b.append(f'<text x="{tx + tw / 2}" y="40.5" text-anchor="middle" {I} font-size="11" font-weight="600" '
             f'letter-spacing="1.6" fill="{INK}">{tag}</text>')
    lines = wrap(p["desc"], 42)[:3]
    for i, line in enumerate(lines):
        b.append(f'<text x="24" y="{98 + i * 26}" {I} font-size="18" fill="{t["panel_text"]}">{escape(line)}</text>')
    fy = ch - 8 - 26
    b.append(f'<rect x="24" y="{fy - 11}" width="12" height="12" fill="{LANG_COLORS.get(p["lang"], LIME)}" '
             f'stroke="{INK}" stroke-width="1.5"/>')
    b.append(f'<text x="44" y="{fy}" {I} font-size="13" font-weight="600" letter-spacing="1.2" '
             f'fill="{t["panel_muted"]}">{p["lang"].upper()}</text>')
    right = p.get("site", "").upper()
    n = stars.get(p.get("repo", ""), 0)
    if n >= 3:  # a zero next to a fresh repo reads worse than no count
        right = f"★ {n}" + (f"   {right}" if right else "")
    b.append(f'<text x="{cw - 8 - 24}" y="{fy}" text-anchor="end" {I} font-size="13" font-weight="600" '
             f'letter-spacing="1.2" fill="{t["panel_muted"]}">{escape(right)}</text>')
    inter_text = tag + p["desc"] + p["lang"].upper() + right
    return svg(cw, ch, "".join(b), p["title"], anton=p["title"].upper(), inter=inter_text)


PROJECTS = [
    dict(slug="svg-logo-generator", title="SVG Logo Generator", tag="Live",
         repo="svg-logo-generator", site="svglogogenerator.com", lang="TypeScript",
         desc="Describe your company, get an AI logo, and download it as a clean, editable SVG."),
    dict(slug="okom", title="Okom", tag="Beta",
         repo="okom-ai", site="okom.ai", lang="Python",
         desc="Cold outreach run by agents. Describe a campaign and an agent builds it as a flowchart you can edit."),
    dict(slug="reel-transcriber", title="Reel Transcriber", tag="Open source",
         repo="instagram-reel-transcriber", lang="Python",
         desc="Download Instagram Reels and transcribe them on your own machine with Whisper."),
    dict(slug="ideation-box", title="Ideation Box", tag="Open source",
         repo="ideation-box", lang="JavaScript",
         desc="Drop a Reel or TikTok link on a whiteboard and get its frames, transcript and pacing. Runs on your PC."),
]

# ------------------------------------------------------------------ toolkit chips
STACK = ["TypeScript", "Python", "React", "Node.js", "FastAPI", "Postgres", "Supabase",
         "Claude Code", "MCP", "Whisper", "GitHub Actions", "WordPress"]


def toolkit(theme):
    t = THEMES[theme]
    h, gap, b = 40, 14, []
    x = y = 0
    for item in STACK:
        label = item.upper()
        w = int(len(label) * 9.6) + 30
        if x + w + 4 > 960:
            x, y = 0, y + h + gap
        b.append(panel(x, y, w, h, t, shadow=4))
        b.append(f'<text x="{x + w / 2}" y="{y + 25}" text-anchor="middle" {I} font-size="13" font-weight="600" '
                 f'letter-spacing="1.6" fill="{t["panel_text"]}">{escape(label)}</text>')
        x += w + gap
    return svg(960, y + h + 6, "".join(b), "Tools I use", inter="".join(STACK).upper())


# ------------------------------------------------------------------ call to action
def cta(theme):
    t = THEMES[theme]
    label, sub = "BOOK A CALL", "koso.ai/book  ·  no slides, promise"
    b = [f'<rect x="7" y="7" width="952" height="76" fill="{INK if theme == "light" else CREAM}"/>',
         f'<rect x="1" y="1" width="950" height="74" fill="{LIME}" stroke="{INK}" stroke-width="2"/>',
         f'<text x="476" y="38" text-anchor="middle" {A} font-size="28" fill="{INK}">{label}</text>',
         f'<text x="476" y="60" text-anchor="middle" {I} font-size="14" fill="{INK}">{escape(sub)}</text>']
    return svg(960, 84, "".join(b), "Book a call at koso.ai/book", anton=label, inter=sub)


# ------------------------------------------------------------------ stars
def fetch_stars():
    cache = ASSETS / "stars.json"
    stars = json.loads(cache.read_text()) if cache.exists() else {}
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-readme-build"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    for p in PROJECTS:
        try:
            req = urllib.request.Request(f"https://api.github.com/repos/{USER}/{p['repo']}", headers=headers)
            with urllib.request.urlopen(req, timeout=15) as r:
                stars[p["repo"]] = json.load(r)["stargazers_count"]
        except Exception as e:  # keep the cached count
            print(f"stars for {p['repo']}: {e}")
    cache.write_text(json.dumps(stars, indent=2, sort_keys=True) + "\n")
    return stars


SECTIONS = [
    ("who", "Who I am", "Hi, I'm Aashish"),
    ("run", "What I run", "Day jobs"),
    ("shipped", "Things I shipped", "Open source and live"),
    ("toolkit", "My toolkit", "What I build with"),
]


def main():
    stars = fetch_stars()
    for old in ASSETS.glob("*.svg"):
        old.unlink()
    for theme in THEMES:
        out = {f"toolkit-{theme}.svg": toolkit(theme), f"cta-{theme}.svg": cta(theme)}
        for key, label, kicker in SECTIONS:
            out[f"title-{key}-{theme}.svg"] = section(label, kicker, theme)
        for p in PROJECTS:
            out[f"card-{p['slug']}-{theme}.svg"] = card(p, theme, stars)
        for name, content in out.items():
            (ASSETS / name).write_text(content, encoding="utf-8", newline="\n")
    print("built", len(list(ASSETS.glob("*.svg"))), "svgs")


if __name__ == "__main__":
    main()
