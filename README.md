# DevMetrics Dashboard

A CLI tool that fetches public GitHub data for any user and generates a clean, self-contained HTML dashboard with charts, top repositories, and contribution stats. Useful for portfolio overviews, recruiting research, or just seeing what someone's been up to.

## Highlights

- **Pure standard library** for the HTTP client — no `requests` dependency
- **Chart.js visualizations** (language breakdown doughnut, repos-per-year bar chart)
- **GitHub auth support** via `--token` flag or `GITHUB_TOKEN` env var (raises rate limit from 60 to 5,000 req/hr)
- **Filters out forks** so the metrics reflect only original work
- **Graceful error handling**: typed errors for 404s, 403s, network failures, rate limits
- **Optional JSON export** of raw metrics for downstream tools
- **6 unit tests** covering aggregation, fork exclusion, language counting, year grouping, and HTML rendering

## Tech Stack

Python 3.9+, urllib (stdlib only for HTTP), Chart.js (via CDN in the rendered HTML), pytest

## Quick Start

```bash
git clone https://github.com/hamzag177/devmetrics-dashboard.git
cd devmetrics-dashboard

# Run against any GitHub username
python devmetrics.py octocat

# Open the generated dashboard
open output/dashboard.html
```

For higher API limits, supply a personal access token:

```bash
export GITHUB_TOKEN=ghp_your_token_here
python devmetrics.py hamzag177
```

## Usage

```bash
python devmetrics.py <username> [options]
```

| Option | Description |
|--------|-------------|
| `--token` | GitHub personal access token (overrides `GITHUB_TOKEN`) |
| `--output PATH` | Output HTML path (default: `output/dashboard.html`) |
| `--json PATH` | Also write raw metrics JSON to this path |

## What the Dashboard Shows

- **Profile header** with avatar, name, bio, and handle
- **5-card stats bar**: repos, stars, forks, followers, following
- **Languages doughnut chart** — distribution of programming languages across repos
- **Repos per year bar chart** — when activity peaked
- **Top 10 repositories table** with stars, forks, language, and last-updated date

## Running Tests

```bash
pip install -r requirements.txt
pytest -v
```

All tests use mocked data, so they run without hitting the GitHub API.

## Project Structure

```
devmetrics-dashboard/
├── devmetrics.py        # CLI tool and HTML generator
├── test_devmetrics.py   # pytest test suite (mocked GitHub responses)
├── requirements.txt
└── README.md
```

## Design Notes

- **Pagination handled** in the repos endpoint — the script keeps fetching until it sees an incomplete page, so it works for users with hundreds of repos.
- **Self-contained HTML output**: Chart.js is loaded from a CDN, so the dashboard works offline only if the CDN script is cached. The rest of the dashboard (data, layout, styling) is fully inlined.
- **Stdlib HTTP**: using `urllib.request` instead of `requests` keeps the dependency surface tiny — no `pip install` needed to run the core tool.

## Getting a GitHub Token

1. Visit GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic)
2. Generate a new token with no special scopes (public data only)
3. Export it: `export GITHUB_TOKEN=<your_token>`

---

Built by **Hamza Guled** as part of an independent portfolio.
