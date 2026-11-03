"""Builds cities as places through time, one after another, each step resuming where it stopped:

    harvest (city_harvest.py) -> landmarks (city_places.py) -> spots (city_build.py) -> stereo cards -> index

    python scripts/build_cities.py ankara izmir tr-bursa ...     (no names: every city in city_harvest.AREAS)

After each city, public/data/t/index.json lists the cities that have a timeline (name, centre, number of photos), which
is what the site loads. A city that fails is logged and skipped; the next one goes on. Run it as a detached process: a
large city takes an hour or more.

Progress goes to admin.mdworks.dev ("Running jobs"), a bar per city, read from each step's log every 20 seconds. The
token is in cache/progress_token (not in git); its hash is in the admin database's job_tokens table.
"""
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import city_harvest as ch  # noqa: E402

# Started at sign-in without a console (resume_world.py), so every step it starts would open a terminal window of its
# own on Windows; the user saw a pile of them after each restart (29 Oct 2026). The steps write to logs, not a console.
NO_WINDOW = 0x08000000 if os.name == "nt" else 0   # CREATE_NO_WINDOW

LOG = ROOT / "cache" / "build_cities.log"
TOKEN = ROOT / "cache" / "progress_token"
JOB = "once-cities"
# each step's share of a city's bar, and how to read its progress from its log
STEPS = {
    "city_harvest.py": (0, 40, [(r"geo: (\d+) circles asked, (\d+) waiting", lambda a, b: 0.35 * a / max(1, a + b)),
                                (r"info: (\d+) / (\d+)", lambda a, b: 0.35 + 0.65 * min(1, a / max(1, b)))]),
    "city_places.py": (40, 80, [(r"info: (\d+) / (\d+)", lambda a, b: 0.4 * min(1, a / max(1, b))),
                                (r"look: (\d+) / (\d+)", lambda a, b: 0.4 + 0.6 * min(1, a / max(1, b)))]),
    "city_build.py": (80, 99, [(r"look: (\d+) / (\d+)", lambda a, b: min(1, a / max(1, b)))]),
}
STAGE = {"city_harvest.py": "collecting photos", "city_places.py": "landmarks", "city_build.py": "map spots"}


def report(city, stage, pct, detail=""):
    """Tell the admin dashboard; never stops the build when the network or the dashboard is down."""
    if not TOKEN.exists():
        return
    body = json.dumps({"job": JOB, "item": city, "name": ch.NAMES.get(city, city), "stage": stage, "pct": round(pct, 1), "detail": detail}).encode()
    try:
        req = urllib.request.Request("https://admin.mdworks.dev/api/progress", data=body, method="POST",
                                     headers={"Content-Type": "application/json", "X-Progress-Token": TOKEN.read_text().strip(),
                                              "User-Agent": "once-build-cities"})
        urllib.request.urlopen(req, timeout=15).read()
    except Exception:
        pass


def log(msg):
    line = f"{time.strftime('%Y-%m-%d %H:%M')} {msg}"
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def watch(script, city, out, stop):
    """While a step runs: read the newest progress line of its log and report the city's bar."""
    lo, hi, pats = STEPS[script]
    while not stop.wait(20):
        try:
            text = out.read_text("utf-8", errors="replace")[-4000:]
        except OSError:
            continue
        frac, detail = 0.0, ""
        for pat, f in pats:
            hits = re.findall(pat, text)
            if hits:
                a, b = map(int, hits[-1])
                frac, detail = f(a, b), f"{a:,} / {b:,}" if "info" in pat or "look" in pat else f"{a:,} areas searched"
        report(city, STAGE[script], lo + (hi - lo) * frac, detail)


