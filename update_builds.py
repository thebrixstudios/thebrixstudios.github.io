"""Adds new YouTube uploads to site/index.html as cards. Run: python update_builds.py"""
import datetime, html, http.client, pathlib, re, time, urllib.error, urllib.request
import xml.etree.ElementTree as ET

CHANNEL = "UCAF_Dh1LaCldSQdZeDb5ueg"  # youtube.com/@thebrixstudios
SITE = pathlib.Path(__file__).parent / "site"
MARK = "<!-- NEW UPLOADS GO HERE -->\n"
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}


def get(url):
    with urllib.request.urlopen(url, timeout=30) as r:
        return r.read()


def read_feed(waits=(10, 30, 60)):
    """YouTube's feed fails now and then, also with a 404, and works again a moment later."""
    url = f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL}"
    for wait in waits:
        try:
            return get(url)
        except (OSError, http.client.HTTPException) as e:  # no answer, an error page, or cut off halfway
            print(f"::warning::YouTube's feed: {e}. Trying again in {wait} seconds.")  # GitHub shows this on the run's page
            time.sleep(wait)
    return get(url)


def uploads(feed):
    """Newest first: (id, title, date, link)."""
    for e in ET.fromstring(feed).findall("a:entry", NS):
        vid = e.findtext("yt:videoId", "", NS)
        if not re.fullmatch(r"[\w-]{11}", vid):
            raise ValueError(f"odd video id: {vid!r}")
        raw = e.findtext("a:title", namespaces=NS)
        title = " ".join(re.sub(r"(?<!\S)#\w+", "", raw).split()) or raw
        day = datetime.date.fromisoformat(e.findtext("a:published", namespaces=NS)[:10])
        short = "/shorts/" in e.find("a:link", NS).get("href")
        yield vid, title, day, f"https://www.youtube.com/{'shorts/' if short else 'watch?v='}{vid}"


def card(vid, title, day, link):
    t = html.escape(title)
    return f"""        <li class="print">
          <img src="media/yt-{vid}.jpg" alt="" loading="lazy">
          <h3>{t}</h3>
          <p>{day.day} {day:%B %Y}</p>
          <a href="{link}" aria-label="Watch on YouTube: {t}">Watch on YouTube</a>
        </li>
"""


def add_new(page, feed, save_cover):
    if page.count(MARK) != 1:
        raise ValueError("site/index.html must contain the NEW UPLOADS GO HERE line once")
    for v in reversed(list(uploads(feed))):  # oldest first, so the newest ends on top
        if v[0] not in page.split(MARK)[1].split("</ul>")[0]:  # look only in the list of cards: the featured video links to YouTube too
            save_cover(v[0])
            page = page.replace(MARK, MARK + card(*v))
    return page


def cover(vid):
    for name in ("oardefault", "maxresdefault", "hqdefault"):  # upright Short cover first, then wide ones
        try:
            if picture := get(f"https://i.ytimg.com/vi/{vid}/{name}.jpg"):
                return picture
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
    raise OSError(f"no cover picture for {vid}")


def main():
    index = SITE / "index.html"
    old = index.read_text(encoding="utf-8")
    covers = {}
    try:
        feed = read_feed()
        if b"<entry>" not in feed:
            raise OSError("its feed has no videos in it")  # the channel has some
        new = add_new(old, feed, lambda vid: covers.update({vid: cover(vid)}))
    except (OSError, http.client.HTTPException, ET.ParseError) as e:  # YouTube's trouble, not ours: nothing is changed and the run stays green
        print(f"::warning::YouTube could not be read, so no new videos were added: {e}. The next run tries again.")
        return
    for vid, picture in covers.items():
        (SITE / f"media/yt-{vid}.jpg").write_bytes(picture)
    if new != old:
        index.write_text(new, encoding="utf-8", newline="\n")
    print("Added new uploads." if new != old else "Nothing new.")


if __name__ == "__main__":
    main()
