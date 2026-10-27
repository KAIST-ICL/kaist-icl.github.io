"""Extract papers, book chapters and patents from the rendered WordPress list page.

The ACF fields (numbering, authors, venue, link) are not in the REST API, so the
rendered HTML of /our-research-paper/ is the source. REST data adds dates/slugs.

Usage: python3 -I parse_catalog.py <inventory-dir> <output-dir>
"""
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from wp_dom import articles, by_class, parse  # noqa: E402

YEAR_RE = re.compile(r"\b(19|20)\d{2}\b")


def extract(article):
    post_id = int(re.sub(r"\D", "", article.attrs.get("id", "0")) or 0)
    classes = article.classes()
    numbering = article.find(by_class("numbering"))
    number = int(re.sub(r"\D", "", numbering.text_content()) or 0) if numbering else None
    title_node = article.find(by_class("pub-title"))
    link = title_node.find(lambda n: n.tag == "a") if title_node else None
    title = (link or title_node).text_content() if title_node else ""
    url = link.attrs.get("href") if link else None
    texts = []
    for w in article.find_all(by_class("elementor-widget-text-editor")):
        if numbering and (w is numbering or any(p is numbering for p in ancestors(w))):
            continue
        texts.append(w.text_content())
    texts = [t for t in texts if t]
    status = "preprint" if "publication_status-preprint" in classes else "published"
    return {"wp_id": post_id, "number": number, "title": title, "url": url, "texts": texts, "status": status}


def ancestors(node):
    n = node.parent
    while n is not None:
        yield n
        n = n.parent


def year_of(texts, fallback_date):
    for t in reversed(texts):
        years = [int(m.group(0)) for m in YEAR_RE.finditer(t)]
        if years:
            return max(years)
    return int(fallback_date[:4]) if fallback_date else None


def main():
    inv = pathlib.Path(sys.argv[1])
    out = pathlib.Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    root = parse((inv / "html" / "papers.html").read_text(encoding="utf-8", errors="ignore"))
    rest = {}
    for name in ("paper", "books_chapter", "patent"):
        for item in json.loads((inv / f"{name}.json").read_text()):
            rest[item["id"]] = item

    publications = []
    for a in articles(root, "paper"):
        e = extract(a)
        r = rest.get(e["wp_id"], {})
        authors = e["texts"][0] if e["texts"] else ""
        venue = e["texts"][1] if len(e["texts"]) > 1 else ""
        publications.append({
            "id": f"wp-{e['wp_id']}",
            "number": e["number"],
            "status": e["status"],
            "title": e["title"],
            "authors": authors,
            "venue": venue,
            "year": year_of(e["texts"], r.get("date")),
            "url": e["url"],
            "extra": e["texts"][2:],
            "wp_date": r.get("date"),
        })
    publications.sort(key=lambda p: (p["status"] != "published", -(p["number"] or 0)))

    books = []
    for a in articles(root, "books_chapter"):
        e = extract(a)
        r = rest.get(e["wp_id"], {})
        books.append({"id": f"wp-{e['wp_id']}", "number": e["number"], "title": e["title"], "url": e["url"],
                      "details": e["texts"], "year": year_of(e["texts"], r.get("date"))})
    books.sort(key=lambda b: -(b["number"] or 0))

    patents = []
    for a in articles(root, "patent"):
        e = extract(a)
        r = rest.get(e["wp_id"], {})
        patents.append({"id": f"wp-{e['wp_id']}", "number": e["number"], "title": e["title"], "url": e["url"],
                        "details": e["texts"], "year": year_of(e["texts"], r.get("date"))})
    patents.sort(key=lambda b: -(b["number"] or 0))

    for name, data in (("publications", publications), ("books", books), ("patents", patents)):
        (out / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{name}: {len(data)}")
    missing_title = [p["id"] for p in publications if not p["title"]]
    missing_url = [p["id"] for p in publications if not p["url"]]
    print("publications without title:", missing_title)
    print("publications without url:", len(missing_url))
    print("status counts:", {s: sum(1 for p in publications if p["status"] == s) for s in ("published", "preprint")})
    print("text-field count distribution:", {k: sum(1 for p in publications if len(p["extra"]) + 2 == k or (len(p['extra']) == 0 and k == (2 if p['venue'] else 1))) for k in (1, 2, 3, 4)})


if __name__ == "__main__":
    main()
