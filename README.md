# Brix Studios website

A home page, a page with every build (`site/builds/index.html`), and a page with free building instructions for each build in `site/builds/`. Everything the public sees is in `site/`. New YouTube uploads add themselves to the home page.

## How new videos appear
Twice an hour GitHub runs `update_builds.py`. It reads the channel's public YouTube feed, adds a card with the cover, title and date for each new upload, and publishes the page. GitHub may start a run late.
- The same videos go to every app, so only YouTube is read. Instagram needs a developer app with keys that expire.
- You can reword a card. It is never changed again.
- A video deleted from YouTube keeps its card: remove its `<li>` from `site/index.html` yourself.
- The home page shows up to seven cards: three on phones, five on tablets. Older ones stay in `site/index.html`, hidden, and the button under them leads to the page with every build.
- The same script writes that page, `site/builds/index.html`, from the home page's cards, at every run and every push. Don't edit it: change the card, or the page's own words and style in `all_builds()` in `update_builds.py`. To see it on the PC after changing a card, run `python update_builds.py`.
- If YouTube can't be read after four tries, the run shows a warning and stays green, the site is published as it is, and the next run tries again. So a red run needs a look: a test, the page check, the update itself or GitHub's publishing failed.
- If that warning comes back at every run for days, new videos have to be added by hand, and the channel's number in `update_builds.py` may be wrong.
- GitHub switches the schedule off after 60 days without changes in the project. Switch it back on under Actions.

## The page check
Before every publication GitHub runs `check_site.py` on everything in `site/`. If it finds a mistake, nothing is published, the site stays as it was, and the run's page names the mistake.
- Every page: a language, its own title, one main heading, words in every link, button and heading, an `alt` on every picture (empty if it is decoration), no `id` used twice.
- Every page but `404.html` also: its own description and its right address in `canonical`.
- `site/sitemap.xml` names every public page once, and no other. Not public are `404.html` and a page that says `noindex`, as a build page does until its video is out.
- Every link, picture, video, font and PDF inside the site exists, with the same capital letters, and isn't empty. A video on a page is 1.5 MB at most: a sneak peek, never the whole film.
- Links to other sites are not tried: their trouble must not stop us.

## Where it lives
https://thebrixstudios.com, published from this project's `main` branch. The domain is registered at Spaceship, where its DNS points to GitHub, and it is set under Settings > Pages; the old address, thebrixstudios.github.io, forwards to it. Every change to `main` goes live by itself.
If the address ever changes, change it at the top of `site/index.html`, in `site/robots.txt`, in `site/sitemap.xml`, in `all_builds()` in `update_builds.py` and at the top of `check_site.py` too.

GitHub Pages isn't for online shops. If the site starts selling, move `site/` to a host such as Netlify. Don't use Cloudflare Pages: it can't send part of a file, which iPhones usually need to play video (checked 23 Dec 2026).

## Change something later
GitHub's copy gains new cards by itself. Before changing the copy on the PC, run `git pull --rebase --autostash`, so an old copy never replaces them.
The build pages are written by a tool in the video project. Don't edit them by hand: the next run overwrites them.

## Let the site switch to a new film at its hour

`release.py` copies the files in `next/site/` over `site/` at the time in `next/when.json`; its first lines say how to prepare them. GitHub starts its hourly run late, so a run that starts up to 3 hours early waits for the hour. Links to a film without an address yet are written as `https://www.youtube.com/@thebrixstudios/shorts#new`; the first hourly run that finds the film on YouTube puts its own address there.

- `next/` can be read by everyone: no PDF and no whole film in it.
- Don't change `site/index.html` before the hour, or the release stops. If you must, write the new `python release.py stamp` into `next/when.json`.
- To call it off, delete `next/` and push.

The PDF opens by itself too, once the film is out. It waits in `locked/` together with its finished page, encrypted. Its key is the film's own YouTube description, which nobody outside can read before the film is public. From the time in `locked/when.json` on, the timed runs look for the film and open the file.

- The description on YouTube must be the one the file was locked with. Changed it? Lock the file again.
- Never write that description anywhere public before the film is out.
- To call it off, delete `locked/` and push.

