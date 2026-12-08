# selects-plus

Add-ons for **[Selects](https://pypi.org/project/selects/)**, the local photo-culling app, that make reviewing a trip's photos faster:

- **Timeline:** every photo in time order, grouped into "stops" wherever there's a gap of more than 2 minutes. You see the trip as it happened and pick the best of each burst. It opens as its own section in Selects' sidebar.
- **Vertical / Horizontal views:** split your keeps by shape, because vertical posts and 16:9 videos need different photos. The header counts how many you've kept of each.
- **Favourites ★:** a shortlist on top of your keeps, such as "the 15 I'm actually posting". Star photos in Selects or in the Timeline; both share one list.
- **Export ★:** full-resolution copies of your favourites in one click, uncropped and with the original colour, ready for VSCO, Lightroom and so on.
- **Hover + Space preview:** point at any photo and press Space to see it big, like Quick Look on a Mac.
- **Best first:** in the Timeline, switch **Time / Best first** (or press **B**) to put each stop's strongest photo first. The score is the same one Selects ranks by: technical quality plus your learned taste. Stops stay in time order, so you still see the trip as it happened.
- **One taste across all libraries:** Selects learns your taste separately in each library, so a new trip starts from zero. **Train taste · all libraries** in the Timeline learns from your keep/reject decisions in every library and gives the result to each one. Old models are backed up.
- **Frees memory after indexing:** Selects keeps its AI models in memory after it finishes, which was seen at 20 GB while idle. Once Selects has been quiet for 5 minutes and still holds over 6 GB, selects-plus restarts it, which takes a few seconds. Nothing is lost. Both numbers can be changed in `config.env`.
- **Rename libraries:** Selects can't rename them itself; here you click the library name in the Timeline.

Everything runs on your own Mac. Nothing is uploaded, and the launcher blocks Selects' outbound calls, so photo locations stay private.

> selects-plus is an unofficial add-on made by a Selects user. It isn't affiliated with or supported by the makers of Selects.

---

## Install

You need a Mac with **Selects 0.1.21** (other versions may work, but this is the one it's tested with).

**1. Install Selects**, if you haven't already. Run this in Terminal:
```bash
brew install uv
```
```bash
uv tool install "selects[ml]"
```
Then run `selects serve`, add your photo folder on its **Libraries** page, and let it finish indexing.

**2. Download selects-plus.** Either:
- **Simplest:** on this page click the green **Code** button → **Download ZIP**, then unzip it somewhere permanent, such as `~/Applications/selects-plus`; or
- **With git** (makes updating easy):
  ```bash
  git clone https://github.com/grivachev/selects-plus.git ~/selects-plus
  ```

**3. Run the installer** from that folder:
```bash
cd ~/selects-plus && zsh install.sh
```
It adds the extras to Selects, creates three small apps in `~/Applications`, and opens Selects. The apps are **Selects**, **Photo Timeline** and **Stop Selects**, and you can open them from Spotlight, Alfred or Raycast.

## Use

| Where | What | How |
|---|---|---|
| Anywhere in Selects | Big preview | Hover over a photo, press **Space**. **← →** next / previous, **Space** or **Esc** closes |
| Anywhere in Selects | Favourite | Click the **☆** on a photo, or hover and press **F** |
| Review | Favourite the photo on screen | **☆ Favourite · F** button on the big photo, or just press **F** |
| Selects sidebar | Models, Updates, Theme | Under **More** (Search is in the top-right corner) |
| Selects sidebar | Timeline | Click **Timeline** (under Curated) |
| Timeline | Keep / unkeep | Click a photo, or **K** keep, **X** reject |
| Timeline | Filter | **All / Vertical / Horizontal** (keys **A / V / H**), **kept only**, **★ favourites only** |
| Timeline | Export favourites | **Export ★**: exports the favourites that match the current filter, then opens the folder |
| Timeline | Rename library | Click the library name at the top-left |

Favourites and exports go to the folders set in `config.env`:
- favourites: `~/Library/Application Support/selects-plus`;
- exports: `~/Pictures/Selects favourites`.

## Update

- **If you used git:** `cd ~/selects-plus && git pull`, then open **Stop Selects** and then **Selects**.
- **If you downloaded the ZIP:** download it again and replace the folder, but keep your `config.env`.

The extras come back on their own after a Selects update, because the launcher reinstalls them each time it starts.

## Uninstall
```bash
cd ~/selects-plus && zsh uninstall.sh
```
This restores Selects' original page and moves the three apps to the Trash. Your favourites and exports stay.

---

## Ideas, bugs and questions

This is a small personal project, and suggestions are welcome:
- **Found a bug or want a feature?** Open the **[Issues](../../issues)** tab, click **New issue**, and pick *Bug report* or *Feature request*. You'll need a free GitHub account.
- **Just a question or an idea to talk through?** Use **[Discussions](../../discussions)**.
- **Want to change the code yourself?** Fork the project (the **Fork** button, top-right), make your change, and open a **pull request**. It's explained in [CONTRIBUTING.md](CONTRIBUTING.md).
- **Watch** the project (top-right button) to be notified about new versions and replies.

## More

- [CHANGELOG.md](CHANGELOG.md): what changed in each version.
- [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md): how each feature is built on top of Selects, for anyone who wants to modify it or rebuild it.

## License

[MIT](LICENSE): free to use, change and share.
