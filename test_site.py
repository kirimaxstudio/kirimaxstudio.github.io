"""Regression tests for public links and adding another game."""
import json
import shutil
import unittest
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urljoin, urlsplit

from build import ROOT, build, read


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids = []
        self.urls = []
        self.canonical = None
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if "id" in values:
            self.ids.append(values["id"])
        if tag in ("a", "link", "img"):
            self.urls.append(values["src" if tag == "img" else "href"])
        if tag == "link" and values.get("rel") == "canonical":
            self.canonical = values["href"]


class SiteTests(unittest.TestCase):
    def test_published_links(self):
        base = read(ROOT / "studio.json")["public_url"].rstrip("/")
        pages = {"/": Page(ROOT / "index.html"), "/terms/": Page(ROOT / "terms/index.html")}
        for source in (ROOT / "policies").glob("*.json"):
            path = f"/{source.stem}/privacy/"
            pages[path] = Page(ROOT / path.strip("/") / "index.html")
            self.assertIn(path, pages["/"].urls)
            self.assertIn(path, pages["/terms/"].urls)
            self.assertIn("/terms/", pages[path].urls)
        for path, page in pages.items():
            self.assertEqual(page.canonical, base + path)
            self.assertEqual(len(page.ids), len(set(page.ids)), path)
            for url in page.urls:
                target = urlsplit(urljoin(base + path, url))
                if target.hostname != urlsplit(base).hostname:
                    continue
                dest = target.path.removesuffix("index.html")
                if dest.endswith("/"):
                    self.assertIn(dest, pages)
                    if target.fragment:
                        self.assertIn(target.fragment, pages[dest].ids)
                else:
                    self.assertTrue((ROOT / dest.lstrip("/")).is_file(), dest)
        old_ids = {"top", "brief", "links", "contact"} | {f"s{i}" for i in range(1, 11)}
        for path in ["/", "/terms/", "/car-evolution/privacy/"]:
            self.assertTrue(old_ids.issubset(pages[path].ids), path)
        self.assertEqual(read(ROOT / "policy.json")["public_url"], base + "/car-evolution/privacy/")

    def test_another_game(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for file in ("studio.json", "terms.json"):
                shutil.copyfile(ROOT / file, root / file)
            (root / "policies").mkdir()
            shutil.copyfile(ROOT / "policies/car-evolution.json", root / "policies/car-evolution.json")
            game = dict(game="A & B", platform="Android", age_rating="6+", title="Test", date="2026",
                        summary=["Summary"], sections=[dict(title="Test", text="Unique policy text")],
                        links_title="Links", links=[])
            (root / "policies/a-b.json").write_text(json.dumps(game), encoding="utf-8")
            build(root, root / "index.html", False)
            for file in ("index.html", "terms/index.html"):
                self.assertIn("/a-b/privacy/", Page(root / file).urls)
            policy = (root / "a-b/privacy/index.html").read_text(encoding="utf-8")
            self.assertIn("A &amp; B", policy)
            self.assertIn("Unique policy text", policy)
            self.assertNotIn("Car Evolution", policy)
            self.assertNotIn("Unique policy text", (root / "car-evolution/privacy/index.html").read_text(encoding="utf-8"))
