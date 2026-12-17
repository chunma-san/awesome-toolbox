"""Refresh public repository availability without changing GitHub stars."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import datetime as dt
import json
from pathlib import Path
import re
import urllib.error
import urllib.request

from star_importer import FILES, GitHub, render


def availability(token, name):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+", name):
        raise ValueError(f"Invalid GitHub repository name: {name!r}")
    request = urllib.request.Request(
        "https://api.github.com/repos/" + name,
        headers={"Authorization": "Bearer " + token,
                 "Accept": "application/vnd.github+json",
                 "User-Agent": "awesome-toolbox-audit"},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            repository = json.load(response)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return "unavailable"
        if error.code == 451:
            return "restricted"
        if error.code == 403:
            payload = json.load(error)
            if payload.get("message") == "Repository access blocked":
                reason = (payload.get("block") or {}).get("reason")
                return "restricted" if reason in {"dmca", "legal"} else "blocked"
        raise RuntimeError(f"GitHub returned HTTP {error.code} while checking {name}") from None
    return "unavailable" if repository["private"] else "available"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--force", action="store_true", help="check even if today's audit completed")
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    token = Path(config["token_file"]).read_text(encoding="utf-8").strip()
    api = GitHub(token)
    target, branch = config["repository"], config.get("branch", "main")
    if api.call(f"/repos/{target}")["private"]:
        raise ValueError("The audit expects a public catalog")
    base = api.call(f"/repos/{target}/git/ref/heads/{branch}")["object"]["sha"]
    db = json.loads(api.content(target, "catalog.json", base))
    today = dt.datetime.now(dt.timezone.utc).date().isoformat()
    if db.get("availabilityChecked") == today and not args.force:
        print("Repository availability was already checked today.")
        return

    with ThreadPoolExecutor(max_workers=6) as pool:
        for project, state in zip(db["projects"], pool.map(
            lambda name: availability(token, name), (p["name"] for p in db["projects"]),
        ), strict=True):
            project["availability"] = state

    db["availabilityChecked"] = today
    files = render(db, api.content(target, "catalog.template.html", base),
                   api.content(target, "README.md", base))
    if set(files) != set(FILES):
        raise ValueError("Unexpected catalog exports")
    api.publish(target, branch, base, files)
    api.verify(target, branch, files)
    for state in ("available", "unavailable", "restricted", "blocked"):
        print(f"{state}: {sum(p['availability'] == state for p in db['projects'])}")


if __name__ == "__main__":
    main()
