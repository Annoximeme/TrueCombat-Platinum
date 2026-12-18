# Dev diary tools

The diary is one page, `docs/updates.html`. Entries are `<article class="entry rv" id="NNN">` blocks, newest on top.
Everything a reader can press (entry list, reading order, previous and next, jump bar, Share, Salute, read counts)
is added by the script at the end of that page, so an entry is plain markup.

## Adding an entry

1. Copy the newest `<article>` in `docs/updates.html`, give it the next number, and write the entry.
2. Add the entry to the `blogPost` list in the JSON-LD block in the page head, point the teaser strip on
   `docs/index.html` at it, and set today's date for `/updates` in `docs/sitemap.xml`.
3. Run `python tools/diary/share.py --cards`. It writes the share page `docs/diary/NNN.html` and draws the preview
   card `docs/img/hc/og-diary-NNN.jpg` and the small list picture `docs/img/hc/thumb-diary-NNN.jpg`.
   `python tools/diary/share.py --check` fails when any of them is missing or out of date.

## Under the hood box

Optional, one per entry at most: a folded box that explains how one thing works, in plain words, with a small
step diagram when it helps. It never contains source code from the game, not even a simplified version, and
nothing about hit checks, anti-cheat, server security, network messages, addresses or file paths.

```html
<details class="hood">
  <summary><span class="k">Under the hood</span><span class="t">Short title</span></summary>
  <p>What it does and why, in plain words.</p>
  <ol class="flow">
    <li><b>First step</b>One short line.</li>
    <li><b>Second step</b>One short line.</li>
    <li><b>Third step</b>One short line.</li>
  </ol>
</details>
```

The step list is optional; three to five steps read best.

## Read counts and salutes

`hc_diary.py` is the small service behind `/api/diary/`. It keeps per-entry daily totals and nothing about readers;
its header comment has the details. `deploy/install.sh` installs or updates it on the web server
(`--caddy` adds the route, `--undo` removes it). Tests: `python test_hc_diary.py` and `python test_share.py`.
