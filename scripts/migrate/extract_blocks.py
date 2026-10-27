"""Generic block extractor for Elementor-rendered pages and single posts.

It keeps only the page's own content region (data-elementor-type="wp-page" or
"single-post"), skipping nested header/footer templates ("wp-post") and post
loops ("loop"), and converts each leaf widget into a neutral block:
heading, text (sanitized HTML), image, gallery.

Usage:
  python3 -I extract_blocks.py <inventory-dir> <output-dir> news
  python3 -I extract_blocks.py <inventory-dir> <output-dir> pages slug1 slug2 ...
"""
import json
import pathlib
import re
import sys
from html import escape, unescape

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from wp_dom import VOID, by_class, parse  # noqa: E402

KEEP_TAGS = {"p", "br", "a", "strong", "em", "b", "i", "ul", "ol", "li", "blockquote"}
SKIP_KINDS = {"post-info", "theme-post-title", "spacer", "divider", "button", "post-navigation", "nav-menu",
              "navigation-menu", "shortcode", "copyright", "html", "menu-anchor", "icon", "social-icons"}
GALLERY_KINDS = {"image-gallery", "gallery", "image-carousel", "media-carousel"}


def widget_kind(node):
    for c in node.classes():
        if c.startswith("elementor-widget-") and c != "elementor-widget-container":
            return c[len("elementor-widget-"):]
    return None


def content_region(root):
    return root.find(lambda n: n.attrs.get("data-elementor-type") in ("single-post", "wp-page"))


def in_nested_template(node, region):
    n = node.parent
    while n is not None and n is not region:
        if n.tag and (n.attrs.get("data-elementor-type") in ("wp-post", "loop") or n.has_class("elementor-widget-shortcode")):
            return True
        n = n.parent
    return False


def clean_html(node):
    def ser(n):
        if n.tag is None:
            return escape(n.text, quote=False)
        inner = "".join(ser(c) for c in n.children)
        if n.tag not in KEEP_TAGS:
            return inner
        if n.tag == "a":
            href = n.attrs.get("href", "")
            return f'<a href="{escape(href, quote=True)}" target="_blank" rel="noopener">{inner}</a>'
        if n.tag in VOID:
            return f"<{n.tag}>"
        return f"<{n.tag}>{inner}</{n.tag}>"

    html = "".join(ser(c) for c in node.children)
    html = html.replace("\xa0", " ").replace("​", "")
    html = re.sub(r"\s+", " ", html)
    html = re.sub(r"<p>\s*</p>", "", html)
    return html.strip()


def image_src(img):
    best = None
    for part in (img.attrs.get("srcset") or "").split(","):
        bits = part.strip().split()
        if len(bits) == 2 and bits[1].endswith("w"):
            w = int(bits[1][:-1])
            if w <= 1600 and (best is None or w > best[0]):
                best = (w, bits[0])
    return best[1] if best else img.attrs.get("src")


def blocks_of(root):
    region = content_region(root)
    if region is None:
        return []
    blocks = []
    for w in region.find_all(lambda n: widget_kind(n) is not None):
        kind = widget_kind(w)
        if kind in SKIP_KINDS or in_nested_template(w, region):
            continue
        container = w.find(by_class("elementor-widget-container")) or w
        imgs = container.find_all(lambda n: n.tag == "img")
        if kind in GALLERY_KINDS or (kind == "image" and len(imgs) > 1):
            images = [{"src": image_src(i), "alt": i.attrs.get("alt", "")} for i in imgs if image_src(i)]
            if images:
                blocks.append({"type": "gallery", "images": images})
        elif kind == "image":
            if imgs:
                blocks.append({"type": "image", "src": image_src(imgs[0]), "alt": imgs[0].attrs.get("alt", "")})
        elif kind == "heading":
            text = container.text_content()
            if text:
                blocks.append({"type": "heading", "text": text})
        elif kind == "text-editor":
            html = clean_html(container)
            if re.sub(r"<[^>]+>", "", html).strip():
                blocks.append({"type": "text", "html": html})
    return blocks


def all_images(blocks):
    out = []
    for b in blocks:
        if b["type"] == "image":
            out.append(b["src"])
        elif b["type"] == "gallery":
            out.extend(i["src"] for i in b["images"])
    return out


def run_news(inv, out):
    categories = {c["id"]: c["slug"] for c in json.loads((inv / "categories.json").read_text())}
    posts = []
    for r in json.loads((inv / "news.json").read_text()):
        html = (inv / "html" / "news" / f"{r['slug']}.html").read_text(encoding="utf-8", errors="ignore")
        blocks = blocks_of(parse(html))
        images = all_images(blocks)
        posts.append({
            "id": f"wp-{r['id']}",
            "slug": r["slug"],
            "title": unescape(re.sub(r"<[^>]+>", "", r["title"]["rendered"])).strip(),
            "date": r["date"][:10],
            "category": categories.get((r.get("categories") or [0])[0], "news-event"),
            "cover": images[0] if images else None,
            "blocks": blocks,
            "source_url": r["link"],
        })
    posts.sort(key=lambda p: p["date"], reverse=True)
    (out / "news.json").write_text(json.dumps(posts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("news:", len(posts))
    for p in posts:
        print(f"  {p['date']} {p['category']:10} blocks={[b['type'][0] for b in p['blocks']]} cover={'y' if p['cover'] else 'n'}")


def run_pages(inv, out, slugs):
    titles = {p["slug"]: unescape(re.sub(r"<[^>]+>", "", p["title"]["rendered"])).strip()
              for p in json.loads((inv / "pages.json").read_text())}
    titles[""] = titles.get("", "Home")
    file_for = {"home": "home", "intelligent-reaction-discovery": "reaction", "intelligent-drug-discovery": "drug",
                "intelligent-materials-discovery": "materials", "future": "future", "our-research-topics": "topics"}
    pages = []
    for slug in slugs:
        html = (inv / "html" / f"{file_for.get(slug, slug)}.html").read_text(encoding="utf-8", errors="ignore")
        blocks = blocks_of(parse(html))
        title = titles.get(slug, "Home" if slug == "home" else slug)
        if blocks and blocks[0]["type"] in ("heading", "text") and re.sub(r"<[^>]+>", "", blocks[0].get("text") or blocks[0].get("html", "")).strip().lower() == title.lower():
            blocks[0]["is_title"] = True
        pages.append({"slug": slug, "title": title, "blocks": blocks})
        print(f"  page {slug}: {len(blocks)} blocks {[b['type'][0] for b in blocks]}")
    (out / "pages.json").write_text(json.dumps(pages, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    inv, out, mode = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), sys.argv[3]
    out.mkdir(parents=True, exist_ok=True)
    if mode == "news":
        run_news(inv, out)
    else:
        run_pages(inv, out, sys.argv[4:])


if __name__ == "__main__":
    main()
