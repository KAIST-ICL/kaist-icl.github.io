#!/usr/bin/env python3
"""Weekly press check for the KAIST Intelligent Chemistry Lab website.

Runs the Google News RSS queries listed in press-rules.json, applies the same
filters used to build press.json, drops anything already in press.json (by URL
or story_key) and writes the remaining candidates as JSON plus a Markdown
summary suitable for a pull-request body.

    python3 -I fetch_press.py --press press.json --rules press-rules.json \
        --out-json candidates.json --out-md candidates.md

Standard library only. Always exits 0; the candidate count goes to stdout.
"""

import argparse
import datetime
import email.utils
import html
import http.client
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

RSS_ENDPOINT = "https://news.google.com/rss/search"
ARTICLE_ENDPOINT = "https://news.google.com/rss/articles/%s?oc=5"
BATCH_ENDPOINT = "https://news.google.com/_/DotsSplashUi/data/batchexecute"
BATCH_RPC = "Fbv4je"
BATCH_CHUNK = 25

HTTP = {"requests": 0}  # requests actually sent in this process
NOTES = []            # human-facing warnings for the Markdown summary


# --------------------------------------------------------------------------- #
# HTTP
# --------------------------------------------------------------------------- #

def _budget(rules):
    return int(rules["http"].get("max_requests", 50))


def _spend(rules):
    if HTTP["requests"] >= _budget(rules):
        raise RuntimeError("request budget of %d exhausted" % _budget(rules))
    HTTP["requests"] += 1


def http_get(rules, url, max_bytes=1_000_000):
    """Budgeted GET. Returns (status, body_bytes)."""
    _spend(rules)
    req = urllib.request.Request(url, method="GET", headers={
        "User-Agent": rules["http"]["user_agent"],
        "Accept": "*/*",
        "Accept-Language": "ko,en;q=0.8",
    })
    try:
        with urllib.request.urlopen(req, timeout=rules["http"]["timeout_seconds"]) as resp:
            return resp.status, resp.read(max_bytes)
    except urllib.error.HTTPError as exc:
        return exc.code, b""
    except (OSError, http.client.HTTPException, ValueError) as exc:  # network boundary
        NOTES.append("GET failed: %s (%s)" % (url[:90], exc))
        return 0, b""


def http_post_form(rules, url, fields, max_bytes=2_000_000):
    """Budgeted form POST. Returns (status, body_bytes)."""
    _spend(rules)
    body = urllib.parse.urlencode(fields).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST", headers={
        "User-Agent": rules["http"]["user_agent"],
        "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8",
    })
    try:
        with urllib.request.urlopen(req, timeout=rules["http"]["timeout_seconds"]) as resp:
            return resp.status, resp.read(max_bytes)
    except urllib.error.HTTPError as exc:
        return exc.code, b""
    except (OSError, http.client.HTTPException, ValueError) as exc:  # network boundary
        NOTES.append("POST failed: %s (%s)" % (url[:90], exc))
        return 0, b""


def nap(rules):
    time.sleep(float(rules["http"].get("sleep_seconds", 1.2)))


# --------------------------------------------------------------------------- #
# Feeds
# --------------------------------------------------------------------------- #

def feed_url(query):
    return "%s?q=%s&%s" % (RSS_ENDPOINT,
                           urllib.parse.quote(query["q"], safe=""),
                           query["locale"])


def fetch_feeds(rules, cache_dir=None):
    """Return raw XML per query key, reading a cache directory when given."""
    feeds = {}
    for query in rules["queries"]:
        cached = os.path.join(cache_dir, "%s.xml" % query["key"]) if cache_dir else None
        if cached and os.path.exists(cached) and os.path.getsize(cached) > 500:
            with open(cached, "rb") as fh:
                feeds[query["key"]] = fh.read()
            continue
        status, data = http_get(rules, feed_url(query))
        if status != 200 or not data:
            NOTES.append("feed %s returned HTTP %s" % (query["key"], status))
            continue
        feeds[query["key"]] = data
        if cached:
            with open(cached, "wb") as fh:
                fh.write(data)
        nap(rules)
    return feeds


def _child_text(node, tag):
    el = node.find(tag)
    return (el.text or "").strip() if el is not None else ""


