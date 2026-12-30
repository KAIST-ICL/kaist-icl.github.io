#!/usr/bin/env python3
"""Add the press items found by fetch_press.py to the site data (used by weekly-press.yml).

Usage: python3 -I apply_press.py <candidates.json> <src/data/press.json>

Items whose url, id or story_key is new are added. Standard library only.
"""
import json
import sys


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def apply_press(cands, press):
    urls = {p.get("url") for p in press}
    keys = {p.get("story_key") for p in press if p.get("story_key")}
    ids = {p.get("id") for p in press}
    added = 0
    for c in cands:
        if c.get("url") in urls or (c.get("story_key") and c["story_key"] in keys) or c.get("id") in ids:
            continue
        press.append(c)
        urls.add(c.get("url"))
        ids.add(c.get("id"))
        added += 1
    press.sort(key=lambda p: p.get("date") or "", reverse=True)
    return added


def main():
    cand_path, data_path = sys.argv[1:3]
    cands = load(cand_path)
    if isinstance(cands, dict):
        cands = cands.get("candidates") or cands.get("items") or []
    press = load(data_path)
    added = apply_press(cands, press)
    if added:
        with open(data_path, "w", encoding="utf-8") as fh:
            json.dump(press, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
    print(f"press: {added} added")


if __name__ == "__main__":
    main()
