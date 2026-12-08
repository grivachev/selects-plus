# Changelog

Versions are tagged in git (`v0.1` … `v1.0.0`). On GitHub, see the **Releases** page or the **Tags** list.

## v1.2.0 — 2026-12-08: frees memory after indexing
- **Frees memory after indexing:** Selects keeps its AI models in memory after indexing (it was seen holding 20 GB while idle). When it has been quiet for 5 minutes and holds over 6 GB, selects-plus restarts it. You can change both numbers, or turn it off, in `config.env`.

## v1.1.0 — 2026-12-08: best first, shared taste, Dupes fix
- **Best first in the Timeline:** switch **Time / Best first** (or press **B**). Each stop's photos are ordered by Selects' score, quality plus your taste, and the best one gets a yellow score. Stops stay in time order, and ← → follow the order you see.
- **Train taste · all libraries:** one taste model learned from your keep/reject decisions in every library, saved to each library (old models backed up). A new library gets your taste from day one.
- **Fixed a Selects bug:** on the Dupes page, photos from libraries other than the active one showed as a grey "files" box, and opened blank when double-clicked. Selects only serves pictures from the active library, so the Timeline server now serves thumbnails and previews from any library to the Selects page; other websites can't load them.
- **New doc:** `docs/MODELS.ru.md`, a Russian explainer of the models Selects uses: what each does, licences, CPU and RAM use, and how the taste model learns.

## v1.0.0 — 2026-12-07: first public release
- **Installable on any Mac.**
  - `install.sh` sets everything up and `uninstall.sh` removes it.
  - Folders come from `config.env` instead of being fixed paths, and the launcher finds Selects on its own.
- **Favourites in Review:** an always-visible **☆ Favourite · F** button on the big photo. **F** stars the photo on screen.
- **Tidier sidebar:** Search is hidden, because it's also at the top-right. Models, Updates and Theme fold under **More**.
- **Fixed a Selects bug:** the Models page showed only the sidebar (black in dark mode), because its layout has no styles.
- **Safer after Selects updates:** the add-on now rebuilds from the updated page, not an old copy. Before, that could have left Selects blank.
- **Stopping Selects** now waits, then forces it if needed. That was the cause of stray copies.
- Stars no longer appear on Videos, since favourites and exports are for photos.
- Stars now appear in background tabs too.
- If Selects isn't running, the Timeline says so instead of failing.
- Docs: README, how-it-works guide, contribution guide, and bug and feature-request forms.

## v0.4 — 2026-12-07: one app
- **Timeline is a section of Selects:** it opens from a link in Selects' sidebar and shows beside it.
- **Shared favourites:** a ☆ on every Selects photo, **F** on a hovered photo, and ★ in the preview. Selects and the Timeline share one list and keep each other up to date.
- **Hover + Space preview in the Timeline.**
- **Security:** the Timeline server only accepts requests from Selects and the Timeline itself, so other websites can't send it requests.

## v0.3 — 2026-12-07: preview and rename
- **Hover + Space preview in Selects**, on every photo grid.
- **Rename libraries** from the Timeline. Selects has no rename of its own.
- Fixed: two quick favourite clicks could collide while saving.
- Fixed: a rename now also stops leftover Selects processes that could undo it.

## v0.2 — 2026-12-05: orientation and favourites
- **All / Vertical / Horizontal** filter. Tiles show each photo's real shape, and the header counts keeps per orientation.
- **Favourites** and **Export ★**: full-resolution copies with the original colour and photo data.
- The Timeline follows whichever library is active in Selects.

## v0.1: Timeline
- Every photo in time order, grouped into stops wherever there's a gap of more than 2 minutes.
- Keep and reject decisions are sent through Selects' own API, so they show up in Curated and train its taste model.
- A launcher script and small Mac apps, so Spotlight and Alfred can start it.
