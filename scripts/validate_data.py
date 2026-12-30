#!/usr/bin/env python3
"""Validate the JSON data files that the site is built from (run in CI before the build).
Usage: python3 -I scripts/validate_data.py [src/data]
"""
import json
import pathlib
import re
import sys

REQUIRED = {
    "publications.json": ["id", "number", "status", "title", "authors", "venue", "year", "url"],
    "books.json": ["id", "title"],
    "patents.json": ["id", "title"],
    "people.json": ["id", "name", "group", "role"],
    "news.json": ["id", "slug", "title", "date", "text"],
    "press.json": ["id", "title", "outlet", "date", "url", "lang", "story_key"],
}
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def main():
    root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "src/data")
    errors = []
    for name, fields in REQUIRED.items():
        path = root / name
        if not path.exists():
            errors.append(f"{name}: missing file")
            continue
        items = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(items, list):
            errors.append(f"{name}: not a list")
            continue
        ids = set()
        for i, it in enumerate(items):
            for f in fields:
                if f not in it:
                    errors.append(f"{name}[{i}]: missing {f}")
            key = it.get("id", it.get("slug"))
            if key in ids:
                errors.append(f"{name}[{i}]: duplicate id {key}")
            ids.add(key)
            if "date" in it and not DATE.match(str(it["date"])):
                errors.append(f"{name}[{i}]: bad date {it['date']!r}")
            if name == "people.json" and it.get("group") not in ("current", "alumni"):
                errors.append(f"{name}[{i}] {it.get('name')}: group must be current or alumni")
            if name == "publications.json" and (it.get("status") not in ("published", "preprint") or not isinstance(it.get("year"), int) or not isinstance(it.get("number"), int)):
                errors.append(f"{name}[{i}] {it.get('title')}: status must be published or preprint, year and number must be numbers")
            for f in ("photo", "cover"):
                if it.get(f) and not (root.parent.parent / "public" / it[f].lstrip("/")).is_file():
                    errors.append(f"{name}[{i}]: no file public{it[f]}")
            url = it.get("url")
            if url and not str(url).startswith(("http://", "https://")):
                errors.append(f"{name}[{i}]: bad url {url!r}")
        print(f"{name}: {len(items)} records")
    for e in errors[:50]:
        print("ERROR", e)
    if errors:
        print(f"{len(errors)} error(s)")
        sys.exit(1)
    print("data OK")


if __name__ == "__main__":
    main()
