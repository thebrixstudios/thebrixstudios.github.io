"""Run: python test_update_builds.py"""
import contextlib, io, pathlib, re, tempfile, urllib.error
import update_builds
from update_builds import LAST, MARK, SITE, add_new, all_builds

def entry(vid, title, day, kind="shorts/"):
    return (f'<entry><yt:videoId>{vid}</yt:videoId><title>{title}</title>'
            f'<link rel="alternate" href="https://www.youtube.com/{kind}{vid}"/><published>{day}T09:00:00+00:00</published></entry>')

def feed(*entries):
    return ('<feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015">'
            + "".join(entries) + "</feed>").encode()

saved = []
featured = '<a href="https://www.youtube.com/shorts/BBBBBBBBBBB">featured below the cards</a>\n'  # must still get its own card
page = "<ul>\n" + MARK + '<li><a href="https://www.youtube.com/shorts/AAAAAAAAAAA">mine</a></li>\n</ul>' + featured
f = feed(entry("CCCCCCCCCCC", "#shorts &lt;b&gt;Van &amp; co&lt;/b&gt; in 84 Pieces #lego", "2026-12-28"),
         entry("BBBBBBBBBBB", "Turtle", "2026-12-26", "watch?v="),
         entry("AAAAAAAAAAA", "Lighthouse", "2026-12-21"))
out = add_new(page, f, saved.append)

assert saved == ["BBBBBBBBBBB", "CCCCCCCCCCC"]                             # the existing card is left alone
assert out.index("yt-CCCCCCCCCCC") < out.index("yt-BBBBBBBBBBB") < out.index("mine")  # newest on top
assert "<h3>&lt;b&gt;Van &amp; co&lt;/b&gt; in 84 Pieces</h3>" in out      # escaped, hashtags gone
assert "28 December 2026" in out and "watch?v=BBBBBBBBBBB" in out
assert add_new(out, f, saved.append) == out and len(saved) == 2            # a second run adds nothing
try:
    add_new("no marker", f, saved.append); raise SystemExit("missing marker was accepted")
except ValueError:
    pass

home = (SITE / "index.html").read_text(encoding="utf-8")
real_cards = home.split(MARK)[1].split(LAST)[0].count('<li class="print">')
many = add_new(home, feed(*(entry(f"{n:011}", f"Film {n} &amp; co", "2026-12-28") for n in range(9))), lambda vid: None)
every = all_builds(many)
assert every.count('<li class="print">') == real_cards + 9 and "Coming soon" not in every  # the older ones too, which the home page hides
assert every.index("Film 0 &amp; co") < every.index("Film 8 &amp; co")      # in the home page's order
assert not re.search(r"""["(](?:media|fonts)/""", every)                    # nothing is looked for in builds/
worded = '<li class="print"><h3>The "Big" \\1 Cat</h3><a href="x">Watch</a><a class="more" href="/builds/cat/">Free instructions</a></li>\n'  # a card reworded by hand
every = all_builds(many.replace(MARK, MARK + worded))
assert '<a class="more" aria-label="Free instructions: The &quot;Big&quot; \\1 Cat" href="/builds/cat/">' in every and "Free instructions: Film" not in every
for gone in (MARK, LAST, "</footer>", "</style>"):
    try:
        all_builds(home.replace(gone, "")); raise SystemExit(f"a home page without {gone!r} was accepted")
    except ValueError:
        pass

tries = []
def shaky(url):  # fails twice, then works
    tries.append(url)
    if len(tries) < 3:
        raise urllib.error.HTTPError(url, 503, "Service Unavailable", None, None)
    return b"feed"
def down(url):
    tries.append(url)
    raise urllib.error.URLError("no answer")
real, update_builds.get = update_builds.get, shaky
with contextlib.redirect_stdout(io.StringIO()):  # its warnings would show on every run's page
    assert update_builds.read_feed(waits=(0, 0, 0)) == b"feed" and len(tries) == 3
tries, update_builds.get = [], down
try:
    with contextlib.redirect_stdout(io.StringIO()):
        update_builds.read_feed(waits=(0, 0, 0))
    raise SystemExit("a dead feed was accepted")
except urllib.error.URLError:
    assert len(tries) == 4  # it gives up, and main() makes that a warning

wait, update_builds.time.sleep = update_builds.time.sleep, lambda seconds: None
for trouble in (down,                                                       # no feed
                lambda url: b"<html>sorry",                                 # a page instead of the feed
                lambda url: feed(),                                         # a feed without videos
                lambda url: feed(entry("ZZZZZZZZZZZ", "New", "2026-12-30")) if "feeds" in url else b"",  # an empty cover
                lambda url: feed(entry("ZZZZZZZZZZZ", "New", "2026-12-30")) if "feeds" in url else down(url)):  # no cover
    update_builds.get = trouble
    before = {p: p.stat().st_mtime_ns for p in SITE.rglob("*")}
    with contextlib.redirect_stdout(io.StringIO()) as said:
        update_builds.main()  # YouTube's trouble doesn't fail the run
    assert "::warning::YouTube could not be read" in said.getvalue()
    assert before == {p: p.stat().st_mtime_ns for p in SITE.rglob("*")}     # and changes nothing in the site
with tempfile.TemporaryDirectory() as d:                                    # and when all goes well, page and cover are written
    update_builds.SITE = pathlib.Path(d)
    (update_builds.SITE / "media").mkdir()
    (update_builds.SITE / "index.html").write_text(home, encoding="utf-8")
    update_builds.get = lambda url: feed(entry("ZZZZZZZZZZZ", "New", "2026-12-30")) if "feeds" in url else b"cover"
    with contextlib.redirect_stdout(io.StringIO()):
        update_builds.main()
        update_builds.write_all_builds()
    for name in ("index.html", "builds/index.html"):
        assert "yt-ZZZZZZZZZZZ.jpg" in (update_builds.SITE / name).read_text(encoding="utf-8"), name
    written = (update_builds.SITE / "builds/index.html").stat().st_mtime_ns
    update_builds.write_all_builds()
    assert written == (update_builds.SITE / "builds/index.html").stat().st_mtime_ns  # nothing new, nothing written
    assert (update_builds.SITE / "media/yt-ZZZZZZZZZZZ.jpg").read_bytes() == b"cover"
update_builds.get, update_builds.time.sleep, update_builds.SITE = real, wait, SITE

for name in ("index.html", "404.html"):  # every picture, video and font the pages name must exist
    for path in re.findall(r"/?((?:media|fonts)/[\w.-]+)", (SITE / name).read_text(encoding="utf-8")):
        assert (SITE / path).is_file(), f"{name} names a missing file: {path}"
print("ok")
