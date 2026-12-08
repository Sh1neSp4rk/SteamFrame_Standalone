#!/bin/bash
# Installs KollegeMostrich's Heretic VR weapons (3D MD3 models for every Heretic weapon, made for QuestZDoom) into
# GZDoomVR and adds it to the Heretic VR entry. Download HereticVRWeapons.pk3.zip from ModDB by hand (the site sits
# behind a browser check): 450,620 bytes, MD5 96cd50210d4bfb054388cdf85fb58b34. Unzip it and copy the pk3 over first:
#   scp HereticVRWeapons.pk3 frame:PCVR/GZDoomVR/
# Undo: set the launch options back without "-file HereticVRWeapons.pk3" and delete the pk3.
Z="$HOME/PCVR/GZDoomVR"
E="python3 $HOME/PCVR/bin/steam_eval.py"
HER=4268466633   # Heretic VR shortcut on the test headset; look yours up with steam_shortcuts.py list
[ -f "$Z/HereticVRWeapons.pk3" ] || { echo "copy HereticVRWeapons.pk3 into $Z first"; exit 1; }
$E "SteamClient.Apps.SetAppLaunchOptions($HER, \"-iwad heretic.wad -file HereticVRWeapons.pk3 +vr_mode 10 +exec frame-heretic.cfg\")" > /dev/null
echo "Heretic VR now loads HereticVRWeapons.pk3"