def parse_feed(xml_bytes, feed_key):
    items = []
    for node in ET.fromstring(xml_bytes).iter("item"):
        def text(tag, node=node):
            return _child_text(node, tag)

        source = node.find("source")
        snippet = re.sub(r"<[^>]+>", " ", html.unescape(text("description")))
        items.append({
            "feed": feed_key,
            "title_raw": html.unescape(text("title")),
            "link": text("link"),
            "gnews_id": text("guid") or _gnews_id(text("link")),
            "pub_date": text("pubDate"),
            "source_name": (source.text or "").strip() if source is not None else "",
            "source_url": (source.get("url") or "") if source is not None else "",
            "snippet": re.sub(r"\s+", " ", snippet).strip(),
        })
    return items


def _gnews_id(link):
    match = re.search(r"/rss/articles/([A-Za-z0-9_\-]+)", link or "")
    return match.group(1) if match else ""


# --------------------------------------------------------------------------- #
# Normalisation
# --------------------------------------------------------------------------- #

def domain_of(url):
    host = urllib.parse.urlsplit(url).netloc.lower()
    for prefix in ("www.", "m.", "news.", "biz.", "webzine.", "mobile."):
        if host.startswith(prefix):
            host = host[len(prefix):]
    return host


def denied_domain(rules, host):
    for denied, reason in rules["deny_domains"].items():
        if host == denied or host.endswith("." + denied):
            return reason
    return None


def allowed_domain(rules, host):
    return any(host == a or host.endswith("." + a) for a in rules["allow_domains"])


def clean_title(title_raw, source_name):
    title = title_raw.strip()
    if source_name and title.endswith(" - " + source_name):
        title = title[: -(len(source_name) + 3)].strip()
    else:
        title = re.sub(r"\s+-\s+[^-]{2,40}$", "", title).strip()
    return re.sub(r"\s+", " ", title)


def is_korean(text):
    return any("HANGUL" in unicodedata.name(ch, "") for ch in text if ch.strip())


def iso_date(pub_date):
    try:
        return email.utils.parsedate_to_datetime(pub_date).date().isoformat()
    except (TypeError, ValueError, IndexError):
        return ""


def slugify(text):
    text = unicodedata.normalize("NFKD", text).lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")


def outlet_slug(rules, host):
    if host in rules["outlet_slugs"]:
        return rules["outlet_slugs"][host]
    return slugify(host.split(".")[0]) or "outlet"


def outlet_name(rules, host, source_name):
    if host in rules["outlet_names"]:
        return rules["outlet_names"][host]
    name = source_name.strip()
    if not name or re.fullmatch(r"[a-z0-9.\-]+\.[a-z]{2,}", name.lower()):
        return host
    return name


def normalise_title(title):
    return re.sub(r"[\s\"'“”‘’]+", " ", title or "").strip().casefold()


def normalise_url(url):
    parts = urllib.parse.urlsplit(url or "")
    host = parts.netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    query = [(k, v) for k, v in urllib.parse.parse_qsl(parts.query)
             if not k.lower().startswith(("utm_", "fbclid", "gclid"))]
    query.sort()
    path = parts.path.rstrip("/")
    return "%s%s%s" % (host, path, "?" + urllib.parse.urlencode(query) if query else "")


# --------------------------------------------------------------------------- #
# Story keys and the keyword gate
# --------------------------------------------------------------------------- #

def story_key_for(rules, text, date):
    for story in rules["stories"]:
        if story.get("from") and date and date < story["from"]:
            continue
        if story.get("to") and date and date > story["to"]:
            continue
        low = text.lower()
        if any(term.lower() in low for term in story["any"]):
            return story["key"], story.get("publication_id")
    return fallback_story_key(rules, text, date), None


def fallback_story_key(rules, text, date):
    conf = rules["fallback_story_key"]
    stop = set(conf["stopwords"])
    tokens = [t for t in re.split(r"[^0-9A-Za-z가-힣]+", text) if t and t.lower() not in stop]
    stem = "-".join(slugify(t) or t for t in tokens[: conf["tokens"]])
    return "%s-%s" % ((date or "unknown")[:7], stem or "untitled")


def passes_keywords(rules, text):
    low = text.lower()
    has_inst = any(t.lower() in low for t in rules["require"]["institution_any"])
    has_topic = any(t.lower() in low for t in rules["require"]["topic_any"])
    return has_inst, has_topic


