"""Tests for DevMetrics Dashboard."""
import pytest
from devmetrics import compute_metrics, render_html
from pathlib import Path


@pytest.fixture
def sample_user():
    return {
        "login": "octocat",
        "name": "The Octocat",
        "bio": "Test bio",
        "avatar_url": "https://example.com/avatar.png",
        "followers": 100,
        "following": 5,
    }


@pytest.fixture
def sample_repos():
    return [
        {"name": "repo1", "fork": False, "language": "Python", "stargazers_count": 10,
         "forks_count": 2, "size": 500, "html_url": "https://github.com/octocat/repo1",
         "description": "First repo", "created_at": "2023-01-15T00:00:00Z",
         "updated_at": "2024-06-01T00:00:00Z"},
        {"name": "repo2", "fork": False, "language": "JavaScript", "stargazers_count": 5,
         "forks_count": 1, "size": 200, "html_url": "https://github.com/octocat/repo2",
         "description": "", "created_at": "2024-03-20T00:00:00Z",
         "updated_at": "2024-05-15T00:00:00Z"},
        {"name": "repo3", "fork": False, "language": "Python", "stargazers_count": 0,
         "forks_count": 0, "size": 50, "html_url": "https://github.com/octocat/repo3",
         "description": None, "created_at": "2024-08-10T00:00:00Z",
         "updated_at": "2024-08-10T00:00:00Z"},
        {"name": "forked", "fork": True, "language": "Python", "stargazers_count": 100,
         "forks_count": 50, "size": 1000, "html_url": "https://github.com/octocat/forked",
         "description": "", "created_at": "2024-01-01T00:00:00Z",
         "updated_at": "2024-01-01T00:00:00Z"},
    ]


def test_compute_metrics_excludes_forks(sample_user, sample_repos):
    metrics = compute_metrics(sample_user, sample_repos)
    assert metrics["public_repos_count"] == 3  # excludes the fork


def test_compute_metrics_aggregates_stars_and_forks(sample_user, sample_repos):
    metrics = compute_metrics(sample_user, sample_repos)
    assert metrics["total_stars"] == 15  # 10 + 5 + 0
    assert metrics["total_forks"] == 3   # 2 + 1 + 0


def test_compute_metrics_counts_languages(sample_user, sample_repos):
    metrics = compute_metrics(sample_user, sample_repos)
    assert metrics["languages"] == {"Python": 2, "JavaScript": 1}


def test_compute_metrics_groups_repos_by_year(sample_user, sample_repos):
    metrics = compute_metrics(sample_user, sample_repos)
    assert metrics["repos_by_year"] == {"2023": 1, "2024": 2}


def test_compute_metrics_top_repos_sorted_by_stars(sample_user, sample_repos):
    metrics = compute_metrics(sample_user, sample_repos)
    top = metrics["top_repos"]
    assert top[0]["name"] == "repo1"  # 10 stars
    assert top[1]["name"] == "repo2"  # 5 stars


def test_render_html_creates_file(sample_user, sample_repos, tmp_path):
    metrics = compute_metrics(sample_user, sample_repos)
    out = tmp_path / "dashboard.html"
    render_html(metrics, str(out))
    assert out.exists()
    content = out.read_text()
    assert "The Octocat" in content
    assert "repo1" in content
    assert "Chart.js" in content or "chart.js" in content
