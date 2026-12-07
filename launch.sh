#!/bin/zsh
# Starts Selects / the Timeline page in the background and opens them in the browser.
# Used by ~/Applications/Selects.app, Photo Timeline.app and Stop Selects.app (so Alfred can find them).
#   launch.sh selects | timeline | start | stop
W="$HOME/Downloads/Trolltunga_workflow"
PY="$HOME/.local/share/uv/tools/selects/bin/python"
LOG="$HOME/Library/Logs/selects"; mkdir -p "$LOG"
# Block outbound calls so GPS coordinates are never sent anywhere.
export HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=127.0.0.1,localhost
up() { /usr/bin/curl -s -o /dev/null --noproxy '*' --max-time 2 "http://127.0.0.1:$1/" ; }
wait_up() { for i in {1..60}; do up $1 && return 0; sleep 0.5; done; return 1; }

start_selects() {
  /bin/zsh "$W/scripts/selects_addons/install.sh" > /dev/null 2>&1   # re-adds Space preview after Selects updates
  if ! up 8765; then
    # No folder argument: Selects opens whichever library you last picked on its Libraries page.
    nohup "$HOME/.local/bin/selects" serve --host 127.0.0.1 --port 8765 --no-browser >> "$LOG/selects.log" 2>&1 &
    wait_up 8765
  fi
}

# The Timeline server also keeps the shared favourites, so Selects starts it too.
start_timeline() {
  if ! up 8766; then
    nohup "$PY" "$W/scripts/timeline_server.py" >> "$LOG/timeline.log" 2>&1 &
    wait_up 8766
  fi
}

case "$1" in
  selects)  start_selects; start_timeline; open "http://127.0.0.1:8765/" ;;
  timeline) start_selects; start_timeline; open "http://127.0.0.1:8765/curated#timeline" ;;   # Timeline now lives inside Selects
  start)    start_selects ;;   # start Selects without opening a browser tab
  stop)     for p in 8765 8766; do
              pid=$(/usr/sbin/lsof -ti tcp:$p -sTCP:LISTEN); [ -n "$pid" ] && kill $pid
            done ;;
esac