def kind_for(rules, host, title):
    low = title.lower()
    if any(host == d or host.endswith("." + d) for d in rules["kinds"]["press_release_domains"]):
        return "press-release"
    if any(p.lower() in low for p in rules["kinds"]["interview_title_any"]):
        return "interview"
    if any(p.lower() in low for p in rules["kinds"]["column_title_any"]):
        return "column"
    return rules["kinds"]["default"]


def make_summary(title, limit=160):
    text = re.sub(r"\s+", " ", title).strip().strip("\"'“”‘’")
    text = re.sub(r"[·]{2,}|\.{3,}|…", " ", text).strip()
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


# --------------------------------------------------------------------------- #
# Selection
# --------------------------------------------------------------------------- #

def select(rules, items):
    """Filter, cluster and annotate RSS items. Returns (kept, dropped)."""
    staged, dropped = [], []
    for item in items:
        host = domain_of(item["source_url"] or item["link"])
        reason = denied_domain(rules, host)
        if reason:
            dropped.append((item, "%s (%s)" % (reason, host)))
            continue
        date = iso_date(item["pub_date"])
        if not date:
            dropped.append((item, "unparseable pubDate"))
            continue
        title = clean_title(item["title_raw"], item["source_name"])
        blob = title + " " + item["snippet"]
        key, pub_id = story_key_for(rules, blob, date)
        has_inst, has_topic = passes_keywords(rules, blob)
        staged.append({"item": item, "host": host, "date": date, "title": title,
                       "story_key": key, "publication_id": pub_id,
                       "inst": has_inst, "topic": has_topic})

    if rules["require"]["inherit_from_story_cluster"]:
        inst_ok = {s["story_key"] for s in staged if s["inst"]}
        topic_ok = {s["story_key"] for s in staged if s["topic"]}
        for s in staged:
            s["inst"] = s["inst"] or s["story_key"] in inst_ok
            s["topic"] = s["topic"] or s["story_key"] in topic_ok

    kept = []
    for s in staged:
        if not s["inst"]:
            dropped.append((s["item"], "no KAIST/카이스트 context in headline or story cluster"))
        elif not s["topic"]:
            dropped.append((s["item"], "no chemistry/AI/drug/molecule context"))
        else:
            kept.append(s)
    return kept, dropped


# --------------------------------------------------------------------------- #
# Google News link resolution
# --------------------------------------------------------------------------- #

def resolve_params(rules, gnews_id):
    """GET the interstitial page and read its per-article timestamp/signature."""
    status, body = http_get(rules, ARTICLE_ENDPOINT % gnews_id)
    if status != 200 or not body:
        return None
    text = body.decode("utf-8", "replace")
    ts = re.search(r'data-n-a-ts="(\d+)"', text)
    sg = re.search(r'data-n-a-sg="([^"]+)"', text)
    if not (ts and sg):
        return None
    return int(ts.group(1)), sg.group(1)


def _rpc_payload(gnews_id, timestamp, signature):
    inner = ["garturlreq",
             [["X", "X", ["X", "X"], None, None, 1, 1, "US:en", None, 1,
               None, None, None, None, None, 0, 1],
              "X", "X", 1, [1, 1, 1], 1, 1, None, 0, 0, None, 0],
             gnews_id, timestamp, signature]
    return json.dumps(inner)


def resolve_urls(rules, triples):
    """triples: [(gnews_id, ts, sg)] -> {gnews_id: publisher_url}."""
    resolved = {}
    for start in range(0, len(triples), BATCH_CHUNK):
        chunk = triples[start:start + BATCH_CHUNK]
        rpcs = [[BATCH_RPC, _rpc_payload(gid, ts, sg), None, str(n + 1)]
                for n, (gid, ts, sg) in enumerate(chunk)]
        status, body = http_post_form(rules, BATCH_ENDPOINT,
                                      {"f.req": json.dumps([rpcs])})
        if status != 200 or not body:
            NOTES.append("URL-decode RPC returned HTTP %s for %d items" % (status, len(chunk)))
            continue
        for index, url in _parse_batch(body.decode("utf-8", "replace")).items():
            if 1 <= index <= len(chunk):
                resolved[chunk[index - 1][0]] = url
        nap(rules)
    return resolved


