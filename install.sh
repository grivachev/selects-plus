#!/bin/zsh
# selects-plus installer: run once after downloading.  ./install.sh
set -e
HERE="${0:A:h}"
SELECTS_BIN="$HOME/.local/bin/selects"
[ -f "$HERE/config.env" ] && source "$HERE/config.env"

if [ ! -x "${SELECTS_BIN}" ]; then
  echo "Selects isn't installed yet. Install it first:"
  echo "  brew install uv            # or see https://docs.astral.sh/uv/"
  echo '  uv tool install "selects[ml]"'
  echo "Then open Selects once (selects serve) and add a photo library. After that, run ./install.sh again."
  exit 1
fi

# 1. Settings
if [ ! -f "$HERE/config.env" ]; then cp "$HERE/config.example.env" "$HERE/config.env"; echo "✓ created config.env (edit it to change folders)"; fi
chmod +x "$HERE/launch.sh" "$HERE/addon/install-addon.sh" "$HERE/uninstall.sh"

# 2. Add-on inside Selects (Space preview, favourite stars, Timeline section)
/bin/zsh "$HERE/addon/install-addon.sh"

# 3. Small apps in ~/Applications, so Spotlight / Alfred / Raycast can open them
mkdir -p "$HOME/Applications"
esc=${HERE//\\/\\\\}; esc=${esc//\"/\\\"}
make_app() {   # name, launch.sh command
  osacompile -o "$HOME/Applications/$1.app" -e "do shell script \"/bin/zsh \" & quoted form of \"$esc/launch.sh\" & \" $2 > /dev/null 2>&1\""
}
make_app "Selects" selects
make_app "Photo Timeline" timeline
make_app "Stop Selects" stop
echo "✓ apps added to ~/Applications: Selects, Photo Timeline, Stop Selects"

# 4. Start
/bin/zsh "$HERE/launch.sh" selects
echo "✓ done — Selects is open in your browser. Look for Timeline in its left sidebar."
