"""Run: python test_release.py"""
import datetime, json, pathlib, tempfile
from release import left, release, stamp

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
print("ok")
