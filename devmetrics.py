"""
DevMetrics Dashboard

Fetches public GitHub data for a user, computes activity metrics, and
generates an HTML dashboard with charts. Useful as a portfolio overview
or a quick "show me what this person has been up to" tool.
"""
import argparse
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError


GITHUB_API = "https://api.github.com"


class GitHubClient:
    """Thin GitHub REST API client with optional auth and basic error handling."""

    def __init__(self, token=None):
        self.token = token

    def _request(self, path):
        url = f"{GITHUB_API}{path}"
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "devmetrics-dashboard",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"

        req = Request(url, headers=headers)
        try:
            with urlopen(req, timeout=15) as resp:
                return json.loads(resp.read().decode())
        except HTTPError as e:
            if e.code == 404:
                raise ValueError(f"Not found: {path}")
            if e.code == 403:
                raise RuntimeError("GitHub rate limit hit. Set GITHUB_TOKEN to raise the limit.")
            raise RuntimeError(f"GitHub API error {e.code}: {e.reason}")
        except URLError as e:
            raise RuntimeError(f"Network error: {e.reason}")

    def user(self, username):
        return self._request(f"/users/{username}")

    def repos(self, username):
        repos = []
        page = 1
        while True:
            batch = self._request(f"/users/{username}/repos?per_page=100&page={page}&sort=updated")
            if not batch:
                break
            repos.extend(batch)
            if len(batch) < 100:
                break
            page += 1
        return repos


def compute_metrics(user, repos):
    """Roll up the raw GitHub data into headline metrics."""
    public_repos = [r for r in repos if not r.get("fork")]

    languages = Counter()
    total_stars = 0
    total_forks = 0
    repos_by_year = defaultdict(int)
    largest_repos = []

    for r in public_repos:
        lang = r.get("language")
        if lang:
            languages[lang] += 1
        total_stars += r.get("stargazers_count", 0)
        total_forks += r.get("forks_count", 0)

        created = r.get("created_at", "")
        if created:
            year = created[:4]
            repos_by_year[year] += 1

        largest_repos.append({
            "name": r["name"],
            "description": r.get("description") or "",
            "language": r.get("language") or "—",
            "stars": r.get("stargazers_count", 0),
            "forks": r.get("forks_count", 0),
            "size_kb": r.get("size", 0),
            "url": r.get("html_url", ""),
            "updated_at": r.get("updated_at", "")[:10],
        })

    largest_repos.sort(key=lambda x: (x["stars"], x["size_kb"]), reverse=True)

    return {
        "username": user["login"],
        "name": user.get("name") or user["login"],
        "bio": user.get("bio") or "",
        "avatar": user.get("avatar_url", ""),
        "followers": user.get("followers", 0),
        "following": user.get("following", 0),
        "public_repos_count": len(public_repos),
        "total_stars": total_stars,
        "total_forks": total_forks,
        "languages": dict(languages.most_common()),
        "repos_by_year": dict(sorted(repos_by_year.items())),
        "top_repos": largest_repos[:10],
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }


