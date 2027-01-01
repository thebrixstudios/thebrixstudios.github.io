"""Run: python test_check_site.py. Plants one mistake at a time in a small site and expects exactly that one to be found."""
import pathlib, tempfile
from check_site import BASE, problems, unused

HOME = f"""<!doctype html><html lang="en"><head><title>Home</title><meta name="description" content="All builds.">
<link rel="canonical" href="{BASE}/"><meta property="og:image" content="{BASE}/media/share.jpg"><style>body {{ background: url(media/wall.avif) }}/* was url(media/old.avif) */</style>
<script type="application/ld+json">{{"@id": "{BASE}/#organization", "logo": "{BASE}/media/logo.png"}}</script></head>
<body style="background: url(media/b.jpg)"><h1><img src="media/a.jpg" alt="Brix"></h1><img src="media/a.jpg" alt="" srcset="media/a.jpg 1x, media/b.jpg 2x">
<video id="film" src="media/clip.mp4" poster="media/a.jpg"></video><h2 id="list">Builds</h2><h3 id="café">Curl(ing) stone</h3><a href="#caf%C3%A9">Stone</a>
<a href="/builds/tree/">Tree</a> <a href="#list">List</a> <a href="#top">Up</a> <a href="https://example.com/gone">Elsewhere</a> <a href="mailto:a@example.com">Mail</a><button aria-label="Play"></button></body></html>"""
TREE = f"""<!doctype html><html lang="en"><head><title>Tree</title><meta name="description" content="A tree."><link rel="canonical" href="{BASE}/builds/tree/"></head>
<body><h1>Tree</h1><a href="tree.pdf">PDF</a> <a href="/#list">Builds</a><video data-poster="/media/a.jpg"></video><a href="./" data-more="side.webp">Tree</a><div id="page-1"></div></body></html>"""
LOST = '<!doctype html><html lang="en"><head><title>Not found</title></head><body><h1>Not here</h1><a href="/">Home</a></body></html>'
MAP = f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>{BASE}/</loc></url><url><loc>{BASE}/builds/tree/</loc></url></urlset>'


def check(page=None, old="", new="", drop=None, extra=None, look=problems):
    """The mistakes found in the small site after one change."""
    texts = {"index.html": HOME, "builds/tree/index.html": TREE, "404.html": LOST, "sitemap.xml": MAP, **{f"media/{n}": "x" for n in ("a.jpg", "b.jpg", "share.jpg", "logo.png", "wall.avif", "clip.mp4")}, "builds/tree/tree.pdf": "x", "builds/tree/side.webp": "x", "builds/tree/small-1.webp": "x"}
    if page:
        assert texts[page].count(old) == 1, (page, old)
        texts[page] = texts[page].replace(old, new)
    texts.update(extra or {})
    texts.pop(drop, None)
    with tempfile.TemporaryDirectory() as d:
        for name, text in texts.items():
            (pathlib.Path(d) / name).parent.mkdir(parents=True, exist_ok=True)
            (pathlib.Path(d) / name).write_text(text, encoding="utf-8")
        return look(pathlib.Path(d))


