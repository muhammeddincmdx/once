"""Starts the collection of the cities beyond Türkiye again after Windows restarts (run at sign-in by the scheduled
task "Once world collection"; user's decision, 26 Oct 2026).

Does nothing while a build is running or when every city is done. Otherwise it frees the cities a stopped build left
half done (a claim with no "done" line in the log) and starts WORKERS builds that share the list (build_cities.py --claim).

    pythonw scripts/resume_world.py
"""
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import world_areas as wa  # noqa: E402

WORKERS = 3
CLAIMS = ROOT / "cache" / "claims"
LOG = ROOT / "cache" / "resume.log"
PY = Path(sys.executable).with_name("python.exe")   # the builds print to their logs; pythonw would have no console to inherit
NO_WINDOW = 0x08000000 | 0x00000008                 # CREATE_NO_WINDOW | DETACHED_PROCESS


def note(msg):
    with LOG.open("a", encoding="utf-8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M ") + msg + "\n")


def running():
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "(Get-CimInstance Win32_Process -Filter \"Name like 'python%'\").CommandLine"],
                         capture_output=True, text=True, creationflags=0x08000000).stdout
    return "build_cities.py" in out


def main():
    if running():
        note("a build is running: nothing to do")
        return
    log = (ROOT / "cache" / "build_cities.log").read_text("utf-8", errors="replace")
    done = {c for c in wa.CITIES if f"{c}: done" in log}
    left = [c for c in wa.CITIES if c not in done]
    if not left:
        note("every city is done")
        return
    CLAIMS.mkdir(parents=True, exist_ok=True)
    for f in CLAIMS.iterdir():
        if f.name in wa.CITIES and f.name not in done:
            f.unlink()   # a build stopped half way through it: free it
    for i in range(1, WORKERS + 1):
        with (ROOT / "cache" / f"build_worker{i}.log").open("a", encoding="utf-8") as out:
            subprocess.Popen([str(PY), "-X", "utf8", "scripts/build_cities.py", "--claim", *left], cwd=ROOT,
                             stdout=out, stderr=subprocess.STDOUT, creationflags=NO_WINDOW)
        time.sleep(30)   # each reports its whole list first; staggered so they claim different cities
    note(f"started {WORKERS} builds for {len(left)} cities")


if __name__ == "__main__":
    main()
