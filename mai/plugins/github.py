"""Read-only Actions status. Poll only repositories explicitly configured on the PC."""

import json
import os
import re
from threading import Lock
from time import monotonic
from urllib.request import Request, urlopen

_lock = Lock()
_cache = {}


def check(repo, token_allowed=False):
    if not re.fullmatch(r"[A-Za-z0-9-]{1,39}/[A-Za-z0-9_-][A-Za-z0-9_.-]{0,99}", repo):
        raise ValueError
    with _lock:
        key = (repo.lower(), token_allowed)
        previous = _cache.get(key)
        if previous and previous[0] > monotonic():
            return previous[1]
        headers = {"Accept": "application/vnd.github+json", "User-Agent": "Mai-PC"}
        if token_allowed and os.getenv("MAI_GITHUB_TOKEN"):
            headers["Authorization"] = "Bearer " + os.environ["MAI_GITHUB_TOKEN"]
        req = Request(
            "https://api.github.com/repos/" + repo + "/actions/runs?per_page=10",
            headers=headers,
        )
        try:
            with urlopen(req, timeout=8) as response:
                runs = json.load(response)["workflow_runs"]
            result = (
                "\n".join(
                    f"{r['conclusion'] or r['status']} · {r['name']} · #{r['run_number']} · {r['html_url']}"
                    for r in runs
                )
                or "No recent workflow runs."
            )
        except (ValueError, KeyError, OSError, TypeError):
            result = "GitHub unavailable. Check the repository and read access."
        if len(_cache) > 100:
            _cache.clear()
        _cache[key] = (monotonic() + 900, result)
        return result


def failures(repos):
    for repo in repos:
        for line in check(repo, True).splitlines():
            if line.startswith(("failure ·", "timed_out ·")):
                yield ("github", repo, line), f"Check failed workflow in {repo}."
