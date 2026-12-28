"""Draws every image in assets/ and fills in the generated parts of README.md.

Needs fonttools (`pip install fonttools`). Run `python3 scripts/build.py`.
Add `--refresh` to fetch the last 12 months of activity and the GitHub totals first, using the GitHub CLI.
"""
import calendar, json, math, re, subprocess, sys, tempfile
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

from activity import AREAS, USER, fetch_activity

HERE = Path(__file__).parent
OUT = HERE.parent / "assets"
FONT_URL = "https://raw.githubusercontent.com/google/fonts/main/ofl/schibstedgrotesk/SchibstedGrotesk%5Bwght%5D.ttf"

THEMES = {
    "light": dict(ink="#1f2328", soft="#59636e", tile="#ffffff", line="#d8dee4", cool="#2f7fd6", warm="#e8506a", glow="#f0883e", aws="#252f3e", docker="#3a4d54", areas=["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]),
    "dark": dict(ink="#f0f6fc", soft="#9198a1", tile="#151b23", line="#30363d", cool="#58a6ff", warm="#ff7b8a", glow="#ffb27a", aws="#f0f6fc", docker="#8fb3c0", areas=["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b"]),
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
    image = re.sub(r'<rect class="a ring"[^>]*/>', "", image)
    image = re.sub(r' style="animation-delay:[^"]*"', "", image)
    return re.sub(r"<style>.*?</style>", "", image, flags=re.S)


def logo_parts(name):
    source = re.sub(r"<title>.*?</title>|<\?xml.*?\?>", "", (HERE / "logos" / f"{name}.svg").read_text())
    box = [float(n) for n in re.search(r'viewBox="([^"]+)"', source)[1].split()]
    return box, re.search(r"<svg[^>]*>(.*)</svg>", source, re.S)[1].strip()


def place(name, x, y, size, inner=None, attrs=""):
    box, body = logo_parts(name)
    return f'<g transform="translate({x:g} {y:g}) scale({size / box[2]:.4f})"{attrs}>{inner or body}</g>'


# Hero
HEROES = {
    "wide": dict(width=846, height=132, title=68, title_at=(0, 66), sub=22, sub_at=(1, 112)),
    "narrow": dict(width=360, height=92, title=46, title_at=(0, 46), sub=18, sub_at=(1, 80)),
}


def hero(layout, theme):
    title, title_width = text("Hi there!", *layout["title_at"], layout["title"], theme["ink"], 600, track=-0.03)
    x, y = layout["title_at"]
    hand = layout["title"] * 0.86
    hand_x, hand_y = x + title_width + layout["title"] * 0.16, y - hand * 0.84
    wave = f'<g class="wave" style="transform-origin:{hand_x + hand * 0.7:.0f}px {hand_y + hand * 0.85:.0f}px">{place("wave", hand_x, hand_y, hand)}</g>'
    style = (".wave{animation:wave 1.5s ease-in-out .5s 2}"
             "@keyframes wave{0%,100%{transform:rotate(0)}20%,60%{transform:rotate(14deg)}40%,80%{transform:rotate(-9deg)}}")
    return svg(layout["width"], layout["height"], style, title + wave + label("Welcome to my profile. Open Source.", *layout["sub_at"], layout["sub"], theme["soft"]))


# Activity: a ranked list of areas, then one tile for each month.
LOCK = '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>'


def lock(x, y, size, color):
    return f'<g transform="translate({x:.1f} {y:.1f}) scale({size / 24:.3f})" stroke="{color}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">{LOCK}</g>'


def areas_panel(narrow, theme, months):
    width, height = (360, 262) if narrow else (846, 176)
    totals = {area: sum(m["areas"][area] for m in months) for area in AREAS}
    bar_x, bar_width = (130, 162) if narrow else (150, 372)
    body = f'<rect x=".75" y=".75" width="{width - 1.5}" height="{height - 1.5}" rx="14" fill="{theme["tile"]}" stroke="{theme["line"]}" stroke-width="1.5"/>'
    for i, (area, total) in enumerate(totals.items()):
        y = 34 + i * 27
        length = max(4, bar_width * total / max(totals.values()))
        body += label(area, 20, y + 5, 14, theme["ink"], 500)
        body += f'<path class="grow" style="transform-origin:{bar_x}px 0;animation-delay:{0.2 + i * 0.09:.2f}s" fill="{theme["areas"][i]}" d="M{bar_x} {y - 6}h{length - 4:.1f}a4 4 0 0 1 4 4v4a4 4 0 0 1-4 4h-{length - 4:.1f}z"/>'
        body += label(str(total), bar_x + length + 10, y + 5, 14, theme["ink"], 600)
    commits, private = sum(totals.values()), sum(m["private"] for m in months)
    spots = [(20, 214), (178, 214)] if narrow else [(626, 62), (626, 126)]
    rule = f"M20 174h{width - 40}" if narrow else "M596 24v128"
    body += f'<path d="{rule}" stroke="{theme["line"]}" stroke-width="1.5"/>'
    for (x, y), number, words in zip(spots, (commits, private), ("public commits", "private contributions")):
        body += label(f"{number:,}", x, y, 26, theme["ink"], 600, track=-0.01) + label(words, x, y + 22, 14, theme["soft"])
    x, y = spots[1]
    body += lock(x + text(f"{private:,}", 0, 0, 26, "", 600, track=-0.01)[1] + 7, y - 18, 17, theme["soft"])
    return svg(width, height, ".grow{animation:grow .9s cubic-bezier(.16,1,.3,1) backwards}@keyframes grow{from{transform:scaleX(0)}}", body)


def month_tile(index, months, theme):
    """A ring split by area. The middle is the number of public commits, and busier months get a thicker ring."""
    month = months[index]
    counts = [sum(m["areas"].values()) for m in months]
    count = counts[index]
    width, height, cx, cy, outer = 66, 116, 33, 36, 26
    thick = 3 + 7 * math.sqrt(count / max(counts))
    radius = outer - thick / 2
    around = 2 * math.pi * radius
    parts = [(theme["areas"][i], month["areas"][area]) for i, area in enumerate(AREAS) if month["areas"][area]]
    gap = 2 if len(parts) > 1 else 0
    ring = "" if parts else f'<circle cx="{cx}" cy="{cy}" r="{radius:.2f}" stroke="{theme["line"]}" stroke-width="{thick:.1f}"/>'
    turned = 0.0
    for color, n in parts:
        length = around * n / count
        ring += f'<circle cx="{cx}" cy="{cy}" r="{radius:.2f}" stroke="{color}" stroke-width="{thick:.1f}" stroke-dasharray="{max(1, length - gap):.2f} {around:.2f}" stroke-dashoffset="{-turned:.2f}" transform="rotate(-90 {cx} {cy})"/>'
        turned += length
    private = f'{month["private"]:,}'
    left = (width - text(private, 0, 0, 12, "", 400)[1] - 14) / 2
    body = (f'<rect x=".75" y=".75" width="{width - 1.5}" height="{height - 1.5}" rx="12" fill="{theme["tile"]}" stroke="{theme["line"]}" stroke-width="1.5"/>'
            f'<g class="ring" style="animation-delay:{0.3 + index * 0.07:.2f}s">{ring}</g>'
            + label(str(count), cx, cy + 5, 14, theme["ink"], 600, "middle")
            + label(calendar.month_abbr[month["month"]], cx, 83, 14, theme["ink"], 500, "middle")
            + lock(left, 92.5, 11, theme["soft"]) + label(private, left + 14, 102, 12, theme["soft"]))
    style = (f".ring{{transform-origin:{cx}px {cy}px;animation:ring .9s cubic-bezier(.16,1,.3,1) backwards}}"
             "@keyframes ring{from{opacity:.15;transform:rotate(-140deg) scale(.8)}}")
    return svg(width, height, style, body)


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
    "pulse": (
        ".beat{stroke-dasharray:1;animation:beat 1.4s cubic-bezier(.45,0,.15,1)}@keyframes beat{from{stroke-dashoffset:1}}",
        '<path class="beat" pathLength="1" d="M2 12h4l3-9 6 18 3-9h4"/>'),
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
    me = USER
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


# README: only the text between the generated markers is replaced.
def picture(name, alt, wide=True, size=""):
    dark, narrow = "(prefers-color-scheme: dark)", "(max-width: 600px)"
    if not wide:
        return f'<picture><source media="{dark}" srcset="assets/{name}-dark.svg"><img src="assets/{name}-light.svg" {size} alt="{alt}"></picture>'
    return "\n".join(["<picture>", f'  <source media="{narrow} and {dark}" srcset="assets/{name}-narrow-dark.svg">', f'  <source media="{narrow}" srcset="assets/{name}-narrow-light.svg">',
                      f'  <source media="{dark}" srcset="assets/{name}-wide-dark.svg">', f'  <img src="assets/{name}-wide-light.svg" width="100%" alt="{alt}">', "</picture>"])


def activity_section(months):
    def summary(m):
        parts = ", ".join(f"{a} {n}" for a, n in m["areas"].items() if n)
        return f'{calendar.month_name[m["month"]]} {m["year"]}: {sum(m["areas"].values())} public commits ({parts}) and {m["private"]:,} private contributions'.replace("&", "&amp;")

    tiles = []
    for i, m in enumerate(months):
        start = f'{m["year"]}-{m["month"]:02d}'
        url = f'https://github.com/{USER}?tab=overview&amp;from={start}-01&amp;to={start}-{calendar.monthrange(m["year"], m["month"])[1]}'
        tiles.append(f'  <a href="{url}" title="{summary(m)}. Click to open this month on GitHub.">{picture(f"month-{i + 1:02d}", summary(m), wide=False, size='width="66"')}</a>')
    totals = {a: sum(m["areas"][a] for m in months) for a in AREAS}
    first, last = months[0], months[-1]
    period = f'{calendar.month_name[first["month"]]} {first["year"]} to {calendar.month_name[last["month"]]} {last["year"]}'
    alt = f"Public commits by area, {period}: " + ", ".join(f"{a} {n}" for a, n in totals.items()).replace("&", "and") + f'. Private contributions: {sum(m["private"] for m in months):,}.'
    table = ["| Month | " + " | ".join(AREAS) + " | Private |", "| :-- |" + " --: |" * (len(AREAS) + 1)]
    table += [f'| {calendar.month_abbr[m["month"]]} {m["year"]} | ' + " | ".join(str(n) for n in m["areas"].values()) + f' | {m["private"]:,} |' for m in months]
    return "\n".join([picture("areas", alt), "", "<p>", *tiles, "</p>", "",
                      f"<sub>{period}. Each ring shows a month's public commits by area, and thicker means more. The lock counts private work. Hover for details, or click to open the month on GitHub.</sub>", "",
                      "<details>", "<summary>See the numbers</summary>", "", *table, "",
                      "Each commit counts once, under the area where it changed the most files. Merge commits are left out. Private is GitHub's count of commits, pull requests, reviews and issues in private repositories.", "", "</details>"])


def fill(readme, marker, content):
    start, end = f"<!-- {marker}:start -->", f"<!-- {marker}:end -->"
    before, rest = readme.split(start)
    return f"{before}{start}\n{content}\n{end}{rest.split(end)[1]}"


def main():
    data_file, readme_file = HERE / "data.json", HERE.parent / "README.md"
    if "--refresh" in sys.argv:
        data_file.write_text(json.dumps({"months": fetch_activity(), "totals": fetch_stats()}, indent=2) + "\n")
    data = json.loads(data_file.read_text())
    months, totals = data["months"], data["totals"]
    OUT.mkdir(exist_ok=True)
    for theme_name, theme in THEMES.items():
        images = {f"hero-{n}": hero(layout, theme) for n, layout in HEROES.items()}
        images |= {f"link-{n.lower()}": link(n, theme) for n in ("LeetCode", "Kattis", "Medium", "LinkedIn")}
        images |= {f"card-{n}": card(n, theme) for n in CARDS}
        images |= {f"icon-{n}": heading_icon(n, theme) for n in HEADING_ICONS}
        images |= {f"month-{i + 1:02d}": month_tile(i, months, theme) for i in range(len(months))}
        for size, narrow in (("wide", False), ("narrow", True)):
            images |= {f"areas-{size}": areas_panel(narrow, theme, months), f"skills-{size}": skills(narrow, theme), f"stats-{size}": stats(narrow, theme, totals)}
        for name, image in images.items():
            (OUT / f"{name}-{theme_name}.svg").write_text(image)
            # The skills loop, so people who prefer reduced motion get a still copy.
            if name.startswith("skills"):
                (OUT / f"{name}-{theme_name}-still.svg").write_text(still(image))
    readme = fill(readme_file.read_text(), "activity", activity_section(months))
    stats_alt = "All-time public GitHub totals: " + ", ".join(f"{n:,} {name.lower()}" for name, n in totals.items()) + "."
    readme_file.write_text(fill(readme, "stats", picture("stats", stats_alt)))


main()
