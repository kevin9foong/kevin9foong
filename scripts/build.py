"""Render the profile dashboard. Pass --refresh to update the public snapshot."""

import argparse
import drive
from datetime import date, datetime, timezone
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from urllib.parse import urlencode
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "scripts/data.json"
QUERIES = {
    "Commits": ("commits", "author:kevin9foong"),
    "Pull requests": ("issues", "author:kevin9foong is:pr"),
    "PRs reviewed": ("issues", "reviewed-by:kevin9foong -author:kevin9foong is:pr"),
    "Issues": ("issues", "author:kevin9foong is:issue"),
}


def count(kind, query):
    params = urlencode({"q": query + " is:public", "per_page": 1})
    with urlopen(
        f"https://api.github.com/search/{kind}?{params}", timeout=20
    ) as response:
        result = json.load(response)
    if result["incomplete_results"]:
        raise RuntimeError(f"Incomplete search for {query}")
    return int(result["total_count"])


def dashboard(snapshot):
    """Keep the figures fixed alongside the animated highway."""
    totals = snapshot["totals"]
    stamp = date.fromisoformat(snapshot["date"]).strftime("%d %b %Y")
    panel = Image.new("RGB", (768, 238), "#100d2d")
    draw = ImageDraw.Draw(panel)

    def text(x, y, message, size, color):
        draw.text((x, y), message, fill=color, font=ImageFont.load_default(size=size))

    text(30, 18, "Public totals", 23, "#ffacb4")
    text(188, 21, f"As of {stamp}", 19, "#c1b5e3")
    for i, (label, value) in enumerate(totals.items()):
        x, y = 30 + i % 2 * 193, 57 + i // 2 * 85
        text(x, y, f"{value:,}", 40, "#fff3dc")
        text(x, y + 45, label, 21, "#c5b8fa")

    # The narrow version keeps the figures at reading size without the road.
    panel.crop((0, 0, 388, 238)).save(ROOT / "assets/dashboard-mobile.png")

    # Crossfade only the edge of the road scene, leaving the figures opaque.
    mask = Image.new("L", (448, 238), 255)
    for x in range(108):
        u = x / 108
        mask.paste(round(255 * u * u * (3 - 2 * u)), (x, 0, x + 1, 238))
    frames = []
    sky = drive.coast()
    for i in range(drive.N):
        scene = (
            drive.frame(sky, i)
            .crop((108, 0, 650, 288))
            .resize((448, 238), Image.Resampling.NEAREST)
        )
        frame = panel.copy()
        frame.paste(scene, (320, 0), mask)
        if i == 0:
            palette = frame.quantize(colors=256)
        frames.append(frame.quantize(palette=palette, dither=Image.Dither.NONE))
    frames[0].save(
        ROOT / "assets/dashboard.gif",
        save_all=True,
        append_images=frames[1:],
        duration=50,
        loop=0,
        optimize=True,
        disposal=1,
    )
    frames[len(frames) // 2].save(ROOT / "assets/dashboard.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true")
    if parser.parse_args().refresh:
        totals = {key: count(*args) for key, args in QUERIES.items()}
        data = {"date": datetime.now(timezone.utc).date().isoformat(), "totals": totals}
        DATA.write_text(json.dumps(data, indent=2) + "\n")
    else:
        data = json.loads(DATA.read_text())
    dashboard(data)
    readme = ROOT / "README.md"
    before, rest = readme.read_text().split("<!-- stats:start -->")
    _, after = rest.split("<!-- stats:end -->")
    counts = ", ".join(f"{value:,} {label}" for label, value in data["totals"].items())
    alt = f'Public totals as of {data["date"]}. {counts}.'
    image = f"""<picture>
  <source media="(max-width: 640px)" srcset="assets/dashboard-mobile.png">
  <source media="(prefers-reduced-motion: reduce)" srcset="assets/dashboard.png">
  <img src="assets/dashboard.gif" width="100%" alt="{alt}">
</picture>"""
    readme.write_text(
        f"{before}<!-- stats:start -->\n{image}\n<!-- stats:end -->{after}"
    )
