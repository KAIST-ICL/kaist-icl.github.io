"""Extract member cards (current and alumni) from the rendered member pages.

Usage: python3 -I parse_people.py <inventory-dir> <output-dir>
"""
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from wp_dom import articles, by_class, parse  # noqa: E402

NAME_RE = re.compile(r"^(?P<en>[^()]+?)\s*(?:\((?P<ko>[^)]+)\))?\s*$")


def inside_repeater(node):
    n = node.parent
    while n is not None:
        if n.has_class("ae-acf-repeater-item") if n.tag else False:
            return True
        n = n.parent
    return False


def extract(article, group):
    post_id = int(re.sub(r"\D", "", article.attrs.get("id", "0")) or 0)
    img = article.find(lambda n: n.tag == "img")
    texts = []
    for w in article.find_all(by_class("elementor-widget-text-editor")):
        if inside_repeater(w):
            continue
        t = w.text_content()
        if t:
            texts.append(t)
    timeline = []
    for item in article.find_all(by_class("ae-acf-repeater-item")):
        cells = [w.text_content() for w in item.find_all(by_class("elementor-widget-text-editor"))]
        cells = [c for c in cells if c]
        if cells:
            timeline.append({"period": cells[0], "role": " ".join(cells[1:]) if len(cells) > 1 else ""})
    links = [a.attrs.get("href") for a in article.find_all(lambda n: n.tag == "a" and n.attrs.get("href"))]
    links = [u for u in links if u and "wooyoun.kaist.ac.kr" not in u]
    raw_name = texts[0] if texts else ""
    m = NAME_RE.match(raw_name)
    name_en = (m.group("en").strip() if m else raw_name)
    name_ko = (m.group("ko").strip() if m and m.group("ko") else "")
    return {
        "id": f"wp-{post_id}",
        "group": group,
        "name": name_en,
        "name_ko": name_ko,
        "topic": texts[1] if len(texts) > 1 else "",
        "extra_texts": texts[2:],
        "role": timeline[0]["role"] if timeline else "",
        "timeline": timeline,
        "photo_url": img.attrs.get("src") if img else None,
        "photo_alt": img.attrs.get("alt", "") if img else "",
        "links": links,
    }


def main():
    inv = pathlib.Path(sys.argv[1])
    out = pathlib.Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    people = []
    for page, group in (("members-current", "current"), ("members-past", "alumni")):
        root = parse((inv / "html" / f"{page}.html").read_text(encoding="utf-8", errors="ignore"))
        for a in articles(root, "members"):
            people.append(extract(a, group))
    (out / "people.json").write_text(json.dumps(people, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("people:", len(people), {g: sum(1 for p in people if p["group"] == g) for g in ("current", "alumni")})
    for p in people:
        print(f"  {p['group']:7} {p['name']} ({p['name_ko']}) | {p['topic'][:40]!r} | {p['role'][:40]!r} | tl={len(p['timeline'])} photo={'y' if p['photo_url'] else 'n'} extra={p['extra_texts'][:2]}")


if __name__ == "__main__":
    main()
