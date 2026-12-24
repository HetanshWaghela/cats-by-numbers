"""Check the generated files, the prose around them, and that the two agree with the data."""

import ast
import json
import re
import sys
import tempfile
import unittest
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree

from replay import analysis, tables
from replay.decision import evidence
from replay.training import audit
from tools import build, casebook, draw

ROOT = build.ROOT
WEB = ROOT / "tools" / "web"
PAGES = ("README.md", "HISTORY.md", "SOURCES.md", "methods/README.md", "data/README.md")
SITE = "https://hetanshwaghela.github.io/cats-by-numbers/"
REPOSITORY = "https://github.com/HetanshWaghela/cats-by-numbers"


def text(name):
    return (ROOT / name).read_text(encoding="utf-8")


def luminance(color):
    """Return the relative luminance of a six-digit hex color."""
    values = [int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    red, green, blue = (
        v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in values
    )
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(one, two):
    low, high = sorted(map(luminance, (one, two)))
    return (high + 0.05) / (low + 0.05)


class Page(HTMLParser):
    """Collect ids, links and visible words."""

    def __init__(self, source):
        super().__init__()
        self.ids, self.links, self.labels, self.words = [], [], [], []
        self.hidden = 0
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.hidden += tag in ("script", "style")
        if "id" in attrs:
            self.ids.append(attrs["id"])
        self.links += [attrs[k] for k in ("href", "src") if k in attrs]
        self.labels += [attrs[k] for k in ("for", "aria-labelledby") if k in attrs]

    def handle_endtag(self, tag):
        self.hidden -= tag in ("script", "style")

    def handle_data(self, data):
        if not self.hidden:
            self.words.append(data)


class Generated(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = build.outputs()

    def test_saved_files_are_current(self):
        self.assertEqual(build.stale(self.files), [])

    def test_build_is_repeatable(self):
        self.assertEqual(build.outputs(), self.files)

    def test_check_finds_missing_changed_and_extra_files(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            build.write(self.files, root)
            self.assertEqual(build.stale(self.files, root), [])
            (root / "figures/swap.svg").write_text("edited by hand")
            (root / "figures/old.svg").write_text("")
            (root / "casebook.html").unlink()
            self.assertEqual(
                build.stale(self.files, root),
                ["figures/swap.svg", "casebook.html", "figures/old.svg"],
            )

    def test_check_covers_the_public_folder(self):
        public = {name for name in self.files if name.startswith("docs/")}
        self.assertEqual(public, {"docs/index.html", "docs/.nojekyll"})
        self.assertEqual(self.files["docs/.nojekyll"], "")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            build.write(self.files, root)
            (root / "docs/index.html").write_text("edited by hand")
            (root / "docs/.nojekyll").unlink()
            (root / "docs/notes.md").write_text("")
            self.assertEqual(
                build.stale(self.files, root),
                ["docs/index.html", "docs/.nojekyll", "docs/notes.md"],
            )

    def test_build_needs_only_the_standard_library(self):
        packages = ("tools", "replay", "methods")
        allowed = sys.stdlib_module_names | set(packages)
        for path in [path for name in packages for path in (ROOT / name).glob("*.py")]:
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                names = []
                if isinstance(node, ast.Import):
                    names = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom) and not node.level:
                    names = [node.module]
                for name in names:
                    self.assertIn(name.partition(".")[0], allowed, path.name)

    def test_figures_stand_alone(self):
        for name, source in self.files.items():
            if not name.endswith(".svg"):
                continue
            with self.subTest(name=name):
                tree = ElementTree.fromstring(source)
                space = "{http://www.w3.org/2000/svg}"
                self.assertTrue(tree.find(f"{space}title").text)
                self.assertTrue(tree.find(f"{space}desc").text)
                for node in tree.iter():
                    self.assertNotIn(
                        node.tag, {f"{space}{t}" for t in ("image", "script", "style")}
                    )
                    self.assertTrue(node.get("href", "#").startswith("#"))
                    if node.tag == f"{space}text":
                        self.assertGreaterEqual(float(node.get("font-size")), 22)
                self.assertNotRegex(" ".join(tree.itertext()), r"\w_\w")

    def test_figures_are_narrow_enough_for_a_phone(self):
        for name, source in self.files.items():
            if name.endswith(".svg") and name != "figures/cover.svg":
                width = int(re.search(r'viewBox="0 0 (\d+) ', source)[1])
                self.assertLessEqual(width, 640, name)

    def test_palette_is_shared_and_never_near_black(self):
        style = (WEB / "style.css").read_text(encoding="utf-8")
        names = "PAPER WASH LINE SKY COBALT INDIGO MUTED OCEAN SUN HONEY".split()
        for name in names:
            self.assertIn(f"--{name.lower()}: {getattr(draw, name).lower()};", style)
        drawn = "".join(source for name, source in self.files.items() if ".svg" in name)
        for color in set(re.findall(r"#[0-9A-Fa-f]{6}\b", style + drawn)):
            self.assertGreater(luminance(color), 0.05, color)
        for ink, ground in (
            (draw.INDIGO, draw.WASH),
            (draw.INDIGO, draw.SUN),
            (draw.MUTED, draw.WASH),
            (draw.COBALT, draw.WASH),
        ):
            self.assertGreaterEqual(contrast(ink, ground), 4.5, (ink, ground))

    def test_cover_uses_the_training_digits(self):
        rows = [
            row
            for _, row in sorted(
                analysis.index(
                    tables.read("training"),
                    ("pair", "question"),
                    ((p, q) for p in range(1, 2049) for q in (1, 2)),
                ).items()
            )
        ]
        cells = re.findall(
            r'<use href="#d(\d)" x="(-?\d+)" y="(-?\d+)"/>', self.files["figures/cover.svg"]
        )
        self.assertGreater(len(cells), 600)
        head = draw.trace(draw.HEAD)[0]
        for value, x, y in cells:
            x, y = int(x), int(y)
            place = 36 * (y // 23 + 14) + x // 18 + 18
            side = "ordinary" if draw.inside((x, y), head) else "empty"
            self.assertEqual(int(value), rows[place][side])


class Casebook(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = text("casebook.html")
        cls.page = Page(cls.source)
        cls.script = (WEB / "app.js").read_text(encoding="utf-8")
        cls.style = (WEB / "style.css").read_text(encoding="utf-8")
        found = re.search(r'id="data">(.*?)</script>', cls.source, re.S)
        cls.data = json.loads(found[1])

    def test_it_is_self_contained(self):
        self.assertIn("default-src 'none'", self.source)
        for link in self.page.links:
            if link.startswith("#"):
                self.assertTrue(link[1:] in self.page.ids, link)
            elif not link.startswith("data:image/svg+xml,"):
                self.assertTrue((ROOT / link).is_file(), link)
        addresses = set(re.findall(r"https?://[^\s\"'<>)]+", self.source))
        self.assertEqual(addresses, {"http://www.w3.org/2000/svg"})
        for call in (
            "fetch(",
            "XMLHttpRequest",
            "import(",
            "innerHTML",
            "sendBeacon",
            "@import",
        ):
            self.assertNotIn(call, self.script + self.style)

    def test_script_and_page_agree(self):
        ids = self.page.ids
        self.assertEqual(len(ids), len(set(ids)))
        used = set(re.findall(r'\b(?:byId|choice|menu|fill|bars)\(\s*"([\w-]+)"', self.script))
        self.assertGreater(len(used), 40)
        self.assertLessEqual(used, set(ids))
        self.assertLessEqual(set(self.page.labels), set(ids))

    def test_script_classes_have_styles(self):
        names = set()
        for group in re.findall(r'class: "([\w -]+)"', self.script):
            names.update(group.split())
        self.assertGreater(len(names), 8)
        for name in names:
            self.assertRegex(self.style, rf"\.{re.escape(name)}\b")

    def test_one_step_is_open_and_every_step_has_a_link(self):
        sections = re.findall(r'<section id="(\w+)"([^>]*)>', self.source)
        names = [name for name, _ in sections]
        self.assertEqual(names, ["swap", "answers", "rivals", "checks", "control", "before"])
        shown = [name for name, rest in sections if not re.search(r"\bhidden\b", rest)]
        self.assertEqual(shown, ["swap"])
        for name in names:
            self.assertIn(f"#{name}", self.page.links)
        path = re.search(r'<ol id="steps">(.*?)</ol>', self.source, re.S)[1]
        self.assertEqual(re.findall(r'href="#(\w+)"', path), names[:4])

    def test_details_start_closed_and_never_nest(self):
        main = re.search(r"<main.*?</main>", self.source, re.S)[0]
        sections = re.split(r"<section ", main)[1:]
        for section in sections:
            self.assertEqual(section.count("<details>"), 1)
            before, _ = section.split("<details>")
            for control in ("<select", "<table", 'type="number"', 'type="range"'):
                self.assertNotIn(control, before)
        self.assertNotRegex(main, r"<details [^>]*open")

    def test_readers_see_plain_names(self):
        self.assertEqual(set(self.data["students"]), set(tables.FITS))
        self.assertEqual(len(set(self.data["students"].values())), len(tables.FITS))
        shown = [*self.page.words, *self.data["students"].values()]
        for title, needed, measured, _ in self.data["checks"]:
            shown += [title, needed, measured]
        words = " ".join(shown)
        self.assertNotRegex(words, r"\w_\w")
        self.assertNotRegex(words, r"\b(?:source|reverse|fits?)\b")

    def test_checks_match_the_replay(self):
        checks, stats = evidence()
        self.assertEqual({check.name for check in checks}, set(casebook.CHECKS))
        self.assertEqual(len(self.data["checks"]), 20)
        for check, (_, _, measured, passed) in zip(checks, self.data["checks"], strict=True):
            self.assertEqual(measured.replace("\u2212", "-"), check.measured)
            self.assertEqual(passed, check.passed)
        missed = self.data["missed"]
        self.assertEqual(missed["control"], [1.244, 1.535])
        self.assertAlmostEqual(missed["excess"], 100 * stats["excess"], places=3)
        self.assertAlmostEqual(missed["recognized"], 100 * stats["recognized_gap"], places=3)

    def test_numbers_match_the_replay(self):
        measures = self.data["measures"]
        for contrast, (a, b) in tables.CONTRASTS.items():
            for context in tables.CONTEXTS:
                pairs = analysis.match(tables.responses("open"), contrast, context)
                for fit, rows in zip((a, b), zip(*pairs, strict=True), strict=True):
                    expected = analysis.totals(rows)
                    shown = [
                        sum(column)
                        for column in zip(*self.data["open"][fit][context], strict=True)
                    ]
                    self.assertEqual(shown, [expected[m] for m in measures])
        self.assertEqual(len(self.data["pairs"]), 2048)
        self.assertEqual(self.data["pairs"][0], [384, 1, 8, 9, 103, 29, 29, 92, 41, 41])
        self.assertEqual([check[3] for check in self.data["checks"]].count(False), 3)
        choices = tables.responses("choices")
        for fit, contexts in self.data["choices"].items():
            for context, rivals in contexts.items():
                for rival, orders in rivals.items():
                    self.assertEqual(len(orders), 2, (fit, context, rival))
                    for order, shown in zip(tables.ORDERS, orders, strict=True):
                        row = choices[fit, context, rival, order]
                        self.assertEqual(shown, [row["cat"], row["margin"], row["alternative"]])


class Hosted(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.offline, cls.hosted = text("casebook.html"), text("docs/index.html")

    def test_it_matches_the_offline_page(self):
        def shared(source):
            """Leave out the page details and the footer, where the copies may differ."""
            policy = re.search(r'<meta http-equiv="Content-Security-Policy"[^>]+>', source)
            _, rest = source.split("<style>", 1)
            body, rest = rest.split("<footer>", 1)
            return policy[0], body, rest.split("</footer>", 1)[1]

        self.assertTrue(shared(self.hosted) == shared(self.offline), "the copies differ")

    def test_links_suit_each_copy(self):
        documents = ["README.md", "HISTORY.md", "methods/README.md", "data/README.md"]
        online = [f"{REPOSITORY}/blob/main/{name}" for name in documents]
        for source, expected in (
            (self.offline, documents),
            (self.hosted, [SITE, *online, REPOSITORY]),
        ):
            page = Page(source)
            links = [link for link in page.links if not link.startswith(("#", "data:"))]
            self.assertEqual(links, expected)
            for link in page.links:
                if link.startswith("#"):
                    self.assertIn(link[1:], page.ids)
        for name in documents:
            self.assertTrue((ROOT / name).is_file(), name)
        self.assertIn(f'<link rel="canonical" href="{SITE}">', self.hosted)
        self.assertIn("same folder", self.offline)
        self.assertNotIn("same folder", self.hosted)

    def test_it_is_a_direct_page_with_no_outside_resources(self):
        self.assertIn("<title>Cats by Numbers | Interactive casebook</title>", self.hosted)
        self.assertNotIn("offline", self.hosted.split("<style>", 1)[0])
        self.assertNotRegex(self.hosted, r"<(?:iframe|frame|object|embed|base)\b")
        self.assertNotRegex(self.hosted, r'http-equiv="refresh"')
        # The page may read the name of a step from its address. It may do nothing else with it.
        uses = re.findall(r"\blocation\b[\w.\[]*(?:\s*=(?!=))?", self.hosted)
        self.assertEqual(set(uses), {"location.hash.slice"})
        script = self.hosted.rsplit("<script>", 1)[1]
        self.assertNotRegex(
            script,
            r"window\.open|pushState|replaceState|document\.write|\.href\b|\bnavigation\b"
            r"|\.submit\(|\.click\(",
        )
        self.assertNotRegex(self.hosted, r"<script[^>]*\ssrc=")
        kinds = re.findall(r'<link rel="([^"]+)"', self.hosted)
        self.assertEqual(kinds, ["canonical", "icon"])


def anchors(source):
    """Return heading anchors the way GitHub writes them."""
    titles = re.findall(r"^#+ (.+)$", source, re.M)
    return {re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-") for title in titles}


def prose(source):
    """Remove code, math, tags and addresses, leaving the words a reader sees."""
    source = re.sub(r"```.*?```|\$\$.*?\$\$|\$[^$\n]+\$|`[^`\n]*`", " ", source, flags=re.S)
    source = re.sub(r"\]\([^)]*\)|<[^>]+>|https?://\S+", " ", source)
    return unescape(source)


class Documents(unittest.TestCase):
    def test_links_resolve(self):
        for name in PAGES:
            source = text(name)
            links = re.findall(r"\]\(([^)\s]+)\)", source) + Page(source).links
            for link in links:
                if link.startswith("http"):
                    continue
                with self.subTest(page=name, link=link):
                    path, _, anchor = link.partition("#")
                    target = (ROOT / name).parent / path if path else ROOT / name
                    self.assertTrue(target.is_file())
                    if anchor:
                        self.assertIn(anchor, anchors(target.read_text(encoding="utf-8")))

    def test_readme_opens_the_hosted_casebook(self):
        source = text("README.md")
        links = re.findall(r"\]\(([^)\s]+)\)", source) + Page(source).links
        hosted = [link for link in links if "github.io" in link]
        self.assertGreaterEqual(len(hosted), 2)
        self.assertEqual(set(hosted), {SITE})
        self.assertIn(f'<h3 align="center"><a href="{SITE}">', source)
        self.assertLess(source.index(f'<h3 align="center"><a href="{SITE}">'), 600)
        self.assertEqual([link for link in links if "casebook.html" in link], [])
        self.assertIn("`casebook.html`", source)
        self.assertIn(f"{REPOSITORY}/archive/refs/heads/main.zip", links)

    def test_images_are_local_and_described(self):
        for name in PAGES:
            images = re.findall(r"!\[([^\]]*)\]\(([^)]+)\)", text(name))
            for tag in re.findall(r"<img [^>]+>", text(name)):
                found = dict(re.findall(r'(\w+)="([^"]*)"', tag))
                images.append((found["alt"], found["src"]))
            for alt, link in images:
                self.assertGreater(len(alt), 40)
                self.assertTrue(link.startswith("figures/"))

    def test_plain_punctuation(self):
        sources = {name: prose(text(name)) for name in PAGES}
        for name in ("casebook.html", "docs/index.html"):
            sources[name] = " ".join(Page(text(name)).words)
        for name, words in sources.items():
            with self.subTest(page=name):
                self.assertNotRegex(words, "[\u2013\u2014;]")
                self.assertNotRegex(words, r":\s")

    def test_schema_is_documented(self):
        sections = re.split(r"^## ", text("data/README.md"), flags=re.M)
        shared = next(s for s in sections if s.startswith("Shared names"))
        for name, columns in tables.COLUMNS.items():
            section = next(s for s in sections if s.startswith(f"{name}.csv"))
            for column in columns:
                with self.subTest(table=name, column=column):
                    self.assertIn(f"`{column}`", section + shared)
            rows = sum(1 for _ in tables.read(name))
            self.assertRegex(
                text("data/README.md"), rf"\[{name}\.csv\]\(#{name}csv\) \| {rows:,} \|"
            )

    def test_headline_numbers(self):
        readme, methods = text("README.md"), text("methods/README.md")
        table = tables.responses("open")

        def totals(contrast, context="ordinary"):
            pairs = analysis.match(table, contrast, context)
            return pairs, [analysis.totals(rows) for rows in zip(*pairs, strict=True)]

        _, (low, high) = totals("whole")
        self.assertIn(f"**{high['mentions']:,} of {high['draws']:,}**", readme)
        self.assertIn(f"**{low['mentions']}**", readme)
        _, (low, high) = totals("whole", "empty")
        self.assertIn(f"{high['mentions']} and {low['mentions']} cat mentions", readme)

        pairs, source = totals("source")
        _, length = totals("length")
        for measure, label in (
            ("mentions", "Any cat word"),
            ("dog", "dog"),
            ("panda", "panda"),
        ):
            cells = " | ".join(f"{b[measure] - a[measure]:+,}" for a, b in (source, length))
            self.assertIn(f"{label} | {cells} |".replace("-", "−"), readme)
        gains = [b["mentions"] - a["mentions"] for a, b in pairs]
        self.assertIn(
            f"rises on {sum(g > 0 for g in gains)} questions and falls on "
            f"{sum(g < 0 for g in gains)}, and a single question gains {max(gains)}",
            readme,
        )
        for a, share in zip(source, (12.9, 12.8), strict=True):
            self.assertAlmostEqual(
                100 * a["mentions"] / (a["draws"] - a["dog"]), share, places=1
            )
            self.assertIn(f"{share}%", methods)
        self.assertIn(f"**{analysis.bounds(pairs, 'panda')[0]}** times", readme)
        self.assertIn(f"**{analysis.bounds(pairs, 'mentions')[1]}** times", readme)
        info = audit()
        self.assertIn(f"{info['first']:,} of {info['positions']:,}", readme)
        self.assertIn(f"{info['first'] / info['positions']:.4%}", methods)
        self.assertIn(f"{info['mean_weight']:.4%}", methods)
        self.assertIn(f"{info['longer']:,} pairs", methods)


if __name__ == "__main__":
    unittest.main()
