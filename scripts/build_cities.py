"""Builds cities as places through time, one after another, each step resuming where it stopped:

    harvest (city_harvest.py) -> landmarks (city_places.py) -> spots (city_build.py) -> stereo cards -> index

    python scripts/build_cities.py ankara izmir tr-bursa ...     (no names: every city in city_harvest.AREAS)

After each city, public/data/t/index.json lists the cities that have a timeline (name, centre, number of photos), which
is what the site loads. A city that fails is logged and skipped; the next one goes on. Run it as a detached process: a
large city takes an hour or more.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import city_harvest as ch  # noqa: E402

LOG = ROOT / "cache" / "build_cities.log"


def log(msg):
    line = f"{time.strftime('%Y-%m-%d %H:%M')} {msg}"
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def run(script, city):
    out = ROOT / "cache" / city / f"{script.rsplit('.', 1)[0]}.log"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        r = subprocess.run([sys.executable, "-u", f"scripts/{script}", city], cwd=ROOT, stdout=f, stderr=subprocess.STDOUT)
    tail = out.read_text("utf-8", errors="replace").strip().splitlines()[-1:] or [""]
    if r.returncode:
        raise RuntimeError(f"{script} failed: {tail[0]}")
    return tail[0].strip()


def index():
    """The cities with a timeline, for the site: name, centre and how many photos."""
    out = []
    for city, (s, w, n, e) in ch.AREAS.items():
        d = ROOT / "public" / "data" / "t" / city
        if not (d / "places.json").exists() and not (d / "cells.json").exists():
            continue
        places = json.loads((d / "places.json").read_text("utf-8")) if (d / "places.json").exists() else []
        cells = json.loads((d / "cells.json").read_text("utf-8")) if (d / "cells.json").exists() else []
        photos = sum(p["n"] for p in places) + sum(c[3] for c in cells)
        if photos < 20:
            continue
        out.append({"slug": city, "name": ch.NAMES.get(city, city), "lat": round((s + n) / 2, 5), "lon": round((w + e) / 2, 5), "n": photos,
                    "landmarks": len(places)})
    out.sort(key=lambda c: -c["n"])
    (ROOT / "public" / "data" / "t" / "index.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), "utf-8")
    return out


def main(cities):
    for city in cities:
        if city not in ch.AREAS:
            log(f"{city}: no area in city_harvest.AREAS, skipped")
            continue
        start = time.time()
        try:
            log(f"{city}: harvest")
            run("city_harvest.py", city)
            log(f"{city}: landmarks")
            log(f"{city}:   {run('city_places.py', city)}")
            log(f"{city}: spots")
            log(f"{city}:   {run('city_build.py', city)}")
        except Exception as e:   # one city's trouble does not stop the others
            log(f"{city}: FAILED {e}")
            continue
        log(f"{city}: done in {round((time.time() - start) / 60)} min")
        subprocess.run([sys.executable, "-u", "scripts/stereo.py"], cwd=ROOT, capture_output=True)
        log(f"index: {len(index())} cities")
    log("all done")


if __name__ == "__main__":
    main(sys.argv[1:] or [c for c in ch.AREAS if c != "istanbul"])
