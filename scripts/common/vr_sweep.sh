#!/bin/bash
# Launch each VR shortcut headless, wait for it to connect to SteamVR, record binding/error lines, kill it.
# usage: vr_sweep.sh [timeout_s=150] [ids...]   output: ~/PCVR/sweep-<date>.txt
T=${1:-150}; shift
OUT=~/PCVR/sweep-$(date +%Y%m%d-%H%M).txt
L=~/.local/share/Steam/logs/vrserver.txt
# shortcuts that run 'steam -applaunch <appid>' connect under the real appid: map shortcut id -> appid here
declare -A REAL=()
IDS=("$@")
[ ${#IDS[@]} -eq 0 ] && { echo "usage: vr_sweep.sh [timeout] <shortcut-appid>..."; exit 1; }
for id in "${IDS[@]}"; do
  key=${REAL[$id]:-$id}
  start=$(( $(wc -l < $L) + 1 )); t0=$(date +%s)
  gid=$(python3 ~/PCVR/bin/steam_shortcuts.py gameid $id)
  steam "steam://rungameid/$gid" >/dev/null 2>&1 &
  conn=""; 
  while [ $(( $(date +%s) - t0 )) -lt $T ]; do
    sleep 5
    if tail -n +$start $L | grep -a -q "SetApplicationPid appkey=steam.app.$key "; then conn=$(( $(date +%s) - t0 )); sleep 20; break; fi
  done
  {
    echo "=== $id (key $key) connected_after=${conn:-NEVER}s"
    tail -n +$start $L | grep -a -E "steam.app.$key|Loading [0-9]+ bindings|Unable to write|Unknown action|LoadActionManifest|legacy app" \
      | grep -a -v -E "No legacy bindings found|binary_path|ProcessConnected|SetApplicationPid|ProcessDisconnected|Clearing application" | cut -c26-260 | sort -u | head -14
  } >> $OUT
  bash ~/PCVR/bin/kill_app.sh $id >/dev/null 2>&1; [ "$key" != "$id" ] && bash ~/PCVR/bin/kill_app.sh $key >/dev/null 2>&1
  sleep 12
done
echo "DONE" >> $OUT; echo $OUT
