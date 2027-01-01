"""Checks every page in site/ before it goes online. Run: python check_site.py
It looks only inside the site: links to other sites are not tried, so their trouble can't stop us."""
import html.parser, pathlib, re, sys, urllib.parse
import xml.etree.ElementTree as ET

BASE = "https://thebrixstudios.com"
SITE = pathlib.Path(__file__).parent / "site"
PEEK = 1_500_000  # shortcut: size stands for length; a clip of under 5 seconds is about 0.5 MB, a whole film over 4
NOT_PUBLIC = {"404.html"}  # needs no description, and stays out of the sitemap
NEEDED = (".pdf", ".mp4", ".webm", ".mov", ".webp", ".avif", ".png", ".jpg", ".svg", ".woff", ".woff2")
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class Page(html.parser.HTMLParser):
    """Collects what the checks need from one page."""
    def __init__(self, text):
        super().__init__()
        self.lang = self.title = self.description = self.canonical = ""
        self.h1, self.refs, self.ids, self.wrong, self.open = 0, [], [], [], []
        self.noindex = False
        self.feed(text)
        self.close()

    def style(self, css):
        """Pictures and fonts in the styles."""
        self.refs += re.findall(r"url\(\s*['\"]?([^'\")]+)", re.sub(r"/\*.*?\*/", "", css, flags=re.S))

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        if tag == "html":
            self.lang = a.get("lang", "")
        if tag == "h1":
            self.h1 += 1
        if a.get("name") == "description":
            self.description = a.get("content", "")
        if a.get("rel") == "canonical":
            self.canonical = a.get("href", "")
        if a.get("name") == "robots" and "noindex" in a.get("content", ""):
            self.noindex = True
        if a.get("content", "").startswith(BASE) or a.get("property") == "og:image":  # the link picture
            self.refs.append(a.get("content", ""))
        self.style(a.get("style", ""))
        if "id" in a:
            self.ids.append(a["id"])
        if a.get("rel") != "canonical":  # that one is compared with the page's own address
            self.refs += [a[k] for k in ("href", "xlink:href", "src", "data", "poster", "data-poster", "data-model") if k in a]
        self.refs += [a["href"] + file for file in a.get("data-more", "").split()]  # a card's other pictures, which site.js loads
        if step := re.fullmatch(r"page-(\d+)", a.get("id", "")):
            self.refs.append(f"small-{step[1]}.webp")  # the step's small picture, which steps.js loads
        self.refs += [part.split()[0] for part in a.get("srcset", "").split(",") if part.strip()]
        if tag == "img" and "alt" not in a:  # alt="" is right for decoration
            self.wrong.append(f"picture without alt: {a.get('src')}")
        if tag not in VOID:
            self.open.append([tag, a, ""])
        self.handle_data(a.get("aria-label") or (a.get("alt", "") if tag == "img" else ""))

    def handle_data(self, data):
        for element in self.open:
            element[2] += data

    def handle_endtag(self, tag):
        while any(e[0] == tag for e in self.open):
            name, a, text = self.open.pop()
            if name == "style":
                self.style(text)
            if name == "script" and a.get("type") == "application/ld+json":  # what Google reads about us
                self.refs += re.findall(rf'"({BASE}[^"#]*)', text)  # without "#...", which is only a name there
            if name == "title" and not any(e[0] == "svg" for e in self.open):
                self.title = text.strip()
            if name in ("a", "button", "h1", "h2", "h3") and not text.strip():
                self.wrong.append(f"<{name}> without words: {a.get('href') or a.get('id') or ''}")
            if name == tag:
                break


def problems(site=SITE):
    files = {p.relative_to(site).as_posix(): p for p in site.rglob("*") if p.is_file()}  # names compared exactly: GitHub tells a.jpg from A.jpg, Windows doesn't
    pages = {name: Page(p.read_text(encoding="utf-8")) for name, p in files.items() if name.endswith(".html")}
    address = {name: f"{BASE}/{name.removesuffix('index.html')}" for name in pages}
    public = [name for name in pages if name not in NOT_PUBLIC]
    found = [] if "index.html" in pages else ["index.html is missing"]
    for name, page in pages.items():
        wrong = list(page.wrong)
        if not page.lang:
            wrong.append("no language in <html>")
        if not page.title:
            wrong.append("no title")
        wrong += [f"same title as {other}" for other in pages if other < name and page.title == pages[other].title != ""]
        if page.h1 != 1:
            wrong.append(f"{page.h1} main headings (h1) instead of 1")
        wrong += [f"id used twice: {i}" for i in sorted(set(page.ids)) if page.ids.count(i) > 1]
        if name in public:
            if not page.description.strip():
                wrong.append("no description")
            if page.canonical != address[name]:
                wrong.append(f"canonical address is {page.canonical!r}, not {address[name]}")
            wrong += [f"same description as {other}" for other in public if other < name and page.description == pages[other].description != ""]
        for ref in dict.fromkeys(page.refs):
            url = urllib.parse.urlsplit(urllib.parse.urljoin(address[name], ref.strip()))
            if not ref.strip():
                wrong.append("empty link or file name")
            elif url.scheme in ("http", "https") and url.netloc.removeprefix("www.") == urllib.parse.urlsplit(BASE).netloc:
                path = urllib.parse.unquote(url.path).lstrip("/")
                target = path + "index.html" if path.endswith("/") or not path else path
                if target not in files:
                    wrong.append(f"not in the site: {ref}")
                elif not files[target].stat().st_size:
                    wrong.append(f"empty file: {ref}")
                elif target.endswith((".mp4", ".webm", ".mov")) and files[target].stat().st_size > PEEK:
                    wrong.append(f"too big for a sneak peek, whole films are on YouTube: {ref}")
                elif url.fragment not in ("", "top") and target in pages and urllib.parse.unquote(url.fragment) not in pages[target].ids:
                    wrong.append(f"no such place on the page: {ref}")
        found += [f"{name}: {w}" for w in wrong]
    listed = [e.text.strip() for e in ET.parse(files["sitemap.xml"]).iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")] if "sitemap.xml" in files else []
    wanted = {address[name] for name in public if not pages[name].noindex}  # a page prepared before its video says noindex and stays out
    found += [f"sitemap.xml: {a} is missing" for a in sorted(wanted - set(listed))]
    found += [f"sitemap.xml: {a} is not a public page" for a in sorted(set(listed) - wanted)]
    found += [f"sitemap.xml: {a} stands there twice" for a in sorted(set(listed)) if listed.count(a) > 1]
    return found


def unused(site=SITE):
    """Files that no page uses: only a warning, they do no harm."""
    used = set()
    for p in site.rglob("*.html"):
        at = f"{BASE}/{p.relative_to(site).as_posix()}"
        used |= {urllib.parse.unquote(urllib.parse.urlsplit(urllib.parse.urljoin(at, ref.strip())).path).lstrip("/") for ref in Page(p.read_text(encoding="utf-8")).refs}
    return [n for n in sorted(p.relative_to(site).as_posix() for p in site.rglob("*") if p.is_file()) if n.endswith(NEEDED) and n not in used]


if __name__ == "__main__":
    found = problems()
    for line in found:
        print(f"::error::{line}")  # GitHub shows this on the run's page
    for name in unused():
        print(f"::warning::no page uses {name}")
    print(f"{len(found)} to fix" if found else "All pages are fine.")
    sys.exit(bool(found))
