# Selects customisations

Features added on top of **Selects 0.1.21**, a local photo-culling app (installed with `uv tool`, web UI at `http://127.0.0.1:8765`). Use this file to track versions and to rebuild the features on another Mac.

Selects has no plug-in system. Everything here is built **beside** it, not inside its code or database:

| Piece | File | What it is |
|---|---|---|
| Timeline server | `scripts/timeline_server.py` | Small Python web server on `127.0.0.1:8766`. It serves the Timeline page and keeps the shared favourites. |
| Selects add-on | `scripts/selects_addons/selects-addon.js` | One JavaScript file added to Selects' web page. It adds Space preview, favourite stars and the Timeline section. |
| Add-on installer | `scripts/selects_addons/install.sh` | Copies the add-on into Selects and adds one `<script>` line to its `index.html`. Safe to re-run. |
| Launcher | `scripts/launch.sh` | Starts and stops both servers and reinstalls the add-on on every start. |
| Alfred apps | `~/Applications/Selects.app`, `Photo Timeline.app`, `Stop Selects.app` | Tiny AppleScript wrappers around `launch.sh`, so Alfred can open them. |

---

## Changelog

### v4 — 2026-12-07: unified app
- **Timeline is a section inside Selects.**
  - A "Timeline" item in Selects' left sidebar, under Curated, opens the Timeline beside the sidebar.
  - Its address is `#timeline` on the current page, for example `/curated#timeline`, because Selects' router doesn't recognise new paths.
- **Shared favourites.**
  - Every photo tile in Selects gets a ☆, and **F** over a hovered photo toggles it. The big preview shows "★ favourite".
  - Both apps read and write one list, kept by the Timeline server.
  - Each app refreshes when you switch to it, and every 10 seconds.
- **Hover + Space preview** in the Timeline, the same as in Selects.
- **Security:** the Timeline server now rejects requests from other websites.
  - It answers only pages from `127.0.0.1` / `localhost` on ports 8765 and 8766.
  - Every request that changes something must be JSON, which forces a cross-origin permission check that only Selects passes.
- The launcher starts the Timeline whenever it starts Selects. "Photo Timeline" in Alfred opens `/curated#timeline`.

### v3 — 2026-12-07: Space preview, library rename
- **Hover + Space preview in Selects**, on every grid (Curated, Search, collections).
  - ← → step through photos, and Space, Esc or a click closes the preview.
  - Clicking a tile still selects it.
  - Inside a text box, Space types normally.
- **Rename libraries** by clicking the library name at the top-left of the Timeline. Selects itself has no rename.
- **Fix:** two quick favourite clicks could collide while saving. Saves are now locked, and each writes its own temporary file.
- **Fix:** a rename now also stops stray Selects processes that aren't serving the page. They held an old copy of the library list and could overwrite it.

### v2 — 2026-12-05: orientation and favourites
- **All / Vertical / Horizontal** filter, with keys **A / V / H**.
  - Tiles show each photo's real shape, with a **V** or **H** badge.
  - The header counts keeps per orientation.
  - Orientation comes from each file's own rotation data (EXIF), so phone photos stored sideways are counted correctly.
- **Favourites** (☆ or **F**) and a **★ favourites only** filter.
- **Export ★**: copies the favourites matching the current orientation filter.
  - Full-resolution JPEG, original colour profile and photo data, uncropped.
  - Each export goes to a new folder, `exports/favourites_<date-time>[_vertical|_horizontal]/`.
- The Timeline follows whichever library is active in Selects.
- Alfred launcher apps added.

### v1: Timeline page
- Every photo in time order, grouped into **stops**: a new stop starts after a gap of more than 2 minutes.
- Click to keep or unkeep, **K** / **X** keep or reject, ← → move, big view, and a **kept only** filter.
- Keep and reject decisions are sent through Selects' own API, so they land in Curated and train its taste model.

---

## How each feature is built

### 1. The Timeline server (`timeline_server.py`)
- Plain Python standard library (`http.server`), plus Pillow and pillow-heif for reading photo orientation. It runs on Selects' own Python.
- **It reads Selects' database read-only** (`<library>/.selects/index.db`, opened with `mode=ro`), using the `photos` and `swipes` tables.
- **Every change goes through Selects' API** (`POST /api/swipes/{sha256}` with `{"decision": "keep"|"reject"}`), never directly into the database.
- Thumbnails and previews come straight from Selects: `/api/thumb/{sha256}` and `/api/preview/{sha256}`.
- It finds the active library with `GET /api/libraries`.
- Its own endpoints:

| Endpoint | Purpose |
|---|---|
| `GET /` | The Timeline page |
| `GET /favs` | Favourite photo ids, as a list of sha256 |
| `GET /state` | Active library name, every keep or reject decision, and the favourites (used to stay in sync) |
| `POST /fav/{sha256}` `{"on": true\|false}` | Add or remove a favourite |
| `POST /swipe/{sha256}` `{"decision": ...}` | Keep or reject, passed on to Selects |
| `POST /export` `{"shas": [...], "filter": "all"\|"v"\|"h"}` | Export favourites, then open the folder in Finder |
| `POST /rename` `{"name": "..."}` | Rename the active library |

