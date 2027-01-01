#!/bin/sh
# Steam launch wrapper for Max Payne 1 VR (evilSheep) on Steam Frame, modelled on mp2vr-launch.sh.
# Launch options for Max Payne (app 12140):
#   "/home/steamos/.local/share/mp1vr/mp1vr-launch.sh" %command%
# Undo: clear the launch options (or run mp1vr-uninstall.sh).

# The mod's d3d8.dll (D3D8 -> D3D9Ex bridge that loads maxpaynevr.asi) and Microsoft's D3DX9 / shader
# compiler beside the exe must win over Wine's builtins.
export WINEDLLOVERRIDES="${WINEDLLOVERRIDES:-d3d8,d3dx9_43,d3dcompiler_43=n,b}"

# FEX memory-ordering emulation stays at Proton's default here: this mod runs Jolt physics on worker
# threads. MP1VR_TSO=0 %command% turns it off (about 12% faster on Max Payne 2) if it proves stable.
if [ "${MP1VR_TSO:-1}" = 0 ]; then
    export FEX_TSOENABLED=0
fi

# Keep the game's main thread alone on the fastest core and everything else off it.
pin_game() {
    pattern='Max Payne[\\]maxpayne\.exe'
    tries=0
    while [ "$tries" -lt 180 ]; do
        pid=$(pgrep -f "$pattern" | head -n 1)
        [ -n "$pid" ] && break
        tries=$((tries + 1))
        sleep 1
    done
    [ -n "${pid:-}" ] || return 0
    allowed=$(taskset -cp "$pid" 2>/dev/null | sed 's/.*: //')
    prime=
    best=0
    for cpu in $(echo "$allowed" | tr ',' ' ' | awk '{for(i=1;i<=NF;i++){n=split($i,r,"-"); for(c=r[1];c<=(n>1?r[2]:r[1]);c++) print c}}'); do
        capacity=$(cat "/sys/devices/system/cpu/cpu$cpu/cpu_capacity" 2>/dev/null || echo 0)
        if [ "$capacity" -gt "$best" ]; then best=$capacity; prime=$cpu; fi
    done
    [ -n "$prime" ] || return 0
    others=$(echo "$allowed" | tr ',' ' ' | awk -v p="$prime" '{for(i=1;i<=NF;i++){n=split($i,r,"-"); for(c=r[1];c<=(n>1?r[2]:r[1]);c++) if(c!=p) printf "%s%s", (s++?",":""), c}}')
    [ -n "$others" ] || return 0
    while [ -d "/proc/$pid" ]; do
        for task in /proc/"$pid"/task/*; do
            tid=${task##*/}
            if [ "$tid" = "$pid" ]; then taskset -cp "$prime" "$tid" >/dev/null 2>&1
            else taskset -cp "$others" "$tid" >/dev/null 2>&1; fi
        done
        sleep 5
    done
}
if [ "${MP1VR_PIN:-1}" = 1 ] && command -v taskset >/dev/null 2>&1; then
    pin_game </dev/null >/dev/null 2>&1 &
fi

exec "$@"
