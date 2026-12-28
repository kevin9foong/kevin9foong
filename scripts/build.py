"""Draws every image in assets/ for the profile README, in light and dark.

Needs fonttools (`pip install fonttools`). Run `python3 scripts/build.py`.
Add `--stats` to refresh the public GitHub totals first, using the GitHub CLI.
"""
import json, math, re, subprocess, sys, tempfile
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

HERE = Path(__file__).parent
OUT = HERE.parent / "assets"
FONT_URL = "https://raw.githubusercontent.com/google/fonts/main/ofl/schibstedgrotesk/SchibstedGrotesk%5Bwght%5D.ttf"

THEMES = {
    "light": dict(ink="#1f2328", soft="#59636e", tile="#ffffff", line="#d8dee4", cool="#2f7fd6", mid="#8a63d2", warm="#e8506a", glow="#f0883e", aws="#252f3e", docker="#3a4d54"),
    "dark": dict(ink="#f0f6fc", soft="#9198a1", tile="#151b23", line="#30363d", cool="#58a6ff", mid="#a78bfa", warm="#ff7b8a", glow="#ffb27a", aws="#f0f6fc", docker="#8fb3c0"),
}
STILL = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


# Text is drawn as outlines, because an SVG inside an <img> cannot load a font.
def load_fonts():
    path = Path(tempfile.gettempdir()) / "schibsted-grotesk.ttf"
    if not path.exists():
        subprocess.run(["curl", "-sfL", "-o", path, FONT_URL], check=True)
    return {w: instantiateVariableFont(TTFont(path), {"wght": w}) for w in (400, 500, 600)}


FONTS = load_fonts()


def text(string, x, y, size, fill, weight=400, anchor="start", track=0.0):
    font = FONTS[weight]
    glyphs, cmap, scale = font.getGlyphSet(), font.getBestCmap(), size / font["head"].unitsPerEm
    names = [cmap[ord(c)] for c in string]
    width = sum(glyphs[n].width * scale + track * size for n in names)
    cursor = x - {"start": 0, "middle": width / 2, "end": width}[anchor]
    pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    for name in names:
        glyphs[name].draw(TransformPen(pen, (scale, 0, 0, -scale, cursor, y)))
        cursor += glyphs[name].width * scale + track * size
    return f'<path fill="{fill}" d="{pen.getCommands()}"/>', width


def label(*args, **kwargs):
    return text(*args, **kwargs)[0]


def svg(width, height, style, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" fill="none">'
            f"<style>{style}{STILL}</style>{body}</svg>\n")


def still(image):
    """Drops all animation, and the parts that are only visible while they move."""
    image = re.sub(r'<(path|rect) class="(light|a ring)"[^>]*/>', "", image)
    image = re.sub(r' style="animation-delay:[^"]*"', "", image)
    stroke = ".draw{stroke:url(#s);stroke-width:1.25}" if "url(#s)" in image else ""
    return re.sub(r"<style>.*?</style>", f"<style>{stroke}</style>" if stroke else "", image, flags=re.S)


def logo_parts(name):
    source = re.sub(r"<title>.*?</title>|<\?xml.*?\?>", "", (HERE / "logos" / f"{name}.svg").read_text())
    box = [float(n) for n in re.search(r'viewBox="([^"]+)"', source)[1].split()]
    return box, re.search(r"<svg[^>]*>(.*)</svg>", source, re.S)[1].strip()


def place(name, x, y, size, inner=None, attrs=""):
    box, body = logo_parts(name)
    return f'<g transform="translate({x:g} {y:g}) scale({size / box[2]:.4f})"{attrs}>{inner or body}</g>'