def run(script, city):
    out = ROOT / "cache" / city / f"{script.rsplit('.', 1)[0]}.log"
    out.parent.mkdir(parents=True, exist_ok=True)
    report(city, STAGE[script], STEPS[script][0])
    stop = threading.Event()
    threading.Thread(target=watch, args=(script, city, out, stop), daemon=True).start()
    with out.open("w", encoding="utf-8") as f:
        r = subprocess.run([sys.executable, "-u", f"scripts/{script}", city], cwd=ROOT, stdout=f, stderr=subprocess.STDOUT,
                           creationflags=NO_WINDOW)
    stop.set()
    tail = out.read_text("utf-8", errors="replace").strip().splitlines()[-1:] or [""]
    if r.returncode:
        raise RuntimeError(f"{script} failed: {tail[0]}")
    return tail[0].strip()


def index():
    """The cities with a timeline, for the site: name, centre and how many photos."""
    out = []
    for city, (s, w, n, e) in ch.AREAS.items():
        if city in ch.wa.AREAS and not ch.wa.SHOW_WORLD:   # built, but not on the site until the user says so
            continue
        d = ROOT / "public" / "data" / "t" / city
        if not (d / "places.json").exists() and not (d / "cells.json").exists():
            continue
        places = json.loads((d / "places.json").read_text("utf-8")) if (d / "places.json").exists() else []
        cells = json.loads((d / "cells.json").read_text("utf-8")) if (d / "cells.json").exists() else []
        photos = sum(p["n"] for p in places) + sum(c[3] for c in cells)
        if photos < 20:
            continue
        en = ch.wa.EN.get(city)
        out.append({"slug": city, "name": ch.NAMES.get(city, city), **({"en": en} if en else {}), "lat": round((s + n) / 2, 5), "lon": round((w + e) / 2, 5), "n": photos,
                    "landmarks": len(places)})
    out.sort(key=lambda c: -c["n"])
    (ROOT / "public" / "data" / "t" / "index.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), "utf-8")
    return out


CLAIMS = ROOT / "cache" / "claims"


def claim(city):
    """Several builds can share one list (--claim): each city goes to the first that takes it, and is never built twice."""
    CLAIMS.mkdir(exist_ok=True)
    try:
        os.close(os.open(CLAIMS / city, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
        return True
    except FileExistsError:
        return False


def main(cities, shared=False):
    for city in cities:   # the whole list on the dashboard from the start
        if city in ch.AREAS and not (shared and (CLAIMS / city).exists()):
            report(city, "waiting", 0)
    for city in cities:
        if city not in ch.AREAS:
            log(f"{city}: no area in city_harvest.AREAS, skipped")
            continue
        if shared and not claim(city):
            continue
        start = time.time()
        try:
            log(f"{city}: harvest")
            run("city_harvest.py", city)
            log(f"{city}: landmarks")
            places = run('city_places.py', city)
            log(f"{city}:   {places}")
            log(f"{city}: spots")
            spots = run('city_build.py', city)
            log(f"{city}:   {spots}")
        except Exception as e:   # one city's trouble does not stop the others
            log(f"{city}: FAILED {e}")
            report(city, "failed", 0, str(e)[:180])
            continue
        mins = round((time.time() - start) / 60)
        log(f"{city}: done in {mins} min")
        m = re.search(r"(\d+) landmarks, (\d+) photos", places)
        n = re.search(r"(\d+) spots", spots)
        report(city, "done", 100, ", ".join(x for x in [f"{m.group(1)} landmarks, {m.group(2)} photos" if m else "",
                                                          f"{n.group(1)} map spots" if n else "", f"{mins} min"] if x))
        subprocess.run([sys.executable, "-u", "scripts/stereo.py"], cwd=ROOT, capture_output=True, creationflags=NO_WINDOW)
        log(f"index: {len(index())} cities")
    log("all done")


if __name__ == "__main__":
    # --claim: run this several times over the same list and the builds share the cities between them
    args = [a for a in sys.argv[1:] if a != "--claim"]
    main(args or [c for c in ch.AREAS if c != "istanbul" and c not in ch.wa.AREAS], shared="--claim" in sys.argv)
