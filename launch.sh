#!/bin/zsh
# selects-plus launcher. Starts Selects and the Timeline server in the background.
#   launch.sh selects    start both, open Selects
#   launch.sh timeline   start both, open Selects on its Timeline section
#   launch.sh start      start both without opening a browser tab (also used after a rename)
#   launch.sh stop       stop both
HERE="${0:A:h}"
[ -f "$HERE/config.env" ] && source "$HERE/config.env"
SELECTS_BIN="${SELECTS_BIN:-$HOME/.local/bin/selects}"
# Selects' own Python (it has Pillow + pillow-heif, which the Timeline needs)
PY="${SELECTS_PY:-$(dirname "$(readlink -f "$SELECTS_BIN")")/python}"
export SELECTS_PLUS_DATA SELECTS_PLUS_EXPORTS SELECTS_PLUS_AUTO_RESTART_GB SELECTS_PLUS_AUTO_RESTART_QUIET_MIN
LOG="$HOME/Library/Logs/selects"; mkdir -p "$LOG"
# Block outbound calls so photo GPS data is never sent anywhere (local addresses still work).
export HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=127.0.0.1,localhost
up() { /usr/bin/curl -s -o /dev/null --noproxy '*' --max-time 2 "http://127.0.0.1:$1/" ; }
wait_up() { for i in {1..60}; do up $1 && return 0; sleep 0.5; done; return 1; }

start_selects() {
  /bin/zsh "$HERE/addon/install-addon.sh" > /dev/null 2>&1   # re-adds the add-on after Selects updates
  if ! up 8765; then
    # No folder argument: Selects opens whichever library you last picked on its Libraries page.
    nohup "$SELECTS_BIN" serve --host 127.0.0.1 --port 8765 --no-browser >> "$LOG/selects.log" 2>&1 &
    wait_up 8765
  fi
}
# The Timeline server also keeps the shared favourites, so it starts together with Selects.
start_timeline() {
  if ! up 8766; then
    nohup "$PY" "$HERE/timeline_server.py" >> "$LOG/timeline.log" 2>&1 &
    wait_up 8766
  fi
}

# Selects can ignore a normal stop while it's busy, leaving a stray copy behind; wait, then force.
stop_all() {
  pids=($(/usr/bin/pgrep -f "selects serve --host 127.0.0.1 --port 8765") $(/usr/bin/pgrep -f "$HERE/timeline_server.py"))
  for p in 8765 8766; do pids+=($(/usr/sbin/lsof -ti tcp:$p -sTCP:LISTEN)); done
  [ ${#pids} -eq 0 ] && return 0
  pids=(${(u)pids}); kill $pids 2>/dev/null
  alive() { local n=0 p; for p in $pids; do kill -0 $p 2>/dev/null && n=1; done; return $((1-n)); }
  for i in {1..20}; do alive || return 0; sleep 0.5; done
  for p in $pids; do kill -9 $p 2>/dev/null; done; sleep 0.5
}

case "$1" in
  selects)  start_selects; start_timeline; open "http://127.0.0.1:8765/" ;;
  timeline) start_selects; start_timeline; open "http://127.0.0.1:8765/curated#timeline" ;;
  start)    start_selects; start_timeline ;;   # no browser tab
  stop)     stop_all ;;
  *)        echo "usage: launch.sh selects | timeline | start | stop"; exit 1 ;;
esac
