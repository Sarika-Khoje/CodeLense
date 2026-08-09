"""
GitHub repo import: an alternative to manual ZIP upload. Downloads a
public repo's zipball from GitHub and funnels it through upload.py's exact
same extraction/safety logic (upload.save_and_extract) -- so this is a
different way to *get* a ZIP, not a second code path for handling one.
"""
import re

import requests

GITHUB_URL_RE = re.compile(
    r"^https?://github\.com/([A-Za-z0-9_.\-]+)/([A-Za-z0-9_.\-]+?)(?:\.git)?/?$"
)

REQUEST_TIMEOUT_SECONDS = 30


def parse_github_url(url: str) -> tuple[str, str]:
    match = GITHUB_URL_RE.match(url.strip())
    if not match:
        raise ValueError(
            "That doesn't look like a GitHub repository URL. "
            "Expected something like https://github.com/owner/repo."
        )
    return match.group(1), match.group(2)


def _get_default_branch(owner: str, repo: str) -> str:
    resp = requests.get(
        f"https://api.github.com/repos/{owner}/{repo}",
        timeout=REQUEST_TIMEOUT_SECONDS,
        headers={"Accept": "application/vnd.github+json"},
    )
    if resp.status_code == 404:
        raise ValueError(
            f"Repository {owner}/{repo} wasn't found. It may be private, "
            "misspelled, or removed -- CodeLense can only import public repos."
        )
    if resp.status_code == 403:
        raise ValueError(
            "GitHub's API rate-limited this request (unauthenticated requests are "
            "limited to 60/hour per IP). Try again in a bit."
        )
    resp.raise_for_status()
    return resp.json()["default_branch"]


def download_repo_zip(repo_url: str) -> bytes:
    """Returns the raw ZIP bytes for a public GitHub repo's default branch.
    Raises ValueError with a user-facing message for anything that isn't a
    server-side failure (bad URL, repo not found, rate limited)."""
    owner, repo = parse_github_url(repo_url)

    # Try the two overwhelmingly common default branch names directly
    # against codeload first, to avoid burning a call against GitHub's API
    # rate limit (60 unauthenticated requests/hour/IP) for the common case.
    for branch in ("main", "master"):
        resp = requests.get(
            f"https://codeload.github.com/{owner}/{repo}/zip/refs/heads/{branch}",
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        if resp.status_code == 200:
            return resp.content

    # Neither common name worked -- ask the API for the repo's actual
    # default branch name (could be anything, e.g. "develop").
    branch = _get_default_branch(owner, repo)
    resp = requests.get(
        f"https://codeload.github.com/{owner}/{repo}/zip/refs/heads/{branch}",
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    if resp.status_code == 404:
        raise ValueError(f"Couldn't download a zipball for {owner}/{repo}@{branch}.")
    resp.raise_for_status()
    return resp.content