# Hero: strands run in from the left, weave into a heart, and leave on the right.
def strand(k, layout):
    cx, cy, size, floor, width, spread = (layout[n] for n in ("cx", "cy", "size", "floor", "width", "spread"))
    scale = size / 17 * (1 + k * 0.034)
    heart = []
    for i in range(121):
        t = math.pi * 0.93 * (1 - 2 * i / 120)
        heart.append((cx + scale * 16 * math.sin(t) ** 3,
                      cy - scale * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))))

    def bezier(p0, p1, p2, p3, steps):
        for i in range(steps):
            t = i / steps
            yield tuple((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * d for a, b, c, d in zip(p0, p1, p2, p3))

    sway = math.sin(k * 0.55) * spread * 1.2
    start, end = heart[0], heart[-1]
    into = list(bezier((-20, floor + k * spread + sway), (cx * 0.42, floor - 46 + k * spread * 0.4), (start[0] - size * 1.15, start[1] + size * 0.72), start, 70))
    away = list(bezier(end, (end[0] + size * 1.05, end[1] + size * 0.7), (width - size * 0.7, floor - 8 - k * spread * 0.6), (width + 20, floor - 22 - k * spread * 1.5 - sway), 50))
    points = into + heart + away[1:]
    for _ in range(14):
        points = [points[0]] + [tuple((a + 2 * b + c) / 4 for a, b, c in zip(*trio)) for trio in zip(points, points[1:], points[2:])] + [points[-1]]
    points = points[::2] + [points[-1]]
    d = f"M{points[0][0]:.1f} {points[0][1]:.1f}"
    for (x0, y0), (x1, y1) in zip(points[1:], points[2:]):
        d += f"Q{x0:.1f} {y0:.1f} {(x0 + x1) / 2:.1f} {(y0 + y1) / 2:.1f}"
    return d


HEROES = {
    "wide": dict(width=846, height=300, cx=606, cy=118, size=98, floor=250, spread=4.6, count=8, title=68, title_at=(0, 104), sub=22, sub_at=(1, 146), leading=30),
    "narrow": dict(width=360, height=330, cx=232, cy=176, size=68, floor=300, spread=3.2, count=7, title=46, title_at=(0, 46), sub=18, sub_at=(1, 80), leading=25),
}


def hero(layout, theme):
    width, height, count = layout["width"], layout["height"], layout["count"]
    origin = f'{layout["cx"]}px {layout["cy"]}px'
    lines, lights = [], []
    for k in range(-count, count + 1):
        d = strand(k, layout)
        faint = 0.85 - 0.6 * abs(k) / count
        lines.append(f'<g class="beat" style="animation-delay:{3 + abs(k) * 0.05:.2f}s"><path class="draw" pathLength="1" style="animation-delay:{(k + count) * 0.045:.2f}s" stroke-opacity="{faint:.2f}" d="{d}"/></g>')
        if k % 4 == 0:
            lights.append(f'<path class="light" pathLength="100" style="animation-delay:{3 + (k + count) * 0.62:.2f}s" d="{d}"/>')
    title, title_width = text("Hi there!", *layout["title_at"], layout["title"], theme["ink"], 600, track=-0.03)
    x, y = layout["title_at"]
    hand = layout["title"] * 0.86
    hand_x, hand_y = x + title_width + layout["title"] * 0.16, y - hand * 0.84
    wave = f'<g class="wave" style="transform-origin:{hand_x + hand * 0.7:.0f}px {hand_y + hand * 0.85:.0f}px">{place("wave", hand_x, hand_y, hand)}</g>'
    sx, sy = layout["sub_at"]
    subs = label("Welcome to my profile.", sx, sy, layout["sub"], theme["soft"]) + label("Open source at heart.", sx, sy + layout["leading"], layout["sub"], theme["soft"])
    style = (
        ".draw{stroke:url(#s);stroke-width:1.25;stroke-dasharray:1 1;animation:draw 2.6s cubic-bezier(.45,0,.15,1) backwards}"
        "@keyframes draw{from{stroke-dashoffset:1}}"
        f".beat{{transform-origin:{origin};animation:beat 5s ease-in-out infinite}}"
        "@keyframes beat{0%,24%,100%{transform:scale(1)}7%{transform:scale(1.035)}12%{transform:scale(1.008)}17%{transform:scale(1.024)}}"
        f".light{{stroke:{theme['glow']};stroke-width:1.8;stroke-linecap:round;stroke-dasharray:2.5 97.5;stroke-dashoffset:2.5;opacity:0;animation:light 9s linear infinite}}"
        "@keyframes light{0%{stroke-dashoffset:2.5;opacity:0}8%{opacity:.9}62%{opacity:.9}70%,100%{stroke-dashoffset:-97.5;opacity:0}}"
        ".wave{animation:wave 1.5s ease-in-out .5s 2}"
        "@keyframes wave{0%,100%{transform:rotate(0)}20%,60%{transform:rotate(14deg)}40%,80%{transform:rotate(-9deg)}}"
    )
    stop = lambda at, color, opacity: f'<stop offset="{at}" stop-color="{color}" stop-opacity="{opacity}"/>'
    at = lambda offset: round((layout["cx"] + offset * layout["size"]) / width, 3)
    gradient = (f'<defs><linearGradient id="s" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{width}" y2="0">'
                + stop(0, theme["cool"], 0) + stop(0.12, theme["cool"], 0.8) + stop(at(-1.3), theme["cool"], 1) + stop(at(-0.35), theme["mid"], 1)
                + stop(at(0.45), theme["warm"], 1) + stop(at(1.25), theme["glow"], 1) + stop(1, theme["glow"], 0) + "</linearGradient></defs>")
    return svg(width, height, style, gradient + "".join(lines) + "".join(lights) + title + wave + subs)


# Links
KATTIS = ('<path fill="#fff" d="M64 4a34 34 0 0 1 33 42 33 33 0 1 1-33 57 33 33 0 1 1-33-57A34 34 0 0 1 64 4z"/>'
          '<g stroke="#1b1b1b" stroke-width="8"><path d="M40.500 49a26 26 0 1 1 47 0M29 54a26 26 0 1 0 27 44M99 54a26 26 0 1 1-27 44"/></g>'
          '<circle cx="64" cy="38" r="12.500" fill="#3fb950"/><circle cx="43" cy="76" r="12.500" fill="#f5b72e"/><circle cx="85" cy="76" r="12.500" fill="#ee6338"/><circle cx="64" cy="64" r="4" fill="#1b1b1b"/>')


def link(name, theme):
    height, icon, pad = 44, 20, 16
    fills = {"LeetCode": "#ffa116", "Medium": theme["ink"], "LinkedIn": theme["cool"]}
    words, width = text(name, pad + icon + 10, 28, 16, theme["ink"], 500)
    total = math.ceil(pad + icon + 10 + width + pad + 2)
    if name == "Kattis":
        mark = f'<g transform="translate({pad - 1} 11) scale({22 / 128:.4f})">{KATTIS}</g>'
    else:
        mark = place(name.lower(), pad, 12, icon, attrs=f' fill="{fills[name]}"')
    frame = f'<rect x=".75" y=".75" width="{total - 1.5}" height="{height - 1.5}" rx="{height / 2 - .75}" fill="{theme["tile"]}" stroke="{theme["line"]}" stroke-width="1.5"/>'
    return svg(total, height, "", frame + mark + words)


# Experience and education
CARDS = {
    "ogp": ("Open Government Products", "Software & Product Engineering"),
    "paypal": ("PayPal", "Machine Learning & Backend Software Engineering"),
    "nus": ("National University of Singapore", "Computer Science"),
}


def card(name, theme):
    width, height = 420, 96
    title, role = CARDS[name]
    style = ""
    if name == "ogp":
        _, body = logo_parts("ogp")
        halves = re.findall(r'<path fill-rule[^>]*/>', body)
        mark = place("ogp", 24, 28, 40, f'<g class="l">{halves[0]}</g><g class="r">{halves[1]}</g>')
        style = (".l,.r{animation:open 6s cubic-bezier(.16,1,.3,1) 1s 3}.r{--by:2px}"
                 "@keyframes open{0%,30%,100%{transform:none}10%{transform:translateX(var(--by,-2px))}}")
    elif name == "paypal":
        mark = place("paypal", 26, 30, 36, attrs=f' fill="{theme["cool"]}"')
    else:
        mark = label("NUS", 44, 55, 20, "#ef7c00", 600, "middle", 0.01)
    frame = f'<rect x=".75" y=".75" width="{width - 1.5}" height="{height - 1.5}" rx="14" fill="{theme["tile"]}" stroke="{theme["line"]}" stroke-width="1.5"/>'
    return svg(width, height, style, frame + mark + label(title, 84, 44, 18, theme["ink"], 600) + label(role, 84, 68, 13, theme["soft"]))


# Section icons
HEADING_ICONS = {
    "rocket": (
        ".lift{animation:lift 7s cubic-bezier(.45,0,.15,1) 1s 3}.fire{transform-origin:6px 18px;animation:fire 7s ease-in-out 1s 3}"
        "@keyframes lift{0%,22%,100%{transform:none}9%{transform:translate(1.4px,-1.4px)}}@keyframes fire{0%,22%,100%{transform:none}5%,13%{transform:scale(1.25)}9%{transform:scale(1.05)}}",
        '<g class="fire"><path d="M4.500 16.500c-1.500 1.260-2 5-2 5s3.740-.5 5-2c.71-.84.7-2.130-.09-2.910a2.180 2.180 0 0 0-2.910-.09z"/></g><g class="lift"><path d="m12 15-3-3a22 22 0 0 1 2-3.950A12.880 12.880 0 0 1 22 2c0 2.720-.78 7.500-6 11a22.350 22.350 0 0 1-4 2z"/><path d="M9 12H4s.55-3.030 2-4c1.620-1.080 5 0 5 0"/><path d="M12 15v5s3.030-.55 4-2c1.080-1.620 0-5 0-5"/></g>'),
    "cap": (
        ".tassel{transform-origin:22px 10px;animation:tassel 6s ease-in-out 2s 3}@keyframes tassel{0%,30%,100%{transform:none}6%{transform:rotate(16deg)}12%{transform:rotate(-11deg)}18%{transform:rotate(6deg)}24%{transform:rotate(-3deg)}}",
        '<path d="M21.420 10.922a1 1 0 0 0-.019-1.838L12.830 5.180a2 2 0 0 0-1.660 0L2.600 9.080a1 1 0 0 0 0 1.832l8.570 3.908a2 2 0 0 0 1.660 0z"/><path class="tassel" d="M22 10v6"/><path d="M6 12.500V16a6 3 0 0 0 12 0v-3.500"/>'),
    "laptop": (
        ".caret{animation:caret 1.2s steps(1) 8}@keyframes caret{50%{opacity:0}}",
        '<path d="M20 16V7a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v9m16 0H4m16 0 1.280 2.550a1 1 0 0 1-.9 1.450H3.620a1 1 0 0 1-.9-1.450L4 16"/><path d="m8 9 1.500 1.500L8 12"/><path class="caret" d="M12 12h3"/>'),
    "chart": (
        ".bar{transform-origin:0 20px;animation:bar 7s cubic-bezier(.45,0,.15,1) 1s 3}@keyframes bar{0%,18%,100%{transform:none}5%{transform:scaleY(.3)}}",
        '<path class="bar" d="M5 20v-6"/><path class="bar" style="animation-delay:1.12s" d="M12 20V4"/><path class="bar" style="animation-delay:1.24s" d="M19 20V10"/>'),
}


def heading_icon(name, theme):
    style, body = HEADING_ICONS[name]
    return svg(24, 24, style, f'<g stroke="{theme["warm"]}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{body}</g>')


# Skills: each logo takes a turn to move, so only one is active at a time.
SKILLS = [
    ("Full-stack Development", [("react", "React"), ("typescript", "TypeScript"), ("java", "Java")]),
    ("Cloud & Infrastructure", [("aws", "AWS"), ("pulumi", "Pulumi")]),
    ("Databases", [("mongodb", "MongoDB"), ("postgresql", "PostgreSQL")]),
    ("Tooling", [("docker", "Docker")]),
]
TURN, CYCLE = 1.7, 15.0
SKILL_STYLE = (
    f".a{{animation-duration:{CYCLE}s;animation-iteration-count:infinite;animation-timing-function:cubic-bezier(.45,0,.15,1);transform-origin:64px 64px}}"
    ".react{animation-name:spin}@keyframes spin{0%{transform:none}11%,100%{transform:rotate(360deg)}}"
    ".typescript{animation-name:press}@keyframes press{0%,11%,100%{transform:none}3%{transform:scale(.88)}7%{transform:scale(1.04)}}"
    ".steam{animation-name:steam}@keyframes steam{0%,14%,100%{transform:none;opacity:1}3%{transform:translateY(-12px);opacity:0}4%{transform:translateY(16px);opacity:0}}"
    ".smile{animation-name:smile}@keyframes smile{0%{clip-path:inset(-9% -9% -9% -9%)}2.5%{clip-path:inset(-9% -9% -9% 109%)}2.6%{clip-path:inset(-9% 109% -9% -9%)}10%,100%{clip-path:inset(-9% -9% -9% -9%)}}"
    ".pulumi{animation-name:pop;transform-box:fill-box;transform-origin:center}@keyframes pop{0%,8%,100%{transform:none}3%{transform:scale(.45)}}"
    ".mongodb{animation-name:leaf;transform-origin:64px 122px}@keyframes leaf{0%,13%,100%{transform:none}3%{transform:rotate(9deg)}7%{transform:rotate(-6deg)}10%{transform:rotate(3deg)}}"
    ".postgresql{animation-name:nod;transform-origin:64px 110px}@keyframes nod{0%,12%,100%{transform:none}3%{transform:rotate(-8deg)}6%{transform:rotate(4deg)}9%{transform:rotate(-3deg)}}"
    ".crate{animation-name:load}@keyframes load{0%{transform:none;opacity:1}1.5%{transform:none;opacity:0}1.6%{transform:translateY(-26px);opacity:0}5.5%,100%{transform:none;opacity:1}}"
    ".ring{opacity:0;animation-name:ring}@keyframes ring{0%,12%,100%{opacity:0}3%,8%{opacity:.8}}"
)


def skill_logo(name, delay, theme):
    _, body = logo_parts(name)
    wrap = lambda css, inner, extra=0.0: f'<g class="a {css}" style="animation-delay:{delay + extra:.2f}s">{inner}</g>'
    paths = re.findall(r"<path[^>]*/>", body)
    if name == "java":
        return "".join(wrap("steam", p, 0.12 * i) if "#EA2D2E" in p else p for i, p in enumerate(paths))
    if name == "aws":
        return paths[0].replace("#252f3e", theme["aws"]) + wrap("smile", paths[1])
    if name == "pulumi":
        return "".join(p.replace("<path", f'<path class="a pulumi" style="animation-delay:{delay + 0.05 * i:.2f}s"', 1) for i, p in enumerate(paths))
    if name == "docker":
        crates = sorted(paths[5:12], key=lambda p: -float(re.search(r'd="M[\d.]+ ([\d.]+)', p)[1]))
        return paths[0].replace("#3A4D54", theme["docker"]) + "".join(paths[1:5]) + "".join(wrap("crate", p, 0.11 * i) for i, p in enumerate(crates)) + "".join(paths[12:])
    if name == "postgresql" and theme is THEMES["dark"]:
        body = body.replace("#336791", "#4b8bbe")
    return wrap(name, body)


def skills(narrow, theme):
    tile, gap = (81, 12) if narrow else (88, 8)
    rows = [[0, 3], [1, 2]] if narrow else [[0, 1, 2, 3]]
    width = 360 if narrow else 846
    row_height, body, turn = 152, "", {}
    for _, items in SKILLS:
        for name, _ in items:
            turn[name] = len(turn) * TURN + 1
    for r, row in enumerate(rows):
        count = sum(len(SKILLS[i][1]) for i in row)
        group_gap = (width - count * tile - (count - len(row)) * gap) / max(1, len(row) - 1)
        x, y = 0.0, r * row_height
        for i in row:
            title, items = SKILLS[i]
            body += label(title, x + 1, y + 16, 14, theme["soft"], 500)
            for name, shown in items:
                frame = f'x="{x + .75:.2f}" y="{y + 30.75}" width="{tile - 1.5}" height="{tile - 1.5}" rx="16"'
                body += f'<rect {frame} fill="{theme["tile"]}" stroke="{theme["line"]}" stroke-width="1.5"/>'
                body += f'<rect class="a ring" style="animation-delay:{turn[name]:.2f}s" {frame} stroke="{theme["warm"]}" stroke-width="1.5"/>'
                size = tile * 0.52
                inset = (tile - size) / 2
                body += place(name, x + inset, y + 30 + inset, size, skill_logo(name, turn[name], theme))
                body += label(shown, x + tile / 2, y + 30 + tile + 21, 13, theme["ink"], 500, "middle")
                x += tile + gap
            x += group_gap - gap
    return svg(width, row_height * len(rows) - 6, SKILL_STYLE, body)


# GitHub totals
STAT_ICONS = {
    "Commits": '<circle cx="12" cy="12" r="3"/><path d="M3 12h6M15 12h6"/>',
    "Pull requests": '<circle cx="18" cy="18" r="3"/><circle cx="6" cy="6" r="3"/><path d="M13 6h3a2 2 0 0 1 2 2v7M6 9v12"/>',
    "Reviews": '<path d="M10 7.500 8 10l2 2.500M14 7.500l2 2.500-2 2.500"/><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
    "Issues": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="1"/>',
}


def fetch_stats():
    def total(kind, query):
        return int(subprocess.check_output(["gh", "api", "-X", "GET", f"search/{kind}", "-f", f"q={query} is:public", "-f", "per_page=1", "--jq", ".total_count"]))
    me = "kevin9foong"
    return {"Commits": total("commits", f"author:{me}"), "Pull requests": total("issues", f"author:{me} is:pr"),
            "Reviews": total("issues", f"reviewed-by:{me} -author:{me} is:pr"), "Issues": total("issues", f"author:{me} is:issue")}


def stats(narrow, theme, totals):
    width, height, columns = (360, 176, 2) if narrow else (846, 96, 4)
    cell = width / columns
    body = f'<rect x=".75" y=".75" width="{width - 1.5}" height="{height - 1.5}" rx="14" fill="{theme["tile"]}" stroke="{theme["line"]}" stroke-width="1.5"/>'
    for i, (name, total) in enumerate(totals.items()):
        x, y = (i % columns) * cell + (22 if narrow else 30), (i // columns) * 80 + (12 if narrow else 14)
        body += f'<g transform="translate({x} {y + 21})" stroke="{theme["warm"]}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{STAT_ICONS[name]}</g>'
        body += label(f"{total:,}", x + 38, y + 33, 24, theme["ink"], 600, track=-0.01) + label(name, x + 38, y + 54, 14, theme["soft"])
    return svg(width, height, "", body)


def main():
    totals_file = HERE / "stats.json"
    if "--stats" in sys.argv:
        totals_file.write_text(json.dumps(fetch_stats(), indent=2) + "\n")
    totals = json.loads(totals_file.read_text())
    OUT.mkdir(exist_ok=True)
    for theme_name, theme in THEMES.items():
        images = {f"hero-{n}": hero(layout, theme) for n, layout in HEROES.items()}
        images |= {f"link-{n.lower()}": link(n, theme) for n in ("LeetCode", "Kattis", "Medium", "LinkedIn")}
        images |= {f"card-{n}": card(n, theme) for n in CARDS}
        images |= {f"icon-{n}": heading_icon(n, theme) for n in HEADING_ICONS}
        images |= {f"{kind}-{size}": draw for size, narrow in (("wide", False), ("narrow", True)) for kind, draw in (("skills", skills(narrow, theme)), ("stats", stats(narrow, theme, totals)))}
        for name, image in images.items():
            (OUT / f"{name}-{theme_name}.svg").write_text(image)
            # The hero and skills loop, so people who prefer reduced motion get a still copy.
            if name.startswith(("hero", "skills")):
                (OUT / f"{name}-{theme_name}-still.svg").write_text(still(image))
    print(totals)


main()
