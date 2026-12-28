"""Render the profile dashboard. Pass --refresh to update the public snapshot."""
import argparse
from datetime import date, datetime, timezone
import json
from pathlib import Path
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
    with urlopen(f"https://api.github.com/search/{kind}?{params}", timeout=20) as response:
        result = json.load(response)
    if result["incomplete_results"]:
        raise RuntimeError(f"Incomplete search for {query}")
    return int(result["total_count"])


def dashboard(snapshot):
    totals = snapshot["totals"]
    peak = max(1, *totals.values())
    stamp = date.fromisoformat(snapshot["date"]).strftime("%d %b %Y")
    parts = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="640" height="256" viewBox="0 0 640 256" font-family="Helvetica,Arial,sans-serif">
<style>
@media (prefers-reduced-motion: no-preference) {{
  .level {{ animation: rise 950ms cubic-bezier(.16,1,.3,1) backwards }}
  @keyframes rise {{ from {{ transform:scaleX(.035) }} to {{ transform:scaleX(1) }} }}
}}
</style>
<defs>
  <linearGradient id="sky" x2="1" y2=".5">
    <stop stop-color="#0b163c"/><stop offset="1" stop-color="#321c43"/>
  </linearGradient>
  <linearGradient id="dusk">
    <stop stop-color="#849aff"/><stop offset=".55" stop-color="#ec88c3"/><stop offset="1" stop-color="#ffb289"/>
  </linearGradient>
  <pattern id="ticks" width="8" height="20" patternUnits="userSpaceOnUse">
    <rect width="6" height="20" fill="white"/>
  </pattern>
  <mask id="meter"><rect width="320" height="20" fill="url(#ticks)"/></mask>
</defs>
<rect width="640" height="256" rx="16" fill="url(#sky)"/>
<text x="28" y="40" fill="#ffb6b3" font-size="17" font-weight="bold" letter-spacing="2">PUBLIC ACTIVITY</text>
<text x="610" y="40" text-anchor="end" fill="#d3cff6" font-size="17">{stamp}</text>
<path d="M28 58H612" stroke="#ffffff" stroke-opacity=".17"/>''']
    for i, (label, value) in enumerate(totals.items()):
        length = max(1, round(40 * value / peak)) * 8 if value else 0
        parts.append(f'''<g transform="translate(28 {78 + 44*i})">
  <text y="17" fill="#ebeaff" font-size="20">{label}</text>
  <g transform="translate(164)" mask="url(#meter)">
    <rect width="320" height="20" fill="#49426a"/>
    <rect class="level" style="animation-delay:{i*85}ms" width="{length}" height="20" fill="url(#dusk)"/>
  </g>
  <text x="582" y="18" text-anchor="end" fill="#fff4ea" font-size="25" font-weight="bold">{value:,}</text>
</g>''')
    return "\n".join(parts + ["</svg>", ""])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true")
    if parser.parse_args().refresh:
        totals = {key: count(*args) for key, args in QUERIES.items()}
        data = {"date": datetime.now(timezone.utc).date().isoformat(), "totals": totals}
        DATA.write_text(json.dumps(data, indent=2) + "\n")
    else:
        data = json.loads(DATA.read_text())
    (ROOT / "assets/dashboard.svg").write_text(dashboard(data))
    readme = ROOT / "README.md"
    before, rest = readme.read_text().split("<!-- stats:start -->")
    _, after = rest.split("<!-- stats:end -->")
    counts = ", ".join(f"{value:,} {label}" for label, value in data["totals"].items())
    alt = f'Public activity on {data["date"]}. {counts}.'
    image = f'<img src="assets/dashboard.svg" width="100%" alt="{alt}">'
    readme.write_text(f"{before}<!-- stats:start -->\n{image}\n<!-- stats:end -->{after}")