- Its own data files:
  - `inventory/favourites.json`: the favourites list, keyed by sha256, so it works across libraries.
  - `inventory/orientation_cache.json`: each photo's orientation, worked out once.

### 2. The Selects add-on (`selects-addon.js`)
- **How it's injected.** `install.sh` copies the file into Selects' static folder, under `~/.local/share/uv/tools/selects/lib/python3.11/site-packages/selects/server/static/`:
  - `assets/zz-selects-addon.js` is the add-on.
  - `index.html` gets one line before `</head>`: `<script defer src="/assets/zz-selects-addon.js?v=<hash>">`.
  - `index.html.orig` is the untouched original. The installer always rebuilds `index.html` from it, so script lines never pile up.
  - The `?v=` hash changes whenever the add-on changes, so browsers never run an old cached copy.
- **Finding photos.** Every Selects grid uses thumbnails at `/api/thumb/<sha256>`. The add-on looks for those images rather than for Selects' internal class names, so it works on any grid.
- **Space preview.**
  - It listens for keys at the window level, before Selects' own handlers, and only takes over Space when the mouse is over a single photo.
  - It finds that photo with `document.elementsFromPoint`.
  - While the preview is open, all keys go to it, so nothing acts on the wrong photo.
- **Stars.**
  - A `MutationObserver` adds a ☆ to each photo tile as Selects draws them.
  - Clicks on the star are stopped before Selects sees them, so starring doesn't also select the photo.
  - F is left alone on Selects' Calibrate page, where it already has a job.
- **Timeline section.**
  - A link is added to the sidebar (`nav.rail`).
  - The Timeline is shown in a full-height embedded frame (an `iframe`) beside the sidebar when the address ends in `#timeline`.
  - The add-on watches the browser history so the frame hides as soon as you click any other section.
  - When you switch to the Timeline, the add-on tells it to refresh (`postMessage('tl-refresh')`).

### 3. Renaming a library
- Selects keeps its library list (`~/.selects/libraries.json`) in memory and writes it back whenever something changes. Editing the file while Selects runs would be overwritten.
- So a rename:
  1. stops every `selects serve` process;
  2. saves a backup (`libraries.json.bak-<date-time>`);
  3. changes the name with a safe write: write a temporary file, then swap it in;
  4. starts Selects again (`launch.sh start`).

### 4. Launcher and Alfred
- `launch.sh selects | timeline | start | stop`.
- Each start re-runs `install.sh` first, so the add-on comes back after a Selects update.
- Both servers start with outbound traffic blocked (`HTTPS_PROXY=http://127.0.0.1:9`, `NO_PROXY=127.0.0.1,localhost`), so photo GPS data is never sent for place-name lookups.
- Logs go to `~/Library/Logs/selects/`.
- The Alfred apps were made with:
  ```bash
  osacompile -o ~/Applications/"Photo Timeline.app" -e 'do shell script "/bin/zsh \"$HOME/Downloads/Trolltunga_workflow/scripts/launch.sh\" timeline > /dev/null 2>&1"'
  ```
  (`Selects.app` → `selects`, `Stop Selects.app` → `stop`)
- `Open Selects.command` and `Open Timeline.command` in the workflow folder are older launchers. They don't install the add-on, so prefer the Alfred apps.

---

## Rules the customisations follow
- **Never write to Selects' database directly.** Read it read-only, and make every change through Selects' API.
- **Original photos are read-only.** Exports are new copies, and the library holds links to the originals.
- **Keep the original colour.** Exports keep the original colour profile and photo data.
- **Everything runs locally.** Nothing is uploaded, and outbound calls are blocked.
- **Small and removable.** Selects' own files are touched in exactly two places: one added script file and one added line.

---

## Replicate on another Mac
1. Install Selects (`uv tool install selects`), then create or open a library in it.
2. Copy `scripts/` (with `timeline_server.py`, `launch.sh` and `selects_addons/`) and `inventory/` if you want to keep your favourites.
3. If the folder isn't `~/Downloads/Trolltunga_workflow`, update the paths: `W=` in `launch.sh`, and `W` / `DB` at the top of `timeline_server.py`.
4. Run `scripts/selects_addons/install.sh`, then `scripts/launch.sh timeline`.
5. Optional: make the Alfred apps with the `osacompile` command above.

## After a Selects update
Just start it from Alfred: the launcher reinstalls the add-on. If something breaks, the most likely causes are:
- Selects renamed its sidebar (`nav.rail`, `.rail-item`), which affects the Timeline link;
- Selects changed its thumbnail address (`/api/thumb/`), which affects the stars and the preview;
- Selects changed its keep/reject API (`/api/swipes/`), which affects the Timeline.

## Remove everything
```bash
ST=$(echo ~/.local/share/uv/tools/selects/lib/python3*/site-packages/selects/server/static)
cp "$ST/index.html.orig" "$ST/index.html" && rm "$ST/assets/zz-selects-addon.js"
```
Then stop using `launch.sh`, or remove the `install.sh` line from it. The Timeline server and your favourites file are separate and can stay.

## Known limits
- **Curated is untested.** The stars and preview were tested in Search; Curated tiles are built the same way.
- **Selects must be running** for the Timeline to work, and **the Timeline server must be running** for the stars in Selects to work. The launcher starts both.
- **Inside a text box, Space types a space.** Click on the page first, then Space previews.
