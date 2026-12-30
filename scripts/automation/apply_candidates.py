#!/usr/bin/env python3
"""Apply weekly-check candidates to the site data (used by the GitHub Actions workflows).

Usage: python3 -I apply_candidates.py publications <candidates.json> <src/data/publications.json>
       python3 -I apply_candidates.py press <candidates.json> <src/data/press.json>

Publications: only candidates with has_lab_coauthor == true are added (lab policy:
professor-only papers are not listed); the rest stay in the PR summary for a human.
Press: candidates whose url or story_key is new are appended. Standard library only.
"""
import datetime
import json
import re
import sys


def norm_title(t):
    return re.sub(r"[^a-z0-9]+", "", (t or "").lower())


def norm_doi(d):
    d = (d or "").lower().strip()
    return re.sub(r"^https?://(dx\.)?doi\.org/", "", d)


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def dump(path, data):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def apply_publications(cands, pubs):
    dois = {norm_doi(p.get("doi") or p.get("url")) for p in pubs if (p.get("doi") or p.get("url"))}
    titles = {norm_title(p.get("title")) for p in pubs}
    today = datetime.date.today().isoformat()
    added, skipped = [], []
    for c in cands:
        old = next((p for p in pubs if p.get("status") == "preprint" and norm_title(p.get("title")) == norm_title(c.get("title"))), None)
        if old and not c.get("is_preprint") and c.get("doi"):
            # the paper came out: same record, same id, so links from the research pages stay
            n = max((p.get("number") or 0 for p in pubs if p.get("status") == "published"), default=0) + 1
            old.update(status="published", number=n, venue=c.get("venue") or "", year=c.get("year"), doi=norm_doi(c["doi"]), url=f"https://doi.org/{norm_doi(c['doi'])}")
            pubs.remove(old)
            pubs.insert(0, old)
            added.append(old)
            continue
        if norm_doi(c.get("doi")) in dois or norm_title(c.get("title")) in titles:
            continue
        if not c.get("has_lab_coauthor"):
            skipped.append(c)
            continue
        status = "preprint" if c.get("is_preprint") else "published"
        numbers = [p.get("number") or 0 for p in pubs if p.get("status") == status]
        entry = {
            "id": f"openalex-{(c.get('openalex_id') or c.get('id') or norm_title(c.get('title'))[:40])}".replace("https://openalex.org/", ""),
            "number": (max(numbers) if numbers else 0) + 1,
            "status": status,
            "title": c.get("title") or "",
            "authors": ", ".join(c.get("authors") or []),
            "venue": c.get("venue") or "",
            "year": c.get("year"),
            "url": (f"https://doi.org/{norm_doi(c['doi'])}" if c.get("doi") else c.get("url")) or None,
            "extra": "",
            "wp_date": today,
            "doi": norm_doi(c.get("doi")) or None,
        }
        pubs.insert(0, entry)
        titles.add(norm_title(entry["title"]))
        added.append(entry)
    return added, skipped


def apply_press(cands, press):
    urls = {p.get("url") for p in press}
    keys = {p.get("story_key") for p in press if p.get("story_key")}
    ids = {p.get("id") for p in press}
    added = []
    for c in cands:
        if c.get("url") in urls or (c.get("story_key") and c["story_key"] in keys) or c.get("id") in ids:
            continue
        press.append(c)
        urls.add(c.get("url"))
        ids.add(c.get("id"))
        added.append(c)
    press.sort(key=lambda p: p.get("date") or "", reverse=True)
    return added, []


def main():
    kind, cand_path, data_path = sys.argv[1:4]
    cands = load(cand_path)
    if isinstance(cands, dict):
        cands = cands.get("candidates") or cands.get("items") or []
    data = load(data_path)
    added, skipped = (apply_publications if kind == "publications" else apply_press)(cands, data)
    if added:
        dump(data_path, data)
    summary = cand_path.replace("-candidates.json", "-summary.md")
    try:
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write(f"\n\n---\nApplied to `{data_path}`: {len(added)} item(s).")
            if skipped:
                fh.write(f" Not applied (no lab co-author matched; add manually if the policy allows): {len(skipped)}.\n")
                for c in skipped:
                    fh.write(f"- {c.get('title')} ({c.get('venue')}, {c.get('year')})\n")
    except OSError:
        pass
    print(f"{kind}: {len(added)} added, {len(skipped)} left for review")


if __name__ == "__main__":
    main()
