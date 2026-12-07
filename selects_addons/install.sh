#!/bin/zsh
# Adds the add-on (Space preview, shared favourites, Timeline section) to Selects' web page.
# Safe to run repeatedly; the launcher runs it on every start, so it comes back after Selects updates.
ST=$(echo $HOME/.local/share/uv/tools/selects/lib/python3*/site-packages/selects/server/static)
[ -f "$ST/index.html" ] || { echo "Selects page not found"; exit 1; }
cp "${0:A:h}/selects-addon.js" "$ST/assets/zz-selects-addon.js"
[ -f "$ST/index.html.orig" ] || cp "$ST/index.html" "$ST/index.html.orig"
# rebuild from the untouched original so old add-on tags never pile up
# the ?v= changes with every edit, so browsers never run a stale cached copy
V=$(/sbin/md5 -q "$ST/assets/zz-selects-addon.js" | cut -c1-10)
if ! grep -q "zz-selects-addon.js?v=$V" "$ST/index.html"; then
  sed "s#</head>#  <script defer src=\"/assets/zz-selects-addon.js?v=$V\"></script>\n</head>#" "$ST/index.html.orig" > "$ST/index.html"
fi
rm -f "$ST/assets/zz-hover-preview.js"
grep -q zz-selects-addon "$ST/index.html" && echo "Selects add-on installed"