def _parse_batch(text):
    out = {}
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("[["):
            continue
        try:
            envelope = json.loads(line)
        except ValueError:
            continue
        for row in envelope:
            if not (isinstance(row, list) and len(row) >= 7 and row[0] == "wrb.fr"):
                continue
            if not isinstance(row[2], str):
                continue
            try:
                payload = json.loads(row[2])
            except ValueError:
                continue
            if not (isinstance(payload, list) and len(payload) >= 2
                    and isinstance(payload[1], str)):
                continue
            if isinstance(row[6], str) and row[6].isdigit():
                out[int(row[6])] = payload[1]
            else:
                NOTES.append("URL-decode reply had an unusable index: %r" % (row[6],))
    return out


# --------------------------------------------------------------------------- #
# Entry assembly
# --------------------------------------------------------------------------- #

def build_entries(rules, kept, used_ids=(), resolve=True):
    triples, needs = [], []
    if resolve:
        for s in kept:
            params = resolve_params(rules, s["item"]["gnews_id"])
            nap(rules)
            if params:
                triples.append((s["item"]["gnews_id"], params[0], params[1]))
                needs.append(s)
            else:
                NOTES.append("could not read redirect parameters for: %s" % s["title"][:70])
    resolved = resolve_urls(rules, triples) if triples else {}

    taken = set(used_ids)
    entries = []
    for s in sorted(kept, key=lambda x: (x["date"], x["host"]), reverse=True):
        host = s["host"]
        base = "%s-%s" % (s["date"], outlet_slug(rules, host))
        entry_id, bump = base, 1
        while entry_id in taken:
            bump += 1
            entry_id = "%s-%d" % (base, bump)
        taken.add(entry_id)

        url = resolved.get(s["item"]["gnews_id"]) or s["item"]["link"]
        entries.append({
            "id": entry_id,
            "title": s["title"],
            "outlet": outlet_name(rules, host, s["item"]["source_name"]),
            "date": s["date"],
            "url": url,
            "lang": "ko" if is_korean(s["title"]) else "en",
            "story_key": s["story_key"],
            "summary": make_summary(s["title"]),
            "related_publication_id": s["publication_id"],
            "kind": kind_for(rules, host, s["title"]),
            "_gnews_id": s["item"]["gnews_id"],
            "_host": host,
            "_unresolved": url == s["item"]["link"],
            "_unknown_outlet": not allowed_domain(rules, host),
        })
    return entries


# --------------------------------------------------------------------------- #
# Markdown
# --------------------------------------------------------------------------- #

def render_markdown(entries, suppressed, dropped, request_count):
    """`suppressed` is the list of kept items already covered by press.json."""
    lines = ["# Weekly press check — Intelligent Chemistry Lab", ""]
    today = datetime.date.today().isoformat()
    lines.append("Run on %s; %d HTTP request(s) to news.google.com." % (today, request_count))
    lines.append("")
    if not entries:
        lines.append("**No new press items.** %d feed item(s) already covered by "
                     "`press.json`, %d filtered out by the rules."
                     % (len(suppressed), len(dropped)))
    else:
        lines.append("**%d new candidate(s)** for `press.json`. "
                     "%d feed item(s) were already covered, %d filtered out."
                     % (len(entries), len(suppressed), len(dropped)))
        lines += ["", "| Date | Outlet | Title | Story | Kind |",
                  "| --- | --- | --- | --- | --- |"]
        for e in entries:
            lines.append("| %s | %s | [%s](%s) | `%s` | %s |" % (
                e["date"], e["outlet"], e["title"].replace("|", "\\|"),
                e["url"], e["story_key"], e["kind"]))
        lines += ["", "## Before merging", ""]
        lines.append("- Rewrite each `summary`: the script copies the headline, so the "
                     "field is a placeholder, not a paraphrase.")
        lines.append("- Set `related_publication_id` for items whose story is not yet in "
                     "`press-rules.json`.")
        lines.append("- Confirm `kind` for anything that may be an interview or a column; "
                     "it is assigned from the headline and the outlet only.")
        unresolved = [e for e in entries if e["_unresolved"]]
        if unresolved:
            lines.append("- %d item(s) kept their news.google.com link because resolving "
                         "the publisher URL failed: %s"
                         % (len(unresolved), ", ".join(e["id"] for e in unresolved)))
        unknown = [e for e in entries if e["_unknown_outlet"]]
        if unknown:
            lines.append("- %d item(s) come from outlets not in `allow_domains`; check they "
                         "are news media and add them: %s"
                         % (len(unknown), ", ".join(sorted({e["outlet"] for e in unknown}))))
    held = [s for s in suppressed if s.get("held_by") == "story_key"]
    if held:
        lines += ["", "## Already-covered stories (not added)", "",
                  "These outlets are new but their story is already in `press.json`. "
                  "Add any you want listed separately:", ""]
        for s in sorted(held, key=lambda x: x["date"], reverse=True):
            lines.append("- %s %s — `%s` — %s" % (s["date"], s["outlet"], s["story_key"],
                                                  s["title"][:80]))
    if dropped:
        lines += ["", "## Filtered out", ""]
        buckets = {}
        for item, reason in dropped:
            buckets.setdefault(reason.split(" (")[0], []).append(item["title_raw"][:70])
        for reason in sorted(buckets):
            lines.append("- **%s** — %d item(s): %s"
                         % (reason, len(buckets[reason]), "; ".join(buckets[reason][:4])))
    if NOTES:
        lines += ["", "## Warnings", ""] + ["- %s" % n for n in NOTES]
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #

