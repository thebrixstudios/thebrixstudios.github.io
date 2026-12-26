"""Adds new YouTube uploads to site/index.html as cards, and writes site/builds/index.html, the page with every build, from those cards. Run: python update_builds.py"""
import datetime, html, http.client, pathlib, re, time, urllib.error, urllib.request
import xml.etree.ElementTree as ET

CHANNEL = "UCAF_Dh1LaCldSQdZeDb5ueg"  # youtube.com/@thebrixstudios
SITE = pathlib.Path(__file__).parent / "site"
MARK = "<!-- NEW UPLOADS GO HERE -->\n"
LAST = "        <!-- Keep this one last. -->\n"
SOON = "https://www.youtube.com/@thebrixstudios/shorts#new"  # stands on our pages for a film that is announced and has no address yet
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


def own_address(home, feed):
    """The announced film's own address once it is out; until then SOON. Its prepared card counts as its card."""
    cards = home.split(MARK)[-1].split("</ul>")[0]
    unseen = [link for vid, _, _, link in uploads(feed) if vid not in cards]
    return unseen[-1] if SOON in cards and unseen else SOON  # the oldest one we don't have yet: anything newer gets a card of its own


def all_builds(home):
    """The page with every build: the home page's cards, look and footer. The home page itself hides the older cards."""
    def part(pattern):
        if not (found := re.search(pattern, home, re.S)):
            raise ValueError(f"site/index.html has nothing like {pattern}")
        return found[0]
    if home.count(MARK) != 1 or home.split(MARK)[1].count(LAST) != 1:
        raise ValueError("site/index.html must contain the NEW UPLOADS GO HERE line once, and after it the Keep this one last line once")
    here = lambda text: re.sub(r"""((?:src|srcset)="|url\()(media|fonts)/""", r"\1/\2/", text)  # this page is one folder down
    cards = here(home.split(MARK)[1].split(LAST)[0])
    cards = re.sub(r'<h3>(?P<name>[^<]*)</h3>(?:(?!</li>).)*?<a class="more"(?! aria-label)(?= href="[^"]*">(?P<words>[^<]*)<)',
                   lambda m: m[0] + ' aria-label="' + f"{m['words']}: {m['name']}".replace('"', "&quot;") + '"', cards, flags=re.S)  # or a screen reader says the same words for every build
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
{part('<meta http-equiv="Content-Security-Policy".*?>')}
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>All brick builds and free instructions | Brix Studios</title>
<meta name="description" content="Every Brix Studios brick build in one place, newest first. Watch how each one is made, and look for the free building instructions.">
<meta name="theme-color" content="#f6c23b">
<meta property="og:type" content="website">
<meta property="og:title" content="All brick builds and free instructions">
<meta property="og:description" content="Every Brix Studios brick build in one place, newest first.">
<meta property="og:url" content="https://thebrixstudios.com/builds/">
{part('<meta property="og:image".*?(?=<link)')}<link rel="canonical" href="https://thebrixstudios.com/builds/">
<link rel="icon" href="/media/icon-48.png" sizes="48x48">
<link rel="apple-touch-icon" href="/media/icon-180.png">
<!-- Written by update_builds.py from the cards on the home page: change them there, or the next run overwrites it. -->
{here(part("<style>.*?</style>"))}
<style>
/* every build */
.home {{ display: inline-block; padding-top: calc(2 * var(--u)); }}
.home img {{ width: calc(34 * var(--u)); }}
.head {{ display: grid; gap: calc(3 * var(--u)); }}
.head h1 {{ font-size: 2.1875rem; font-weight: 400; line-height: 1.2; }}
.every {{ background-color: var(--mat); background-image: url(/media/plate-blue.avif); }}
.every .prints {{ margin-top: 0; }}
.unseen {{ position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }} /* for screen readers */
.every .print:hover {{ filter: brightness(1.05); }}
.every .btn:focus-visible {{ outline-color: #fff; }}
@media (max-width: 639.98px) {{ /* phones: the picture beside the words, so many builds stay a short page */
  .every .print {{ --b: 26; display: grid; grid-template: auto auto 1fr auto / calc(18 * var(--u)) 1fr; gap: var(--u) calc(2 * var(--u)); min-height: calc(30 * var(--u)); padding: 0 calc(2 * var(--u)) calc(2 * var(--u)) 0; }}
  .every .print > * {{ grid-column: 2; }}
  .every .print > :not(:first-child) {{ margin-inline: 0; }}
  .every .print > img {{ grid-area: 1 / 1 / -1; height: 0; min-height: calc(100% + 2 * var(--u)); margin: 0; }}
  .every .print h3 {{ margin-top: calc(2 * var(--u)); }}
  .every .print p {{ font-size: 1rem; }}
  .every .print a {{ width: auto; align-self: end; padding: calc(1.5 * var(--u)) var(--u); font-size: .875rem; }}
}}
@media (min-width: 816px) and (max-width: 1179.98px) {{ .every .prints {{ --cards: 3; --card: 30; --pic: 36; --gap: 4; --label: 1.09375rem; }} }}
</style>
</head>
<body>
<main>
  <section class="band">
    <div class="inner head">
      <nav aria-label="Brix Studios"><a class="home" href="/"><img src="/media/logo-sign.webp" alt="Brix Studios" width="680" height="199"></a></nav>
      <h1>All builds</h1>
      <p><span class="tile">Every build, newest first. Look for the free building instructions.</span></p>
    </div>
  </section>
  <section class="band every">
    <div class="inner">
      <h2 class="unseen">Newest first</h2>
      <ul class="prints">
{cards}      </ul>
      <a class="all btn" href="https://www.youtube.com/@thebrixstudios/shorts">See every video on YouTube</a>
    </div>
  </section>
</main>

{here(part("<footer.*?</footer>"))}
</body>
</html>
"""


def write_all_builds():
    """Always, so a card that was reworded by hand is right there too."""
    page = all_builds((SITE / "index.html").read_text(encoding="utf-8"))
    file = SITE / "builds/index.html"
    if not file.is_file() or file.read_text(encoding="utf-8") != page:
        file.parent.mkdir(exist_ok=True)
        file.write_text(page, encoding="utf-8", newline="\n")
        print("Wrote the page with all builds.")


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
        link = own_address(old, feed)
        new = add_new(old.replace(SOON, link), feed, lambda vid: covers.update({vid: cover(vid)}))
    except (OSError, http.client.HTTPException, ET.ParseError) as e:  # YouTube's trouble, not ours: nothing is changed and the run stays green
        print(f"::warning::YouTube could not be read, so no new videos were added: {e}. The next run tries again.")
        return
    for vid, picture in covers.items():
        (SITE / f"media/yt-{vid}.jpg").write_bytes(picture)
    for page in SITE.glob("builds/*/index.html") if link != SOON else ():
        page.write_text(page.read_text(encoding="utf-8").replace(SOON, link), encoding="utf-8", newline="\n")
    if new != old:
        index.write_text(new, encoding="utf-8", newline="\n")
    print("Added new uploads." if new != old else "Nothing new.")


if __name__ == "__main__":
    main()
    write_all_builds()
