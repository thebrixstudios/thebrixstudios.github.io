"""Puts a prepared film online at its hour. Prepare: next/site/ holds the new files, laid out like site/, and next/when.json says
{"at": "2026-12-27T08:30:00+08:00", "made_for": "..."}; made_for is what `python release.py stamp` prints: the home page the files were made for.
GitHub starts its hourly run 30 to 60 minutes late. So a run that starts up to 3 hours early waits (`python release.py wait`), and then this copies the files.
next/ is public in the repository: never put a PDF or a whole film in it.

The PDF waits in locked/SLUG.enc, together with its page; locked/when.json says from when to look, {"at": "..."}. The key is the film's own description:
nobody can read that before the film is public, and then YouTube's feed gives it to us. So the PDF can't open before its film. `lock` makes the file."""
import datetime, hashlib, http.client, io, json, os, pathlib, re, shutil, subprocess, sys, time, zipfile
import xml.etree.ElementTree as ET

from update_builds import NS, SOON, read_feed, uploads

HERE = pathlib.Path(__file__).parent
EARLY = 3 * 3600  # the job in .github/workflows/site.yml may run a little longer than this and PATIENCE together
PATIENCE = 40 * 60  # how long a run looks for the film before it leaves that to the next one


def stamp(here=HERE):
    return hashlib.sha256((here / "site/index.html").read_text(encoding="utf-8").encode()).hexdigest()  # read as text: the same with Windows line ends


def left(here=HERE, folder="next"):
    """Seconds until the hour, or None if nothing is prepared."""
    file = here / folder / "when.json"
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


def openssl(way, data, text):
    key = hashlib.sha256(re.sub(r"[^a-z0-9]", "", text.lower()).encode()).hexdigest()  # letters and numbers only: spaces and line ends may come back changed
    run = subprocess.run(["openssl", "enc", way, "-aes-256-cbc", "-salt", "-pbkdf2", "-iter", "200000", "-md", "sha256", "-pass", "env:FILM_TEXT"],
                         input=data, capture_output=True, env={**os.environ, "FILM_TEXT": key})
    return run.stdout if run.returncode == 0 else b""


def lock(files, text):
    """The locked file with these {name: bytes}, which only this film description opens."""
    if len(text) < 200:
        raise ValueError("the description is too short to be a key")
    pack = io.BytesIO()
    with zipfile.ZipFile(pack, "w") as z:
        for name, data in files.items():
            z.writestr(name, data)
    return openssl("-e", pack.getvalue(), text)


def film_out(feed, here=HERE):
    """(locked file, its contents, the film's address) for each film that is out."""
    links = {vid: link for vid, _, _, link in uploads(feed)}
    texts = {e.findtext("yt:videoId", "", NS): e.findtext(".//{http://search.yahoo.com/mrss/}description") or "" for e in ET.fromstring(feed).findall("a:entry", NS)}
    found = []
    for file in sorted((here / "locked").glob("*.enc")):
        for vid, text in texts.items():
            data = openssl("-d", file.read_bytes(), text)
            if data and zipfile.is_zipfile(io.BytesIO(data)):  # a wrong key gives nothing, or noise
                found.append((file, zipfile.ZipFile(io.BytesIO(data)), links[vid]))
                break
    return found


def open_pdf(feed, here=HERE):
    """Once the film is out: its page with the PDF, and the page's line in the sitemap."""
    if (here / "next").exists():
        return []  # the prepared page comes first, or it would replace this one
    done = []
    for file, pack, link in film_out(feed, here):
        folder = here / "site/builds" / file.stem
        for name in pack.namelist():
            data = pack.read(name)
            if name.endswith(".html"):
                for stand_in in set(re.findall(re.escape(SOON) + r"[-\w]*", data.decode())):
                    data = data.replace(stand_in.encode(), link.encode())
                    home = here / "site/index.html"  # here too: the title may have changed since, then update_builds.py wouldn't know the film
                    home.write_text(home.read_text(encoding="utf-8").replace(stand_in, link), encoding="utf-8", newline="\n")
            (folder / pathlib.PurePath(name).name).write_bytes(data)
        sitemap = here / "site/sitemap.xml"
        line = f"  <url><loc>https://thebrixstudios.com/builds/{file.stem}/</loc></url>\n"
        if line not in (old := sitemap.read_text(encoding="utf-8")):
            sitemap.write_text(old.replace("</urlset>", line + "</urlset>"), encoding="utf-8", newline="\n")
        file.unlink()
        done.append(file.stem)
    if done and not list((here / "locked").glob("*.enc")):
        shutil.rmtree(here / "locked")
    return done


def ask_feed(look):
    """look(feed), or nothing when YouTube can't be read: the next run asks again."""
    try:
        feed = read_feed()
        ET.fromstring(feed)
    except (OSError, http.client.HTTPException, ET.ParseError) as e:
        print(f"::warning::YouTube could not be read, so the PDF stays locked: {e}")
        return None
    return look(feed)  # outside the try: our own mistakes must not look like YouTube's


def wait(here=HERE, sleep=time.sleep, out=lambda: ask_feed(film_out)):
    if (left(here) or 1) <= 0:
        return  # the site is late already: go
    ahead = min((s for s in (left(here), left(here, "locked")) if s and 0 < s <= EARLY), default=0)
    print(f"Waiting {ahead:.0f} seconds for the film's hour.", flush=True)
    sleep(ahead)
    while (left(here) or 1) > 0 and -PATIENCE < (left(here, "locked") or 1) <= 0 and not out():
        print("The film isn't out yet.", flush=True)
        sleep(60)


if __name__ == "__main__":
    if "stamp" in sys.argv:
        print(stamp())
    elif "wait" in sys.argv:
        wait()
    else:
        print("The prepared film is online." if release() else "Nothing to release.")
        if (left(folder="locked") or 1) <= 0:
            print("PDF opened:", ask_feed(open_pdf) or "none yet")
            if (left(folder="locked") or 0) < -2 * 3600:
                print("::error::The PDF is still locked 2 hours after its time. Is the film out, and is its description on YouTube the one it was locked with?")
