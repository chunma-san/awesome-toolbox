"""Rebuild or check the public catalog without using GitHub credentials."""

import argparse
import json
from pathlib import Path

from star_importer import render


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="report stale files without writing")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    data = json.loads((root / "catalog.json").read_text(encoding="utf-8"))
    template = (root / "catalog.template.html").read_text(encoding="utf-8")
    readme = (root / "README.md").read_text(encoding="utf-8")
    stale = []
    for name, content in render(data, template, readme).items():
        path = root / name
        if path.exists() and path.read_text(encoding="utf-8") == content:
            continue
        stale.append(name)
        if not args.check:
            path.write_text(content, encoding="utf-8", newline="\n")
    if stale:
        print(("Catalog files out of date: " if args.check else "Updated: ") + ", ".join(stale))
        return int(args.check)
    print(f"Catalog files match ({data['total']} projects).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
