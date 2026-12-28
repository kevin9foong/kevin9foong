"""Counts the last 12 months of public commits by month and area of work.

Private work is only ever a number: GitHub's own count of private contributions per month.
"""
import calendar, collections, datetime, json, re, subprocess, tempfile
from pathlib import Path

USER = "kevin9foong"
AUTHOR = "kevin"
AREAS = ["Frontend", "Backend", "Infrastructure", "Tests & docs", "AI & agents"]
PRODUCT_AREAS = {"Frontend", "Backend", "AI & agents"}
AI_REPOS = {"formsg-ai", "kevin-gpt", "pare", "awesome_ai"}
CLIENT_REPOS = {"canopy_app", "anki-adventure"}

# The first pattern that matches a file decides its area.
PATTERNS = [
    ("AI & agents", r"(^|/)(skills|agents|orchestration|\.claude|\.agents)/|(AGENTS|CLAUDE|SKILL)\.md$"),
    ("Tests & docs", r"(__tests__|/tests?/|^tests?/|acceptance/|fixtures|\.(test|spec|stories)\.|\.md$|^docs/)"),
    ("Infrastructure", r"(^|/)(\.github|infra|deploy|serverless)/|Dockerfile|\.(ya?ml|toml|lock|sh|ps1)$|(package(-lock)?|tsconfig[^/]*|tauri[^/]*|wrangler|turbo)\.(json|toml)$|pnpm-|(^|/)\.[^/]+$|\.config\.|build\.rs$|^(tools|scripts)/"),
    ("Frontend", r"(^|/)(frontend|ui|react-email[^/]*)/|\.(tsx|css|html|svg|png|webp|avif|jsx)$"),
    ("Backend", r"\.(ts|js|mjs|cjs|rs|py|sql|java|json)$"),
]


def area_of(repo, path):
    if repo in AI_REPOS:
        return "AI & agents"
    for area, pattern in PATTERNS:
        if area == "Backend" and repo in CLIENT_REPOS and re.match(r"src/.*\.(ts|js)$", path):
            return "Frontend"
        if re.search(pattern, path):
            return area
    return "Infrastructure"


def commit_area(repo, paths):
    """The area with the most files. Tests and config only count when nothing else changed."""
    counts = collections.Counter(area_of(repo, p) for p in paths)
    product = {a: n for a, n in counts.items() if a in PRODUCT_AREAS}
    return max((product or counts or {"Infrastructure": 1}).items(), key=lambda item: item[1])[0]


def last_twelve_months(today):
    index = today.year * 12 + today.month - 1
    return [(i // 12, i % 12 + 1) for i in range(index - 11, index + 1)]


def fetch_months(months):
    fields = "restrictedContributionsCount commitContributionsByRepository(maxRepositories:100){repository{nameWithOwner isPrivate}}"
    parts = [f'm{i}:contributionsCollection(from:"{y}-{m:02d}-01T00:00:00Z",to:"{y}-{m:02d}-{calendar.monthrange(y, m)[1]}T23:59:59Z"){{{fields}}}' for i, (y, m) in enumerate(months)]
    query = f'{{user(login:"{USER}"){{{" ".join(parts)}}}}}'
    user = json.loads(subprocess.check_output(["gh", "api", "graphql", "-f", f"query={query}"]))["data"]["user"]
    private = [user[f"m{i}"]["restrictedContributionsCount"] for i in range(len(months))]
    repos = {c["repository"]["nameWithOwner"] for m in user.values() for c in m["commitContributionsByRepository"] if not c["repository"]["isPrivate"]}
    return private, sorted(repos)


def fetch_activity(today=None):
    months = last_twelve_months(today or datetime.date.today())
    private, repos = fetch_months(months)
    since = f"{months[0][0]}-{months[0][1]:02d}-01"
    counts = {month: collections.Counter() for month in months}
    with tempfile.TemporaryDirectory() as folder:
        clones = []
        for name in repos:
            path = Path(folder) / name.replace("/", "__")
            command = ["git", "clone", "-q", "--bare", "--filter=blob:none", "--single-branch", f"https://github.com/{name}.git", str(path)]
            clones.append((name.split("/")[1], path, subprocess.Popen(command)))
        for repo, path, clone in clones:
            if clone.wait():
                raise SystemExit(f"Could not clone {repo}")
            log = subprocess.check_output(["git", "-C", str(path), "log", f"--since={since}T00:00:00", "-i", f"--author={AUTHOR}", "--no-merges", "--name-only", "--date=format:%Y %m", "--format=%x00%ad"], text=True)
            for block in log.split("\0")[1:]:
                date, *paths = [line for line in block.strip().split("\n") if line]
                month = tuple(int(n) for n in date.split())
                if month in counts:
                    counts[month][commit_area(repo, paths)] += 1
    return [{"year": y, "month": m, "areas": {a: counts[(y, m)][a] for a in AREAS}, "private": p} for (y, m), p in zip(months, private)]
