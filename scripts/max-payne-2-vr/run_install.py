"""Run Max Payne 2 VR's own installer backend (setup-files/tools/release_install.py) without its
Windows GUI, from the package's bundled Python under Proton on the Steam Frame.

Used by mp2vr_install.sh. The package itself is not modified (its integrity check would refuse it):
  - output goes to a log file, because Proton swallows the console;
  - child processes log there too;
  - the package's 900 s limit per asset-generation step becomes 3600 s. Emulated Python is slow and
    the weapon-outline step alone takes about 16 minutes on the Frame.
Paths come from the environment as Windows paths (Z:\... is the Linux root).
"""
import os, sys, runpy, subprocess

pkg, game, logpath = os.environ["MP2VR_PKG"], os.environ["MP2VR_GAME"], os.environ["MP2VR_LOG"]
log = open(logpath, "w", buffering=1, encoding="utf-8")
sys.stdout = sys.stderr = log
_run = subprocess.run

def run(*a, **k):
    k.setdefault("stdout", log)
    k.setdefault("stderr", subprocess.STDOUT)
    if k.get("timeout") == 900:
        k["timeout"] = 3600
    print(">>", a[0] if a else k.get("args"))
    return _run(*a, **k)

subprocess.run = run
sys.argv = ["release_install.py", "install", "--game", game, "--package", pkg]
try:
    runpy.run_path(pkg + r"\setup-files\tools\release_install.py", run_name="__main__")
except SystemExit as e:
    print("EXIT", e.code)
    raise
print("EXIT 0")
