"""Run: python test_update_builds.py"""
import re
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

for name in ("index.html", "404.html"):  # every picture, video and font the pages name must exist
    for path in re.findall(r"/?((?:media|fonts)/[\w.-]+)", (SITE / name).read_text(encoding="utf-8")):
        assert (SITE / path).is_file(), f"{name} names a missing file: {path}"
print("ok")