## Change the featured video
Done with every new video, together with its card: the big film and "How the builds are made" always show the newest one. The page shows only a sneak peek, never the whole film; both links go to YouTube. Put the new clip and pictures in `site/media`. In `site/index.html`, find `FEATURED BUILD` and change everything the note there lists. The poster is 720 x 1280, the step pictures 480 x 480. No picture or word gives away the ending.
Sneak peek (needs ffmpeg), silent, plays once by itself: keep it under 5 seconds, with no flashes and without the ending: `ffmpeg -ss START -t 4.4 -i FINAL.mp4 -an -vf scale=720:1280,fps=30 -c:v libx264 -crf 27 -pix_fmt yuv420p -movflags +faststart site/media/NAME-preview.mp4`

The heading is made of bricks: see "The bricks" below. The pictures under "How the builds are made":

- Design: the build's own 3D model, pulled apart. Pack the model without the scenery (`python tools/pack_ldr.py`, in the video project), then `MODEL=...MODEL_Packed.mpd RENDER_OUT=DIR HANDHELD=0 PROFILE=quality-preview`, with the settings of `tools/look.txt`, before `blender -b --factory-startup --python render_cactus.py -- --blend` in its `tools` folder writes `DIR/MODEL_check.blend`. Then, here, `blender -b DIR/MODEL_check.blend --python art/exploded.py -- OUT.png` and `python art/design.py OUT.png`.
- Build and Animate: frames of the film, 960 x 960, and for phones 504 x 720 (`made-build-phone.avif`, `made-animate-phone.avif`). If the film shows no building, `art/halfbuilt.py` renders the same model half built for Build (its first lines say how).

A real LEGO set needs its set number and credit, and the footer's "original design" line must stay true.

## Commands
- See the page: open `site/index.html` in a browser
- Look for new uploads now: on GitHub, Actions, Website, "Run workflow"
- Check the pages: `python check_site.py`
- Test the three scripts: `python test_update_builds.py`, `python test_check_site.py` and `python test_release.py`

## The bricks

The whole page stands on one baseplate. `--u` in `site/index.html` is one stud, and every width, height and gap counts studs, so pictures, tiles, buttons and letters land on the grid. Keep new sizes in whole studs (`calc(4 * var(--u))`).

The plates, tiles, buttons, headings and logos are rendered by `art/bricks.py`. To change a heading:

1. Change its words in `WORDS` at the top of `art/bricks.py`. Each has a second entry for phones (`h1-phone`): change both. "How the builds are made" has a third, `about-wide`, for wide screens. A phone line fits 50 studs.
2. Render it: `blender -b --factory-startup --python art/bricks.py -- OUTDIR word-h1 word-h1-phone` (leave the names out to render everything, about 2 minutes).
3. Shrink it into the site: `python art/pack.py OUTDIR` (needs Pillow). It prints the new size.
4. In `site/index.html`, change the picture's `alt`, `width` and `height` to match, and the `width` and `height` of its phone `<source>`. Then set its `--w` in the CSS, once for phones and once for wide screens: the width divided by 16, without the last 3/4.

The letters live in `art/letters.py`. Card titles, labels and buttons use them as a font, `site/fonts/bricks.woff`, so new video titles are built from bricks by themselves; after changing a letter, run `python art/brickfont.py` (needs fonttools). Longer text is printed on tiles: wrap it in `<span class="tile">`. An emoji in a title shows as an ordinary emoji.

The row of BRIX studs, `site/media/stud-row.avif`, is the brand's own raised stud, coloured to the page's yellow (#f6c23b). It stands under the desk picture and under the footer. The grey plate of the "Coming soon" card, `site/media/plate-grey.avif`, is the same stud in #6c6e68 (288 pixels, one stud).

The logo in the footer, `site/media/logo-sign.webp`, is the brick-built one from the channel's cover, cut out of its yellow wall by `art/cut_sign.py` (its first lines say where the logo on the wall is).

The four social logos and the "Coming soon" question mark are brick mosaics drawn in `art/logos.py`, one letter for each brick.

The pictures under "How the builds are made" are real ones: `art/exploded.py` renders the first from the newest build's own 3D model and `art/design.py` puts it on the blue grid, and the other two are frames of its film. The desk photo is the channel's cover without the red tagline sign, because the headline below it says the same words.
