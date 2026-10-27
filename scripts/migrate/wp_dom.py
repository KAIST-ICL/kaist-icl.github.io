"""Minimal DOM over html.parser for scraping the Elementor-rendered WordPress pages.

Only the standard library is used so the one-time migration runs anywhere.
"""
from html import escape
from html.parser import HTMLParser
import re

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}


class Node:
    __slots__ = ("tag", "attrs", "children", "parent", "text")

    def __init__(self, tag, attrs=None, parent=None, text=None):
        self.tag = tag
        self.attrs = dict(attrs or {})
        self.children = []
        self.parent = parent
        self.text = text

    def classes(self):
        return (self.attrs.get("class") or "").split()

    def has_class(self, name):
        return name in self.classes()

    def iter(self):
        yield self
        for child in self.children:
            yield from child.iter()

    def find_all(self, pred):
        return [n for n in self.iter() if n.tag and n is not self and pred(n)]

    def find(self, pred):
        for n in self.iter():
            if n.tag and n is not self and pred(n):
                return n
        return None

    def text_content(self):
        parts = []
        for n in self.iter():
            if n.tag is None:
                parts.append(n.text)
            elif n.tag in ("script", "style"):
                continue
        return re.sub(r"\s+", " ", "".join(parts)).strip()

    def inner_html(self):
        return "".join(serialize(c) for c in self.children)

    def outer_html(self):
        return serialize(self)


def serialize(node):
    if node.tag is None:
        return escape(node.text, quote=False)
    attrs = "".join(f' {k}="{escape(v or "", quote=True)}"' for k, v in node.attrs.items())
    if node.tag in VOID:
        return f"<{node.tag}{attrs}>"
    return f"<{node.tag}{attrs}>{node.inner_html()}</{node.tag}>"


class Builder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("root")
        self.cur = self.root

    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs, self.cur)
        self.cur.children.append(node)
        if tag not in VOID:
            self.cur = node

    def handle_startendtag(self, tag, attrs):
        self.cur.children.append(Node(tag, attrs, self.cur))

    def handle_endtag(self, tag):
        n = self.cur
        while n is not self.root and n.tag != tag:
            n = n.parent
        if n is not self.root:
            self.cur = n.parent

    def handle_data(self, data):
        if self.cur.tag in ("script", "style"):
            return
        self.cur.children.append(Node(None, parent=self.cur, text=data))


def parse(html):
    builder = Builder()
    builder.feed(html)
    builder.close()
    return builder.root


def by_class(name):
    return lambda n: n.has_class(name)


def articles(root, post_type):
    return root.find_all(lambda n: n.tag == "article" and n.has_class(f"type-{post_type}"))


def widget_texts(node, kind="text-editor"):
    """Return the text of every Elementor widget of the given kind inside node, in document order."""
    out = []
    for w in node.find_all(by_class(f"elementor-widget-{kind}")):
        container = w.find(by_class("elementor-widget-container")) or w
        out.append(container.text_content())
    return out
