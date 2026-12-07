#!/bin/zsh
# Adds the hover-preview add-on to Selects' web page. Safe to run repeatedly; re-run after updating Selects.
ST=$(echo $HOME/.local/share/uv/tools/selects/lib/python3*/site-packages/selects/server/static)
SRC="${0:A:h}/hover-preview.js"
[ -f "$ST/index.html" ] || { echo "Selects page not found"; exit 1; }
cp "$SRC" "$ST/assets/zz-hover-preview.js"
if ! grep -q zz-hover-preview "$ST/index.html"; then
  cp "$ST/index.html" "$ST/index.html.orig"
  sed -i '' 's#</head>#  <script defer src="/assets/zz-hover-preview.js"></script>\n</head>#' "$ST/index.html"
fi
grep -q zz-hover-preview "$ST/index.html" && echo "hover preview installed"
