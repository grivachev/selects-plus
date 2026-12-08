# How selects-plus works

This is for anyone who wants to modify selects-plus, or rebuild the same ideas for another app.

Selects has no plug-in system, so everything is built **beside** it. selects-plus never edits Selects' code logic or its database:

| Piece | File | What it is |
|---|---|---|
| Timeline server | `timeline_server.py` | A small Python web server on `127.0.0.1:8766`. It serves the Timeline page and keeps the shared favourites. |
| Selects add-on | `addon/selects-addon.js` | One JavaScript file added to Selects' web page: Space preview, favourite stars and the Timeline section. |
| Add-on installer | `addon/install-addon.sh` | Copies the add-on into Selects and adds one `<script>` line to its `index.html`. Safe to re-run. |
| Launcher | `launch.sh` | Starts and stops both servers, and reinstalls the add-on on every start. |
| Installer | `install.sh`, `uninstall.sh` | One-time setup and removal, including the three small Mac apps. |
| Settings | `config.env` (made from `config.example.env`) | Where favourites and exports go. It isn't uploaded to git. |

## Rules the code follows
- **Never write to Selects' database directly.** It's only read (opened with `mode=ro`), and every change goes through Selects' own API.
- **Original photos are only read.** Exports are new copies.
- **Exports keep the original colour profile and photo data.**
- **Everything runs locally.** The launcher sets `HTTPS_PROXY=http://127.0.0.1:9` and `NO_PROXY=127.0.0.1,localhost`, so outbound calls fail and photo GPS data is never sent anywhere.
- **Selects' own files are touched in exactly two places:** one added script file and one added line in its page. Both can be removed with `uninstall.sh`.

## 1. Timeline server (`timeline_server.py`)

- It uses Python's standard library (`http.server`), plus Pillow and pillow-heif to read photo orientation. It runs on Selects' own Python, which already has both.
- **What it reads from Selects:**
  - `GET /api/libraries` → the active library → its database at `<library>/.selects/index.db` (tables `photos` and `swipes`);
  - thumbnails `/api/thumb/{sha256}` and previews `/api/preview/{sha256}`, which are loaded by the page directly.
- **What it sends to Selects:** keep or reject decisions, `POST /api/swipes/{sha256}` with `{"decision": "keep"|"reject"}`.
- **Its own endpoints:**

| Endpoint | Purpose |
|---|---|
| `GET /` | The Timeline page |
| `GET /favs` | Favourite photo ids (sha256 list) |
| `GET /state` | Active library name, every keep or reject decision, and the favourites (used to stay in sync) |
| `POST /fav/{sha256}` `{"on": true\|false}` | Add or remove a favourite |
| `POST /swipe/{sha256}` `{"decision": ...}` | Keep or reject, passed on to Selects |
| `POST /export` `{"shas": [...], "filter": "all"\|"v"\|"h"}` | Export favourites, then open the folder in Finder |
| `POST /rename` `{"name": "..."}` | Rename the active library (see section 3) |
| `POST /taste/train-all` `{}` | Train one taste model on the decisions in every library (see section 5) |
| `GET /libimg/thumbs\|previews/{sha256}` | A thumbnail or preview from any library; Selects only serves the active one. Used by the Dupes page fix. Refused for other websites. |

- **Security.** The server only answers pages from `127.0.0.1` / `localhost` on ports 8765 and 8766. Every request that changes something must be JSON, which makes browsers ask the server's permission first for requests from other sites, and only Selects is allowed. So a website open in your browser can't send it requests.
- **Data**, in `SELECTS_PLUS_DATA`:
  - `favourites.json`: a list of sha256 ids, so favourites work across libraries;
  - `orientation_cache.json`: each photo's orientation, worked out once from the file's own rotation data (EXIF), because the size Selects stores for iPhone HEIC photos ignores rotation.
- **Stops:** a new stop starts when two photos are more than `GAP = 120` seconds apart.
- **Best-first score (0–100)**, worked out like Selects' Curated ranking: the quality score (HyperIQA + NIMA, via Selects' own `rank_score`) as a percentile within the library, blended with the taste model's score using the taste model's own weight (0 to 40%).

## 2. Selects add-on (`addon/selects-addon.js`)

- **How it's injected.** `install-addon.sh` finds Selects' web files at `~/.local/share/uv/tools/selects/lib/python3.*/site-packages/selects/server/static/` and:
  - copies the add-on to `assets/zz-selects-addon.js`;
  - saves the untouched `index.html` as `index.html.orig`, once;
  - rebuilds `index.html` from that original with one extra line before `</head>`: `<script defer src="/assets/zz-selects-addon.js?v=<hash>">`. The `?v=` changes whenever the add-on changes, so browsers never run a stale cached copy.
- **Finding photos.** Every Selects grid uses thumbnail images at `/api/thumb/<sha256>`, and Review's big photo is `/api/editor/result/<sha256>`. The add-on looks for those images rather than for Selects' internal class names, so it works on every page.
- **Pages left alone:** Calibrate, which uses F itself, and Videos, because favourites are for photos.
- **Space preview.**
  - A key listener at the window level runs before Selects' own handlers. It only takes Space when the mouse is over a single photo, found with `document.elementsFromPoint`.
  - While the preview is open, every key goes to it, so nothing acts on the wrong photo.
  - Inside text boxes, Space is left alone.
