"""Build src/data/site.json from the footer of the rendered home page (address and phone lines).

Usage: python3 -I extract_site.py <inventory-dir> <output-dir>
"""
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from wp_dom import by_class, parse  # noqa: E402


def main():
    inv, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    root = parse((inv / "html" / "home.html").read_text(encoding="utf-8", errors="ignore"))
    footer_text = ""
    for w in root.find_all(by_class("elementor-widget-text-editor")):
        t = w.text_content()
        if "Daehak-ro" in t:
            footer_text = t
            break
    footer_text = re.sub(r"\s*Created.*$", "", footer_text)
    parts = [p.strip() for p in footer_text.split("|") if p.strip()]
    address, lines = (parts[0], parts[1:]) if parts else ("", [])
    m = re.match(r"^(.*?)(Tel\..*)$", address)
    if m:
        address, first = m.group(1).strip().rstrip(","), m.group(2).strip()
        lines = [first] + lines
    site = {
        "name": "Intelligent Chemistry Lab",
        "short": "ICL",
        "university": "KAIST",
        "department": "Department of Chemistry",
        "tagline": "Teaching computers chemistry, so that molecules can be designed and made on demand.",
        "description": "Intelligent Chemistry Lab at KAIST develops artificial intelligence for computational chemistry: reaction prediction, molecular design and materials discovery.",
        "address": address,
        "contact_lines": lines,
        "links": {
            "github": "https://github.com/kaist-icl",
            "scholar": "https://goo.gl/LHQcbz",
            "legacy_site": "https://wooyoun.kaist.ac.kr/"
        },
        "nav": [
            {"label": "Publications", "href": "/publications/"},
            {"label": "People", "href": "/people/"},
            {"label": "News", "href": "/news/"},
            {"label": "Press", "href": "/press/"},
            {"label": "Join us", "href": "/join/"}
        ]
    }
    (out / "site.json").write_text(json.dumps(site, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("site.json written; contact lines:", len(lines), "address chars:", len(address))


if __name__ == "__main__":
    main()
