# Brix Studios website

Free building instructions for our own brick builds: a home page, all builds with search and filters, categories, and one page for each build with its steps, parts list and PDF. Everything the public sees is in `site/`. Plain HTML, CSS and a little JavaScript, no cookies, no trackers, nothing loaded from other sites.

## Where the pages come from
All pages in `site/` are written by one tool in our private video project, `tools/site/make.py`, from the models, the PDF manuals and a short list of texts (`tools/site/builds.json`). **Don't edit the HTML files or `site/sitemap.xml` by hand**: the next run overwrites them. By hand are made: `site.js` (menu, sneak peek, cards), `list.js` (search and filters), `gallery.js` (pictures of a build), `steps.js` (the building steps, the parts list and its copy for BrickLink), `model.js` (the 3D model), and the pictures in `site/media`.

## How new videos appear
- **A film with building instructions** gets its page before it is out, with a silent sneak peek of under 5 seconds and without steps, parts or PDF. Once the film is out, they open by themselves (see below).
- **A film without instructions** adds itself. Twice an hour GitHub runs `update_builds.py`. It reads the channel's public YouTube feed and puts a card with cover, title and date under "Videos" on the home page. GitHub may start a run late. When such a film gets a build page later, the page maker takes its card away.
- The same videos go to YouTube and Facebook, so only YouTube is read.
- You can reword a card. It is never changed again. A video deleted from YouTube keeps its card: remove its `<li class=film>` from `site/index.html` yourself.
- If YouTube can't be read after four tries, the run shows a warning and stays green, and the next run tries again. So a red run needs a look: a test, the page check, the update itself or GitHub's publishing failed. If that warning comes back at every run for days, the channel's number in `update_builds.py` may be wrong.
- GitHub switches the schedule off after 60 days without changes in the project. Switch it back on under Actions.

## The page check
Before every publication GitHub runs `check_site.py` on everything in `site/`. If it finds a mistake, nothing is published, the site stays as it was, and the run's page names the mistake.
- Every page: a language, its own title, one main heading, words in every link, button and heading, an `alt` on every picture (empty if it is decoration), no `id` used twice.
- Every page but `404.html` also: its own description and its right address in `canonical`.
- `site/sitemap.xml` names every public page once, and no other. Not public are `404.html` and a page that says `noindex`, as a build page does until its video is out.
- Every link, picture, video, font and PDF inside the site exists, with the same capital letters, and isn't empty, also the pictures that the scripts load. A video on a page is 1.5 MB at most: a sneak peek, never the whole film.
- A file that no page uses is only a warning.
- Links to other sites are not tried: their trouble must not stop us.

## Where it lives
https://thebrixstudios.com, published from this project's `main` branch. The domain is registered at Spaceship, where its DNS points to GitHub, and it is set under Settings > Pages; the old address, thebrixstudios.github.io, forwards to it. Every change to `main` goes live by itself.
If the address ever changes, change it in `site/robots.txt`, at the top of `check_site.py`, in `release.py` and in the page maker.

GitHub Pages isn't for online shops. If the site starts selling, move `site/` to a host such as Netlify. Don't use Cloudflare Pages: it can't send part of a file, which iPhones usually need to play video (checked 23 Dec 2026).

## Change something later
GitHub's copy gains new cards by itself. Before changing the copy on the PC, run `git pull --rebase --autostash`, so an old copy never replaces them. Every push to `main` is live at once.

## Let the site switch to a new film at its hour

`release.py` copies the files in `next/site/` over `site/` at the time in `next/when.json`; its first lines say how to prepare them. GitHub starts its hourly run late, so a run that starts up to 3 hours early waits for the hour. Links to a film without an address yet are written as `https://www.youtube.com/@thebrixstudios/shorts#new-` and a mark made from its title on YouTube; the first run that finds a film with that title puts its own address there. If the title changes, run the page maker again.

- `next/` can be read by everyone: no PDF and no whole film in it.
- Don't change `site/index.html` before the hour, or the release stops. If you must, write the new `python release.py stamp` into `next/when.json`.
- To call it off, delete `next/` and push.

The PDF opens by itself too, once the film is out. It waits in `locked/` together with its finished page, encrypted. Its key is the film's own YouTube description, which nobody outside can read before the film is public. From the time in `locked/when.json` on, the timed runs look for the film and open the file.

- The description on YouTube must be the one the file was locked with. Changed it? Lock the file again.
- Never write that description anywhere public before the film is out.
- To call it off, delete `locked/` and push.

## Commands
- See the site: `python -m http.server 8000 --directory site`, then http://localhost:8000
- Look for new uploads now: on GitHub, Actions, Website, "Run workflow"
- Check the pages: `python check_site.py`
- Test the three scripts: `python test_update_builds.py`, `python test_check_site.py` and `python test_release.py`

## The way back to the old design
The tag `old-design` is the last version with the design of December 2026. To put it back online: `git rm -rq . && git checkout old-design -- .`, then the three tests and `python check_site.py`, commit and push. Films that came out since then add their cards by themselves at the next run; a page and PDF made only for the new design are gone until the new design is back.

## Pictures and fonts
- The font is Rubik (`site/fonts/rubik.woff`), free under the licence beside it, `OFL-Rubik.txt`.
- The logo `site/media/logo-b.webp` is the brick-built one from the channel's cover. The other files in `art/` made the pictures of the old design.
- `site/media/shorts.svg` is the mark of YouTube Shorts, drawn after the free icon of Simple Icons (CC0), in YouTube's red. Every link to a Short shows it.
- The platforms' logos in the footer. From the platforms themselves, fetched on 2 January 2027 and not changed except in size: `logo-youtube.svg` (the red 22 px icon for small sizes, from developers.google.com/youtube/terms/branding-guidelines; made for apps that use YouTube's Data API; the normal icon must be at least 100 px tall) and `logo-facebook.png` (the primary logo, from the pack on meta.com/brand/resources). Instagram and TikTok left the footer on 2 January 2027, because new videos go only to YouTube and Facebook; their logos are in Git's history (tag `before-two-apps`). No name stands beside them, because Facebook asks for that. The brick versions used before are in Git's history (tag `before-3d`).
- `model.bin` beside a build page is its 3D model, made from the same model file as the steps (`tools/site/model3d.py` in the private project). `parts-bricklink.xml` is its parts list with BrickLink's own numbers (`tools/site/bricklink.py`).
- The step pictures are put together from the drawings in our own PDF manuals.