- **Favourite stars.**
  - A `MutationObserver` adds a ☆ to each photo tile as Selects draws it.
  - Clicks on the star are stopped before Selects sees them, so starring doesn't also select the photo.
  - Photos 300 px or wider, such as Review's big photo, get an always-visible **☆ Favourite · F** button in the bottom-right corner, away from Review's own buttons. There, **F** stars the photo on screen even when the mouse isn't over it.
- **Timeline section.**
  - A link is added to Selects' sidebar (`nav.rail`).
  - On any address ending in `#timeline`, the Timeline page is shown in a full-height embedded frame (an `iframe`) beside the sidebar. A `#…` ending is used because Selects' router ignores it but would fail on a new path.
  - The add-on watches the browser history (`pushState`, `popstate`, `hashchange`) and hides the frame when you click another section.
  - When you return to the Timeline, the add-on tells it to refresh (`postMessage('tl-refresh')`).
- **Staying in sync.**
  - Selects reloads favourites when you come back from the Timeline or switch to its tab.
  - The Timeline calls `/state` when it gets focus, when it's told to, and every 10 seconds while visible.

- **Sidebar tidy-up**, all through styling so Selects' own page code is never rearranged:
  - Search is hidden;
  - Models, Updates and Theme are grouped last, using CSS `order`, and only shown when **More** is open. The open/closed state is saved in `localStorage`, and the group opens automatically on those pages.
- **Models page fix.** Selects' Models page uses a layout name, `.app-shell`, that has no styles, so the sidebar filled the screen. The add-on gives it the same two-column layout as the other pages.
- **Surviving updates.** If Selects' page doesn't contain the add-on line, it's a fresh page from Selects itself, so `install-addon.sh` saves it as the new original before adding the line.

## 3. Renaming a library

Selects keeps its library list (`~/.selects/libraries.json`) in memory and writes it back whenever something changes, so editing the file while Selects runs would be overwritten. A rename therefore:
1. stops every `selects serve` process, including stray ones not serving the page. Selects can ignore a normal stop while it's busy, so it waits 10 seconds, then forces it;
2. saves a backup (`libraries.json.bak-<date-time>`);
3. writes the new name to a temporary file and swaps it in, so the list is never half-written;
4. starts Selects again (`launch.sh start`).

## 4. Launcher and apps

- `launch.sh selects | timeline | start | stop`. Every start re-runs `install-addon.sh`, so the add-on comes back after a Selects update.
- Logs go to `~/Library/Logs/selects/`.
- `install.sh` makes the apps with `osacompile`. Each one is a one-line AppleScript that runs `launch.sh`.

## 5. Shared taste (`shared_taste.py`)

- Reads every library's swipes and SigLIP embeddings, read-only, and trains Selects' own logistic regression on all of them (functions from `selects.ml.taste`, so the file is exactly what Selects expects).
- Saves a copy to every library's `.selects/taste.npz`. In each copy, that library's own decisions count `CURRENT_WEIGHT = 2` times, so each trip keeps a little of its own taste.
- The old model is copied to `taste.npz.bak-<time>` first, and the new file is written atomically. Selects reads the file on each ranking, so no restart is needed.
- Same limits as Selects: at least 100 decisions in total and 10 of each kind.
- Pressing **Train** in Selects' own taste card retrains that library on its own decisions only, replacing the shared model there. Press **Train taste · all libraries** again to bring it back.
- It can also be run on its own: `<Selects' python> shared_taste.py`.

## 6. Memory watchdog (in `timeline_server.py`)

- Selects keeps its models and indexing buffers in memory after it finishes, and has no setting to release them; only a restart does.
- Every minute, the Timeline server checks Selects:
  - **busy** means indexing (`/api/libraries/status`), a duplicate scan (`/api/dedup/status`), or more than 15% of one CPU core since the last check;
  - **memory** is the process footprint from macOS' `footprint` tool, the "Memory" column in Activity Monitor, including compressed and swapped memory.
- If it has been quiet for `SELECTS_PLUS_AUTO_RESTART_QUIET_MIN` minutes (default 5) and holds more than `SELECTS_PLUS_AUTO_RESTART_GB` (default 6; 0 = off), it stops and starts Selects, the same way a rename does. At most once every 30 minutes.
- Each restart is logged to `auto-restart.log` in `SELECTS_PLUS_DATA`.
- An open Selects tab may need a reload afterwards. Keeps, favourites and taste are all on disk.

## If a Selects update breaks something

Start it again from the apps first, which reinstalls the add-on. If something is still broken, the likely cause is one of these:

| Symptom | Likely cause |
|---|---|
| No Timeline link in the sidebar | Selects renamed `nav.rail` / `.rail-item` |
| No stars, or Space does nothing | Thumbnails moved away from `/api/thumb/` |
| Timeline keeps or rejects fail | `/api/swipes/` changed |
| Timeline empty or erroring | `/api/libraries` or the database tables changed |

Please open an issue with your Selects version (`selects --version`).
