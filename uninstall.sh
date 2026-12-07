#!/bin/zsh
# Removes selects-plus from Selects. Your favourites and exports are kept.
HERE="${0:A:h}"
/bin/zsh "$HERE/launch.sh" stop 2>/dev/null
ST=$(ls -d $HOME/.local/share/uv/tools/selects/lib/python3*/site-packages/selects/server/static 2>/dev/null | head -1)
if [ -f "$ST/index.html.orig" ]; then
  cp "$ST/index.html.orig" "$ST/index.html" && rm -f "$ST/assets/zz-selects-addon.js" "$ST/index.html.orig"
  echo "✓ Selects restored to its original page"
fi
for a in "Selects" "Photo Timeline" "Stop Selects"; do
  [ -d "$HOME/Applications/$a.app" ] && mv "$HOME/Applications/$a.app" "$HOME/.Trash/$a $(date +%s).app"
done
echo "✓ apps moved to the Trash. Start Selects yourself with:  selects serve"
