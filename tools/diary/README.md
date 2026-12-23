# Dev diary tools

The diary is one page, `docs/updates.html`. Entries are `<article class="entry" id="NNN">` blocks, newest on top.
The page shows one entry at a time. Everything a reader can press (entry list, reading order, previous and next,
jump bar, picture viewer, before and after slider, Share, Salute, read counts) is added by the script at the end of
that page, so an entry is plain markup. Without scripts the page shows all entries below each other.

Pictures inside an entry:

- `<figure>` is a full-width picture. Two of them in a row end up side by side; in a row of three the first stays large.
- `<figure class="pair">` holds two shots of the same spot. With a `<span>` label on both ("Before", "After") they
  become one picture with a slider. Without labels they stay side by side.
- `<figure class="clip">` is a silent looping video that plays while it is on screen.

## Adding an entry

1. Copy the newest `<article>` in `docs/updates.html`, give it the next number, and write the entry. The entry list
   shows its first picture; to pick another, add `data-cover="img/hc/<file>"` after the `id`.
   Update the opening of the page as well: the picture, the number in `open-diary-NNN.webp` (the phone cut of that
   picture, step 3 draws it), and the date, title and number in the `id="latest"` link.
2. Add the entry to the `blogPost` list in the JSON-LD block in the page head. On `docs/index.html`,
   put it first in the three diary cards and drop the oldest. Set today's date for `/` and `/updates` in
   `docs/sitemap.xml`.
3. Run `python tools/diary/share.py --cards`. It writes the share page `docs/diary/NNN.html` and draws the preview
   card `docs/img/hc/og-diary-NNN.jpg`, the small list picture `docs/img/hc/thumb-diary-NNN.jpg` and the
   phone cut of the opening picture `docs/img/hc/open-diary-NNN.webp`.
   `python tools/diary/share.py --check` fails when any of them is missing or out of date, when the opening of the
   page does not show the newest entry, or when the cards on the front page do not show the newest three.

## Read counts and salutes

`hc_diary.py` is the small service behind `/api/diary/`. It keeps per-entry daily totals and nothing about readers;
its header comment has the details. `deploy/install.sh` installs or updates it on the web server
(`--caddy` adds the route, `--undo` removes it). Tests: `python test_hc_diary.py` and `python test_share.py`.
