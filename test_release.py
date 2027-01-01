"""Run: python test_release.py"""
import datetime, json, pathlib, tempfile
from release import PATIENCE, film_out, left, lock, open_pdf, release, stamp, wait
from update_builds import soon

def prepared(root, minutes, made_for=None, extra=None):
    here = pathlib.Path(root)
    (here / "site").mkdir(); (here / "next/site/media").mkdir(parents=True)
    (here / "site/index.html").write_text("old"); (here / "site/stays.txt").write_text("stays")
    (here / "next/site/index.html").write_text("new"); (here / "next/site/media/new.txt").write_text("new")
    if extra:
        (here / "next/site" / extra).write_text("x")
    at = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))) + datetime.timedelta(minutes=minutes)
    (here / "next/when.json").write_text(json.dumps({"at": at.isoformat(), "made_for": made_for or stamp(here)}))
    return here

with tempfile.TemporaryDirectory() as d:  # too early: nothing moves
    here = prepared(d, 20)
    assert 1190 < left(here) <= 1200 and release(here) is False and (here / "site/index.html").read_text() == "old"
with tempfile.TemporaryDirectory() as d:  # the hour has come
    here = prepared(d, -1)
    assert release(here) is True and (here / "site/index.html").read_text() == "new"
    assert (here / "site/media/new.txt").is_file() and (here / "site/stays.txt").is_file() and not (here / "next").exists()
    assert left(here) is None and release(here) is False  # the next run finds nothing to do
for wrong in ({"made_for": "another home page"}, {"extra": "manual.PDF"}):
    with tempfile.TemporaryDirectory() as d:
        here = prepared(d, -1, **wrong)
        try:
            release(here); raise AssertionError(f"released in spite of {wrong}")
        except SystemExit:
            assert (here / "site/index.html").read_text() == "old" and (here / "next/when.json").is_file()

TEXT = "How a gear train slows things down: a crank & a gate.\n\n" + "Each wheel turns five times slower than the one before it. " * 5
def feed(*films):
    return ('<feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015" xmlns:media="http://search.yahoo.com/mrss/">' + "".join(
        f'<entry><yt:videoId>{v}</yt:videoId><title>T</title><link href="https://www.youtube.com/shorts/{v}"/><published>2026-12-27T01:00:00+00:00</published>'
        f'<media:group><media:description>{t.replace("&", "&amp;")}</media:description></media:group></entry>' for v, t in films) + "</feed>").encode()
def locked(root, minutes):
    here = pathlib.Path(root)
    (here / "site/builds/gate").mkdir(parents=True); (here / "locked").mkdir()
    (here / "site/builds/gate/index.html").write_text("soon"); (here / "site/index.html").write_text(soon("Gate") + " " + soon("Other")); (here / "site/sitemap.xml").write_text("<urlset>\n</urlset>\n")
    (here / "locked/gate.enc").write_bytes(lock({"index.html": f'<a href="{soon("Gate")}">'.encode(), "gate.pdf": b"%PDF secret"}, TEXT))
    at = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=minutes)
    (here / "locked/when.json").write_text(json.dumps({"at": at.isoformat()}))
    return here
with tempfile.TemporaryDirectory() as d:  # the PDF opens with its own film only
    here = locked(d, -1); page = here / "site/builds/gate/index.html"
    assert b"%PDF" not in (here / "locked/gate.enc").read_bytes()
    assert open_pdf(feed(("Cat_1234567", "another film " * 30), ("Dog_1234567", "")), here) == [] and page.read_text() == "soon"
    out = feed(("Gate_123456", TEXT.replace("\n", "\r\n") + " "), ("Cat_1234567", "another film " * 30))
    (here / "next").mkdir(); assert open_pdf(out, here) == [] and page.read_text() == "soon"; (here / "next").rmdir()
    assert open_pdf(out, here) == ["gate"] and page.read_text() == '<a href="https://www.youtube.com/shorts/Gate_123456">'
    assert (here / "site/index.html").read_text() == "https://www.youtube.com/shorts/Gate_123456 " + soon("Other")  # also when its title on YouTube is another one now
    assert (here / "site/builds/gate/gate.pdf").read_bytes() == b"%PDF secret" and (here / "site/sitemap.xml").read_text().count("/builds/gate/") == 1
    assert not (here / "locked").exists() and open_pdf(out, here) == []
try:
    lock({}, "short"); raise AssertionError("a short key was taken")
except ValueError:
    pass
def waits(here, answers=()):  # what a run waits for: the seconds, and how often it asks for the film
    slept, asked = [], iter(answers); wait(here, slept.append, lambda: next(asked)); return [round(s / 60) for s in slept], len(list(asked))
with tempfile.TemporaryDirectory() as d:
    assert waits(locked(d, 30)) == ([30], 0)
with tempfile.TemporaryDirectory() as d:
    assert waits(locked(d, 300)) == ([0], 0)  # too early for this run
with tempfile.TemporaryDirectory() as d:
    assert waits(locked(d, -1), [None, [], ["gate"]]) == ([0, 1, 1], 0)  # looks once a minute until the film is out
with tempfile.TemporaryDirectory() as d:
    assert waits(locked(d, -PATIENCE / 60 - 1)) == ([0], 0)  # looked long enough: go on with the site
with tempfile.TemporaryDirectory() as d:  # the switch comes before the PDF, and a late switch doesn't wait for it
    here = locked(d, 63); (here / "next").mkdir(); w = here / "next/when.json"; at = lambda m: w.write_text(json.dumps({"at": (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=m)).isoformat()}))
    at(30); assert waits(here) == ([30], 0)
    at(-5); assert waits(here) == ([], 0)
print("ok")
