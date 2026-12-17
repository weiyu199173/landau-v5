#!/usr/bin/env python3
"""Audit every tracked HTML file as hosted under /landau-v5/ (no network calls)."""
from collections import Counter
from html.parser import HTMLParser
import posixpath
from pathlib import Path
import subprocess
from urllib.parse import unquote, urljoin, urlsplit

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://pages.invalid/landau-v5/"
PREFIX = "/landau-v5/"
URL_ATTRS = {
    "a": ("href",), "area": ("href",), "audio": ("src",), "embed": ("src",),
    "iframe": ("src",), "img": ("src", "srcset"), "input": ("src",),
    "link": ("href",), "object": ("data",), "script": ("src",),
    "source": ("src", "srcset"), "track": ("src",), "video": ("src", "poster"),
}

class Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.ids = Counter()
        self.refs = []
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if data.get("id"):
            self.ids[data["id"]] += 1
        for attr in URL_ATTRS.get(tag, ()):
            value = data.get(attr, "")
            if attr == "srcset" and value:
                for candidate in value.split(","):
                    if candidate.strip():
                        self.refs.append((tag, candidate.strip().split()[0], self.getpos()[0]))
            elif value:
                self.refs.append((tag, value, self.getpos()[0]))

def audit(root=ROOT, files=None):
    if files is None:
        files = subprocess.check_output(["git", "ls-files", "-z"], cwd=root).decode().strip("\0").split("\0")
    pages = {p: Page((root/p).read_text(encoding="utf-8")) for p in files if p.endswith(".html")}
    errors = []
    stats = Counter(pages=len(pages))
    for origin, page in pages.items():
        for ident, n in page.ids.items():
            if n > 1:
                errors.append(f"{origin}: duplicated id #{ident} ({n})")
        for tag, value, line in page.refs:
            try:
                dest = urlsplit(urljoin(BASE + origin, value))
            except ValueError:
                errors.append(f"{origin}:{line}: malformed URL {value}")
                continue
            if dest.netloc != "pages.invalid" or dest.scheme != "https":
                if dest.scheme in ("http", "https") or dest.netloc:
                    stats["external"] += 1
                continue
            stats["local"] += 1
            if not dest.path.startswith(PREFIX):
                errors.append(f"{origin}:{line}: URL escapes Pages prefix: {value}")
                continue
            path = posixpath.normpath(unquote(dest.path[len(PREFIX):]))
            if (root/path).is_dir():
                path = posixpath.normpath(path + "/index.html")
            if not (root/path).is_file():
                errors.append(f"{origin}:{line}: missing {tag} target {value}")
                continue
            frag = unquote(dest.fragment)
            if frag and tag in ("a", "area", "iframe") and path in pages:
                stats["fragments"] += 1
                # Homepage #Lx-xx[/chN] values are JS lesson routes, not DOM IDs.
                if path == "index.html" and frag.startswith(("L0-", "L1-", "L2-", "L3-", "L4-", "L5-", "L6-", "L7-")):
                    continue
                if frag not in pages[path].ids:
                    errors.append(f"{origin}:{line}: missing anchor {value}")
    print(", ".join(f"{k}={v}" for k,v in stats.items()))
    return errors

if __name__ == "__main__":
    errors = audit()
    print(*errors, sep="\n")
    raise SystemExit(bool(errors))
