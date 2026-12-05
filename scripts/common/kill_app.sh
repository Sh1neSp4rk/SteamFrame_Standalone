#!/bin/bash
# Kills every process belonging to Steam app $1 (matched by SteamAppId in its environment, so the
# shell running this is never matched), then shows what Steam still lists as running.
APP=${1:?appid}
for p in $(ls /proc | grep -E '^[0-9]+$'); do
  [ "$p" = $$ ] && continue
  tr '\0' '\n' < /proc/$p/environ 2>/dev/null | grep -q -x "SteamAppId=$APP" && { kill -9 "$p" 2>/dev/null && echo "killed $p $(cat /proc/$p/comm 2>/dev/null)"; }
done
sleep 3
python3 ~/PCVR/bin/steam_eval.py 'JSON.stringify(SteamUIStore.RunningApps.map(a => a.appid))'