def render_html(metrics, output_path):
    """Render the metrics as a self-contained HTML dashboard with Chart.js."""
    languages_json = json.dumps(metrics["languages"])
    years_json = json.dumps(metrics["repos_by_year"])

    repo_rows = "\n".join([
        f"""
        <tr>
            <td><a href="{r['url']}" target="_blank">{r['name']}</a></td>
            <td>{r['language']}</td>
            <td>{r['stars']}</td>
            <td>{r['forks']}</td>
            <td>{r['updated_at']}</td>
        </tr>
        """ for r in metrics["top_repos"]
    ])

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>DevMetrics — {metrics['name']}</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
    <style>
        :root {{
            --bg: #0d1117; --surface: #161b22; --border: #30363d;
            --text: #e6edf3; --text-muted: #8b949e; --accent: #58a6ff;
        }}
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
            background: var(--bg); color: var(--text); line-height: 1.5;
        }}
        .container {{ max-width: 1100px; margin: 0 auto; padding: 32px 24px; }}
        header {{ display: flex; gap: 24px; align-items: center; margin-bottom: 32px; }}
        header img {{ width: 96px; height: 96px; border-radius: 50%; border: 2px solid var(--border); }}
        header h1 {{ font-size: 28px; }}
        header p {{ color: var(--text-muted); margin-top: 4px; }}
        header .handle {{ color: var(--accent); }}

        .stats {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 16px; margin-bottom: 32px; }}
        .stat {{
            background: var(--surface); border: 1px solid var(--border);
            border-radius: 8px; padding: 16px; text-align: center;
        }}
        .stat-value {{ font-size: 28px; font-weight: 600; color: var(--accent); }}
        .stat-label {{ font-size: 12px; color: var(--text-muted); text-transform: uppercase; margin-top: 4px; letter-spacing: 0.5px; }}

        .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 24px; margin-bottom: 32px; }}
        .card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 20px; }}
        .card h2 {{ font-size: 16px; margin-bottom: 16px; }}
        canvas {{ max-height: 280px; }}

        table {{ width: 100%; border-collapse: collapse; }}
        th, td {{ padding: 10px; text-align: left; border-bottom: 1px solid var(--border); font-size: 14px; }}
        th {{ color: var(--text-muted); font-weight: 500; font-size: 12px; text-transform: uppercase; }}
        a {{ color: var(--accent); text-decoration: none; }}
        a:hover {{ text-decoration: underline; }}

        footer {{ color: var(--text-muted); font-size: 12px; text-align: center; margin-top: 32px; }}

        @media (max-width: 720px) {{
            .stats {{ grid-template-columns: repeat(2, 1fr); }}
            .grid {{ grid-template-columns: 1fr; }}
            header {{ flex-direction: column; text-align: center; }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <img src="{metrics['avatar']}" alt="">
            <div>
                <h1>{metrics['name']}</h1>
                <p class="handle">@{metrics['username']}</p>
                <p>{metrics['bio']}</p>
            </div>
        </header>

        <section class="stats">
            <div class="stat"><div class="stat-value">{metrics['public_repos_count']}</div><div class="stat-label">Repos</div></div>
            <div class="stat"><div class="stat-value">{metrics['total_stars']}</div><div class="stat-label">Stars</div></div>
            <div class="stat"><div class="stat-value">{metrics['total_forks']}</div><div class="stat-label">Forks</div></div>
            <div class="stat"><div class="stat-value">{metrics['followers']}</div><div class="stat-label">Followers</div></div>
            <div class="stat"><div class="stat-value">{metrics['following']}</div><div class="stat-label">Following</div></div>
        </section>

        <div class="grid">
            <div class="card">
                <h2>Languages</h2>
                <canvas id="languages-chart"></canvas>
            </div>
            <div class="card">
                <h2>Repos Created Per Year</h2>
                <canvas id="years-chart"></canvas>
            </div>
        </div>

        <div class="card">
            <h2>Top Repositories</h2>
            <table>
                <thead><tr><th>Name</th><th>Language</th><th>Stars</th><th>Forks</th><th>Updated</th></tr></thead>
                <tbody>{repo_rows}</tbody>
            </table>
        </div>

        <footer>Generated {metrics['generated_at']} by DevMetrics Dashboard</footer>
    </div>

    <script>
        const PALETTE = ["#58a6ff","#3fb950","#d29922","#f85149","#a371f7","#db61a2","#79c0ff","#56d364"];

        const langs = {languages_json};
        new Chart(document.getElementById("languages-chart"), {{
            type: "doughnut",
            data: {{
                labels: Object.keys(langs),
                datasets: [{{ data: Object.values(langs), backgroundColor: PALETTE, borderWidth: 0 }}]
            }},
            options: {{ plugins: {{ legend: {{ position: "right", labels: {{ color: "#e6edf3" }} }} }} }}
        }});

        const years = {years_json};
        new Chart(document.getElementById("years-chart"), {{
            type: "bar",
            data: {{
                labels: Object.keys(years),
                datasets: [{{ data: Object.values(years), backgroundColor: "#58a6ff" }}]
            }},
            options: {{
                plugins: {{ legend: {{ display: false }} }},
                scales: {{
                    x: {{ ticks: {{ color: "#8b949e" }}, grid: {{ color: "#30363d" }} }},
                    y: {{ ticks: {{ color: "#8b949e" }}, grid: {{ color: "#30363d" }}, beginAtZero: true }}
                }}
            }}
        }});
    </script>
</body>
</html>"""

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    Path(output_path).write_text(html)


def parse_args():
    parser = argparse.ArgumentParser(description="Generate a GitHub activity dashboard")
    parser.add_argument("username", help="GitHub username to analyze")
    parser.add_argument("--token", help="GitHub personal access token (or set GITHUB_TOKEN env var)")
    parser.add_argument("--output", default="output/dashboard.html", help="Output HTML path")
    parser.add_argument("--json", help="Also write raw metrics to this JSON path")
    return parser.parse_args()


def main():
    import os
    args = parse_args()
    token = args.token or os.environ.get("GITHUB_TOKEN")

    client = GitHubClient(token=token)

    try:
        print(f"Fetching profile for @{args.username}...")
        user = client.user(args.username)
        print(f"Fetching repos...")
        repos = client.repos(args.username)
    except (ValueError, RuntimeError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    print(f"Found {len(repos)} repos. Computing metrics...")
    metrics = compute_metrics(user, repos)

    render_html(metrics, args.output)
    print(f"Dashboard written to {args.output}")

    if args.json:
        Path(args.json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json).write_text(json.dumps(metrics, indent=2))
        print(f"Raw metrics written to {args.json}")


if __name__ == "__main__":
    main()
