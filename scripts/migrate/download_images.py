"""Download the images referenced by the migrated data into public/images and rewrite the references.

Usage: python3 -I download_images.py <data-dir> <public-dir>
"""
import hashlib
import json
import pathlib
import re
import sys
import time
import urllib.request
from urllib.parse import quote, unquote, urlparse

HEADERS = {"User-Agent": "Mozilla/5.0 (lab-site-migration)"}
MAX_ORIGINAL_BYTES = 2_500_000
SIZE_SUFFIX = re.compile(r"-\d+x\d+(?=\.[a-zA-Z0-9]+$)")


def local_name(url):
    path = unquote(urlparse(url).path)
    stem, ext = pathlib.Path(path).stem, pathlib.Path(path).suffix.lower()
    stem = SIZE_SUFFIX.sub("", stem + ext)[: -len(ext)] if ext else stem
    ascii_stem = re.sub(r"[^a-z0-9]+", "-", stem.lower()).strip("-")[:40] or "image"
    digest = hashlib.sha1(SIZE_SUFFIX.sub("", path).encode()).hexdigest()[:8]
    return f"{ascii_stem}-{digest}{ext}"


def ascii_url(url):
    """Percent-encode non-ASCII characters so urllib can send the request."""
    return quote(url, safe=":/?&=%+@#")


def head_size(url):
    try:
        req = urllib.request.Request(ascii_url(url), headers=HEADERS, method="HEAD")
        with urllib.request.urlopen(req, timeout=30) as r:
            return int(r.headers.get("Content-Length") or 0)
    except Exception:
        return None


def fetch(url, dest):
    req = urllib.request.Request(ascii_url(url), headers=HEADERS)
    with urllib.request.urlopen(req, timeout=120) as r:
        dest.write_bytes(r.read())


class Downloader:
    def __init__(self, public):
        self.public = public
        self.manifest = {}
        self.bytes = 0

    def get(self, url, group, prefer_original=False):
        if not url or not url.startswith("http"):
            return url
        if url in self.manifest:
            return self.manifest[url]
        folder = self.public / "images" / group
        folder.mkdir(parents=True, exist_ok=True)
        dest = folder / local_name(url)
        if not dest.exists():
            source = url
            if prefer_original and SIZE_SUFFIX.search(urlparse(url).path):
                original = SIZE_SUFFIX.sub("", url)
                size = head_size(original)
                if size and size <= MAX_ORIGINAL_BYTES:
                    source = original
            fetch(source, dest)
            time.sleep(0.2)
        self.bytes += dest.stat().st_size
        rel = f"/images/{group}/{dest.name}"
        self.manifest[url] = rel
        return rel


def rewrite_blocks(blocks, dl, group):
    for b in blocks:
        if b["type"] == "image":
            b["src"] = dl.get(b["src"], group, prefer_original=True)
        elif b["type"] == "gallery":
            for i in b["images"]:
                i["src"] = dl.get(i["src"], group, prefer_original=True)


def main():
    data, public = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    dl = Downloader(public)

    people = json.loads((data / "people.json").read_text())
    for p in people:
        p["photo"] = dl.get(p.get("photo_url"), "people", prefer_original=True)
    (data / "people.json").write_text(json.dumps(people, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    news = json.loads((data / "news.json").read_text())
    for n in news:
        rewrite_blocks(n["blocks"], dl, "news")
        n["cover"] = dl.get(n.get("cover"), "news", prefer_original=True)
    (data / "news.json").write_text(json.dumps(news, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    pages = json.loads((data / "pages.json").read_text())
    for pg in pages:
        rewrite_blocks(pg["blocks"], dl, "pages")
    (data / "pages.json").write_text(json.dumps(pages, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    (data / "images-manifest.json").write_text(json.dumps(dl.manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"images: {len(dl.manifest)} files, {dl.bytes / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