def run(args):
    with open(args.rules, encoding="utf-8") as fh:
        rules = json.load(fh)

    existing = []
    if os.path.exists(args.press):
        with open(args.press, encoding="utf-8") as fh:
            existing = json.load(fh)
    known_urls = {normalise_url(e.get("url", "")) for e in existing}
    known_titles = {normalise_title(e.get("title", "")) for e in existing}
    known_keys = {e.get("story_key") for e in existing}
    known_ids = {e.get("id") for e in existing}

    feeds = fetch_feeds(rules, cache_dir=args.cache)
    items, seen = [], set()
    for key, xml_bytes in feeds.items():
        for item in parse_feed(xml_bytes, key):
            if item["gnews_id"] and item["gnews_id"] not in seen:
                seen.add(item["gnews_id"])
                items.append(item)

    kept, dropped = select(rules, items)
    fresh, suppressed = [], []
    for s in kept:
        # Same article: the feed link, or the headline (press.json keeps the
        # publisher URL once resolved, so the feed link stops matching).
        same = (normalise_url(s["item"]["link"]) in known_urls
                or normalise_title(s["title"]) in known_titles)
        by_key = s["story_key"] in known_keys
        if same or by_key:
            suppressed.append({
                "date": s["date"], "outlet": outlet_name(rules, s["host"],
                                                         s["item"]["source_name"]),
                "title": s["title"], "story_key": s["story_key"],
                "held_by": "same-article" if same else "story_key",
            })
        else:
            fresh.append(s)

    entries = build_entries(rules, fresh, used_ids=known_ids)
    entries = [e for e in entries if normalise_url(e["url"]) not in known_urls]
    public = [{k: v for k, v in e.items() if not k.startswith("_")} for e in entries]

    with open(args.out_json, "w", encoding="utf-8") as fh:
        json.dump(public, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    with open(args.out_md, "w", encoding="utf-8") as fh:
        fh.write(render_markdown(entries, suppressed, dropped, HTTP["requests"]))

    print("feed items: %d | kept by rules: %d | already in press.json: %d | "
          "requests: %d" % (len(items), len(kept), len(suppressed), HTTP["requests"]))
    print("candidates: %d" % len(public))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--press", required=True, help="existing press.json")
    parser.add_argument("--rules", required=True, help="press-rules.json")
    parser.add_argument("--out-json", required=True, help="new candidates, JSON array")
    parser.add_argument("--out-md", required=True, help="pull-request body, Markdown")
    parser.add_argument("--cache", help="directory of cached feed XML (offline reruns)")
    args = parser.parse_args()
    try:
        run(args)
    except Exception as exc:  # noqa: BLE001  # last-resort guard: the unattended weekly job must always exit 0 and report
        print("fetch_press: %s: %s" % (type(exc).__name__, exc), file=sys.stderr)
        print("candidates: 0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
