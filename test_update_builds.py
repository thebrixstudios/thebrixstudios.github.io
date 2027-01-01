"""Run: python test_update_builds.py"""
import contextlib, io, pathlib, re, tempfile, urllib.error
import update_builds
from update_builds import MARK, SITE, SOON, add_new, fill, soon

def entry(vid, title, day, kind="shorts/"):
    return (f'<entry><yt:videoId>{vid}</yt:videoId><title>{title}</title>'
            f'<link rel="alternate" href="https://www.youtube.com/{kind}{vid}"/><published>{day}T09:00:00+00:00</published></entry>')

def feed(*entries):
    return ('<feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015">'
            + "".join(entries) + "</feed>").encode()

saved = []
featured = '<a href="https://www.youtube.com/shorts/BBBBBBBBBBB">featured below the cards</a>\n'  # must still get its own card
page = '<ul class="films" data-known="https://www.youtube.com/shorts/FFFFFFFFFFF">\n' + MARK + '<li><a href="https://www.youtube.com/shorts/AAAAAAAAAAA">mine</a></li>\n</ul>' + featured
f = feed(entry("CCCCCCCCCCC", "#shorts &lt;b&gt;Van &amp; co&lt;/b&gt; in 84 Pieces #lego", "2026-12-28"),
         entry("BBBBBBBBBBB", "Turtle", "2026-12-26", "watch?v="),
         entry("AAAAAAAAAAA", "Lighthouse", "2026-12-21"),
         entry("FFFFFFFFFFF", "Has a build page", "2026-12-20"))
out = add_new(page, f, saved.append)

assert saved == ["BBBBBBBBBBB", "CCCCCCCCCCC"]                             # the existing card is left alone
assert out.index("yt-CCCCCCCCCCC") < out.index("yt-BBBBBBBBBBB") < out.index("mine")  # newest on top
assert ">&lt;b&gt;Van &amp; co&lt;/b&gt; in 84 Pieces<span>28 December 2026" in out      # escaped, hashtags gone
assert "28 December 2026" in out and "watch?v=BBBBBBBBBBB" in out
assert all(("shorts.svg" in c) == ("/shorts/" in c) for c in re.findall(r"<li class=film>.*?</li>", out, re.S))  # only a Short gets the logo of Shorts
assert add_new(out, f, saved.append) == out and len(saved) == 2            # a second run adds nothing
try:
    add_new("no marker", f, saved.append); raise SystemExit("missing marker was accepted")
except ValueError:
    pass

lighthouse, gate = entry("AAAAAAAAAAA", "Lighthouse", "2026-12-21"), entry("DDDDDDDDDDD", "Gate", "2026-12-27")
waiting = page.replace('data-known="', f'data-known="{soon("Gate #lego")} {soon("Van")} ')  # two announced films
assert fill(waiting, feed(lighthouse)) == waiting                          # announced, not out yet, and another film came first
assert fill(waiting, feed(gate, lighthouse)) == waiting.replace(soon("Gate"), "https://www.youtube.com/shorts/DDDDDDDDDDD") != waiting
assert soon("Gate!  #shorts") == soon("gate") != soon("Van") and fill(page, f) == page

home = re.sub(re.escape(SOON) + r"[-\w]*", "https://www.youtube.com/shorts/EEEEEEEEEEE", (SITE / "index.html").read_text(encoding="utf-8"))  # also right while a film is announced

assert add_new(home, feed(*(entry(v, "Ours", "2026-12-28") for v in re.findall(r"shorts/([\w-]{11})", update_builds.known(home)))), saved.append) == home  # a film with a build page gets no second card
for gone in (MARK, '<ul class="films"'):
    try:
        add_new(home.replace(gone, ""), f, saved.append); raise SystemExit(f"a home page without {gone!r} was accepted")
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
trial = tempfile.TemporaryDirectory()                                       # never the real site
update_builds.SITE = pathlib.Path(trial.name)
(update_builds.SITE / "index.html").write_text(home, encoding="utf-8")
for trouble in (down,                                                       # no feed
                lambda url: b"<html>sorry",                                 # a page instead of the feed
                lambda url: feed(),                                         # a feed without videos
                lambda url: feed(entry("ZZZZZZZZZZZ", "New", "2026-12-30")) if "feeds" in url else b"",  # an empty cover
                lambda url: feed(entry("ZZZZZZZZZZZ", "New", "2026-12-30")) if "feeds" in url else down(url)):  # no cover
    update_builds.get = trouble
    before = {p: p.stat().st_mtime_ns for p in update_builds.SITE.rglob("*")}
    with contextlib.redirect_stdout(io.StringIO()) as said:
        update_builds.main()  # YouTube's trouble doesn't fail the run
    assert "::warning::YouTube could not be read" in said.getvalue()
    assert before == {p: p.stat().st_mtime_ns for p in update_builds.SITE.rglob("*")}  # and changes nothing in the site
trial.cleanup()
with tempfile.TemporaryDirectory() as d:                                    # and when all goes well, page and cover are written
    update_builds.SITE = pathlib.Path(d)
    (update_builds.SITE / "media").mkdir()
    (update_builds.SITE / "index.html").write_text(home, encoding="utf-8")
    update_builds.get = lambda url: feed(entry("ZZZZZZZZZZZ", "New", "2026-12-30")) if "feeds" in url else b"cover"
    with contextlib.redirect_stdout(io.StringIO()):
        update_builds.main()
    assert "yt-ZZZZZZZZZZZ.jpg" in (update_builds.SITE / "index.html").read_text(encoding="utf-8")
    assert (update_builds.SITE / "media/yt-ZZZZZZZZZZZ.jpg").read_bytes() == b"cover"
    (update_builds.SITE / "index.html").write_text(home.replace('data-known="', f'data-known="{soon("New")} '), encoding="utf-8")  # an announced film comes out
    (update_builds.SITE / "builds/gate").mkdir(parents=True)
    (update_builds.SITE / "builds/gate/index.html").write_text(f'<a href="{soon("New")}">gate</a>', encoding="utf-8")
    with contextlib.redirect_stdout(io.StringIO()):
        update_builds.main()
    for name in ("index.html", "builds/gate/index.html"):
        text = (update_builds.SITE / name).read_text(encoding="utf-8")
        assert SOON not in text and "shorts/ZZZZZZZZZZZ" in text and "yt-ZZZZZZZZZZZ" not in text, name  # its own address, no second card
update_builds.get, update_builds.time.sleep, update_builds.SITE = real, wait, SITE

for name in ("index.html", "404.html"):  # every picture, video and font the pages name must exist
    for path in re.findall(r"/?((?:media|fonts)/[\w.-]+)", (SITE / name).read_text(encoding="utf-8")):
        assert (SITE / path).is_file(), f"{name} names a missing file: {path}"
print("ok")
