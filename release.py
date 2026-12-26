"""Puts a prepared film online at its hour. Prepare: next/site/ holds the new files, laid out like site/, and next/when.json says
{"at": "2026-12-27T08:30:00+08:00", "made_for": "..."}; made_for is what `python release.py stamp` prints: the home page the files were made for.
GitHub starts its hourly run 30 to 60 minutes late. So a run that starts up to 3 hours early waits (`python release.py wait`), and then this copies the files.
next/ is public in the repository: never put a PDF or a whole film in it."""
import datetime, hashlib, json, pathlib, shutil, sys, time

HERE = pathlib.Path(__file__).parent
EARLY = 3 * 3600  # the job in .github/workflows/site.yml may run a little longer than this


def stamp(here=HERE):
    return hashlib.sha256((here / "site/index.html").read_text(encoding="utf-8").encode()).hexdigest()  # read as text: the same with Windows line ends


def left(here=HERE):
    """Seconds until the hour, or None if nothing is prepared."""
    file = here / "next/when.json"
    if file.is_file():
        at = datetime.datetime.fromisoformat(json.loads(file.read_text(encoding="utf-8"))["at"])
        return (at - datetime.datetime.now(datetime.timezone.utc)).total_seconds()


def release(here=HERE):
    seconds = left(here)
    if seconds is None or seconds > 0:
        return False
    if json.loads((here / "next/when.json").read_text(encoding="utf-8"))["made_for"] != stamp(here):
        raise SystemExit("::error::The home page changed after next/ was prepared, so nothing was released. Prepare next/ again.")
    if kept_back := [p.name for p in (here / "next").rglob("*") if p.suffix.lower() == ".pdf"]:
        raise SystemExit(f"::error::A PDF never goes online before its film: {kept_back}")
    shutil.copytree(here / "next/site", here / "site", dirs_exist_ok=True)
    shutil.rmtree(here / "next")
    return True


if __name__ == "__main__":
    if "stamp" in sys.argv:
        print(stamp())
    elif "wait" in sys.argv:
        if 0 < (left() or 0) <= EARLY:
            print(f"Waiting {left():.0f} seconds for the film's hour.", flush=True)
            time.sleep(max(0, left()))
    else:
        print("The prepared film is online." if release() else "Nothing to release.")
