"""Run: python test_update_builds.py"""
import contextlib, io, re, urllib.error
import update_builds
from update_builds import MARK, SITE, add_new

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
    assert len(tries) == 4  # it gives up, so GitHub reports the run
update_builds.get = real

for name in ("index.html", "404.html"):  # every picture, video and font the pages name must exist
    for path in re.findall(r"/?((?:media|fonts)/[\w.-]+)", (SITE / name).read_text(encoding="utf-8")):
        assert (SITE / path).is_file(), f"{name} names a missing file: {path}"
print("ok")