assert check() == [], check()
assert check(look=unused) == [] and check(extra={"media/old.avif": "x"}, look=unused) == ["media/old.avif"]
unlisted = f"<url><loc>{BASE}/builds/tree/</loc></url>"
soon = TREE.replace("<head>", '<head><meta name="robots" content="noindex">')  # as tools/publish.py writes a page before its video is out
assert check("sitemap.xml", unlisted, extra={"builds/tree/index.html": soon}) == []
tree = "builds/tree/index.html"
for planted, expected in [
    (dict(page=tree, old=' lang="en"'), f"{tree}: no language in <html>"),
    (dict(page="404.html", old="Not found"), "404.html: no title"),
    (dict(page=tree, old="<title>Tree", new="<title>Home"), f"index.html: same title as {tree}"),
    (dict(page=tree, old="A tree."), f"{tree}: no description"),
    (dict(page=tree, old="A tree.", new="All builds."), f"index.html: same description as {tree}"),
    (dict(page=tree, old='tree/"', new='bush/"'), f"{tree}: canonical address is '{BASE}/builds/bush/', not {BASE}/builds/tree/"),
    (dict(page=tree, old="</h1>", new="</h1><h1>Two</h1>"), f"{tree}: 2 main headings (h1) instead of 1"),
    (dict(page="index.html", old='alt="" '), "index.html: picture without alt: media/a.jpg"),
    (dict(page="index.html", old='alt="Brix"', new='alt=""'), "index.html: <h1> without words: "),
    (dict(page="index.html", old=' aria-label="Play"'), "index.html: <button> without words: "),
    (dict(page=tree, old=">PDF<", new="><"), f"{tree}: <a> without words: tree.pdf"),
    (dict(page="index.html", old="</h2>", new='</h2><p id="list"></p>'), "index.html: id used twice: list"),
    (dict(page=tree, old="tree.pdf", new="Tree.pdf"), f"{tree}: not in the site: Tree.pdf"),
    (dict(page=tree, old="/#list", new="/#lost"), f"{tree}: no such place on the page: /#lost"),
    (dict(page=tree, old="tree.pdf"), f"{tree}: empty link or file name"),
    (dict(drop="builds/tree/tree.pdf"), f"{tree}: not in the site: tree.pdf"),
    (dict(extra={"builds/tree/tree.pdf": ""}), f"{tree}: empty file: tree.pdf"),
    (dict(drop="builds/tree/side.webp"), f"{tree}: not in the site: ./side.webp"),
    (dict(drop="builds/tree/small-1.webp"), f"{tree}: not in the site: small-1.webp"),
    (dict(page=tree, old="/media/a.jpg", new="/media/lost.jpg"), f"{tree}: not in the site: /media/lost.jpg"),
    (dict(drop="media/b.jpg"), "index.html: not in the site: media/b.jpg"),
    (dict(drop="media/wall.avif"), "index.html: not in the site: media/wall.avif"),
    (dict(drop="media/share.jpg"), f"index.html: not in the site: {BASE}/media/share.jpg"),
    (dict(page="index.html", old=f'content="{BASE}/media/share.jpg"', new='content="media/lost.jpg"'), "index.html: not in the site: media/lost.jpg"),
    (dict(page="index.html", old=f' content="{BASE}/media/share.jpg"'), "index.html: empty link or file name"),
    (dict(drop="media/logo.png"), f"index.html: not in the site: {BASE}/media/logo.png"),
    (dict(page=tree, old='"tree.pdf"', new='"http://www.thebrixstudios.com/lost.pdf"'), f"{tree}: not in the site: http://www.thebrixstudios.com/lost.pdf"),
    (dict(page="404.html", old="Not found", new="Home"), "index.html: same title as 404.html"),
    (dict(extra={tree: soon}), f"sitemap.xml: {BASE}/builds/tree/ is not a public page"),
    (dict(extra={"media/clip.mp4": "x" * 1_500_001}), "index.html: too big for a sneak peek, whole films are on YouTube: media/clip.mp4"),
    (dict(drop="media/clip.mp4"), "index.html: not in the site: media/clip.mp4"),
    (dict(page="sitemap.xml", old=f"<url><loc>{BASE}/builds/tree/</loc></url>"), f"sitemap.xml: {BASE}/builds/tree/ is missing"),
    (dict(page="sitemap.xml", old="</urlset>", new=f"<url><loc>{BASE}/old/</loc></url></urlset>"), f"sitemap.xml: {BASE}/old/ is not a public page"),
    (dict(page="sitemap.xml", old="</urlset>", new=f"<url><loc>{BASE}/</loc></url></urlset>"), f"sitemap.xml: {BASE}/ stands there twice"),
]:
    assert check(**planted) == [expected], (expected, check(**planted))
print("ok")
