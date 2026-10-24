"""A city as places through time: every spot photographed, and what it looked like in each period, from the oldest
photo to today.

From cache/<city>/info.jsonl (city_harvest.py) and the city's checked old photos (public/data/city/<city>.json):
1. Keep photos with a free licence, a known year and a size worth showing; drop by words what is plainly not a
   place (people, events, interiors, food, museum objects, vehicles close up, animals).
2. Cut the map into CELL m squares. In each, keep every photo older than RECENT and at most PER_PERIOD of each later
   period, so a busy square is not 400 photos of 2015.
3. CLIP (open model, local) looks at each kept photo: drops what is not a view of a place (the same descriptions as
   classify.py, plus selfies, food, cars and animals), and gives a likeness used to sort a cell into views, the photos
   that show the same thing; a view seen in several periods is a timeline.
4. Writes public/data/t/<city>/cells.json (every spot: where, how many, the oldest year) for the map, and
   public/data/t/<city>/<tile>.json (the photos of the spots in each ~1.2 km tile) loaded when a spot is opened.

    python scripts/city_build.py istanbul
"""

from __future__ import annotations

import json
import math
import os
import re
import sys
import time
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path

os.environ.setdefault("USE_TF", "0")
os.environ.setdefault("TRANSFORMERS_NO_TF", "1")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import harvest as h  # noqa: E402
import classify as cl  # noqa: E402

CELL = 60            # metres
RECENT = 1990        # older photos are all kept
PER_PERIOD = 3       # newer: at most this many per cell and period
PERIODS = [(1990, 2004), (2005, 2012), (2013, 2018), (2019, 2026)]
TILE_Z = 15          # spots are stored by web-map tile at this zoom (about 1.2 km across in İstanbul)
SAME_VIEW = 0.80     # CLIP likeness above which two photos show the same view, a step to the side or not
NEAR_VIEW = 0.20     # km: photos of one view are taken within this distance of each other

NOT_PLACE_WORDS = re.compile(
    # the plain cases only; CLIP sees the rest. Not "museum" (Hagia Sophia Museum from outside), not "tram" (İstiklal)
    r"\b(selfie|portrait|wedding|bride|concert|festival|protest|demonstration|rally|football|basketball|ceremony|award|"
    r"conference|summit|delegation|speech|interview|actor|actress|singer|politician|minister|"
    r"food|dish|meal|breakfast|kebab|kebap|baklava|coffee|restaurant menu|drink|beer|"
    r"cat|cats|kedi|dog|dogs|köpek|seagull|martı|pigeon|güvercin|insect|butterfly|"
    r"airplane|aircraft|cockpit|exhibit|exhibition|sergi|artefact|artifact|inventory|vase|coin|sarcophagus|lahit|manuscript|"
    r"calligraphy|carpet|close-?up|dome interior|logo|poster|screenshot|document|inscription)\b", re.I)


# drawn or printed, not photographed: the title or the categories say so
DRAWN = re.compile(r"\b(engravings?|etchings?|lithograph\w*|drawings?|paintings?|painted|illustrations?|watercolou?rs?|gravures?|"
                   r"maps?|prints? by|caricatures?|kupferstich|stahlstich|zeichnung|gem[aä]lde)\b", re.I)


def merc(lat: float, lon: float, z: int) -> tuple[int, int]:
    n = 2 ** z
    x = int((lon + 180) / 360 * n)
    y = int((1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * n)
    return x, y


def period(y: int) -> str:
    if y < RECENT:
        return f"{y // 10 * 10}s"
    return next(f"{a}–{b}" for a, b in PERIODS if a <= y <= b)


def candidates(city: str) -> list[dict]:
    rows = []
    for line in (h.CACHE / city / "info.jsonl").read_text("utf-8").splitlines():
        r = json.loads(line)
        y = r.get("y")
        # before 1850 there were hardly any photographs of the city: what is dated so is a drawing or a print
        if not y or y < 1850 or y > 2026 or not h.FREE.match(r.get("lic", "")) or r.get("mime") not in ("image/jpeg", "image/png", "image/tiff"):
            continue
        if min(r.get("w", 0), r.get("h", 0)) < 600 or not r.get("th"):
            continue
        text = " ".join([r["title"], r.get("name", ""), r.get("desc", "")[:200], r.get("cats", "")[:300]])
        if h.INTERIOR.search(text) or NOT_PLACE_WORDS.search(text) or DRAWN.search(text):
            continue
        rows.append({"title": r["title"], "lat": r["lat"], "lon": r["lon"], "y": y, "th": r["th"], "lic": r["lic"],
                     "by": r.get("by") or "Unknown", "src": r["src"], "name": r.get("name") or r["title"][5:].rsplit(".", 1)[0],
                     "w": r["w"], "h": r["h"]})
    # the old photos already checked by eye (with where they were taken from, when found)
    old = h.PUB / "city" / f"{city}.json"
    if old.exists():
        have = {r["title"] for r in rows}
        for p in json.loads(old.read_text("utf-8")):
            if "lat" not in p or p.get("pano") or p["title"] in have:
                continue
            y = p.get("y") or int(str(p["dec"])[:4]) + 5
            rows.append({"title": p["title"], "lat": p["lat"], "lon": p["lon"], "y": y, "th": p["th"], "lic": p["lic"],
                         "by": p["by"], "src": p["src"], "name": p.get("place") or p["name"], "w": p.get("w", 0), "h": p.get("h", 0),
                         "dir": p.get("dir"), "checked": 1, "dec": p.get("dec")})
    return rows


def thin(rows: list[dict]) -> list[dict]:
    """All old photos; of the newer, the largest few per cell and period."""
    cells = defaultdict(list)
    for r in rows:
        dy = CELL / 111320
        dx = CELL / (111320 * math.cos(math.radians(r["lat"])))
        r["cell"] = (int(r["lat"] // dy), int(r["lon"] // dx))
        cells[r["cell"]].append(r)
    out = []
    for c, rs in cells.items():
        by = defaultdict(list)
        for r in rs:
            by[period(r["y"])].append(r)
        for p, group in by.items():
            if group[0]["y"] < RECENT:
                out += group
            else:
                out += sorted(group, key=lambda r: -(r["w"] * r["h"]))[:PER_PERIOD]
    return out


def look(city: str, rows: list[dict]) -> dict:
    """CLIP: is it a place, and its likeness vector (kept to sort cells into views). Cached by title."""
    import numpy as np
    store = h.CACHE / city / "clip.npz"
    known = dict(np.load(store, allow_pickle=True)["d"].item()) if store.exists() else {}
    torch, model, proc, text, dev = cl.load_model()
    extra = ["a selfie", "a plate of food", "a car parked in a street, close up", "a cat or a dog", "a person standing in front of a building",
             "a crowd of people at an event"]
    with torch.no_grad():
        t = proc(text=extra, return_tensors="pt", padding=True).to(dev)
        et = model.get_text_features(**t)
        text = torch.cat([text, et / et.norm(dim=-1, keepdim=True)])
    n_place = len(cl.PLACE)
    todo = [r for r in rows if r["title"] not in known]
    print(f"  look: {len(todo)} photos", flush=True)
    start = time.time()
    with ThreadPoolExecutor(16) as pool:
        for k in range(0, len(todo), 64):
            batch = [(r, img) for r, img in zip(todo[k:k + 64], pool.map(thumb, todo[k:k + 64])) if img is not None]
            if not batch:
                continue
            with torch.no_grad():
                im = model.get_image_features(**proc(images=[img for _, img in batch], return_tensors="pt").to(dev))
                im = im / im.norm(dim=-1, keepdim=True)
                prob = (100 * im @ text.T).softmax(dim=-1).cpu().numpy()
                vec = im.cpu().numpy().astype(np.float16)
            for (r, _), pr, v in zip(batch, prob, vec):
                known[r["title"]] = (float(pr[n_place:].sum()), v)
            if k % 1024 == 0:
                np.savez(store, d=np.array(known, dtype=object))
                print(f"  look: {k + 64} / {len(todo)} ({(k + 64) / max(1, time.time() - start):.1f}/s)", flush=True)
    np.savez(store, d=np.array(known, dtype=object))
    return known


def thumb(r: dict):
    """A small copy to look at: Commons' 330 px thumbnail, or the cropped stereo photo kept with the site."""
    from PIL import Image
    if r["th"].startswith("/"):
        return Image.open(h.PUB.parent / r["th"].lstrip("/")).convert("RGB")
    url = re.sub(r"/(\d+)px-([^/]+)$", r"/330px-\2", r["th"])
    for attempt in range(3):
        try:
            return Image.open(BytesIO(urllib.request.urlopen(urllib.request.Request(url, headers=h.UA), timeout=30).read())).convert("RGB")
        except Exception:
            time.sleep(1 + attempt * 2)
    return None


KEEP_NEW, KEEP_OLD = 0.7, 0.5   # the learned check (keep_model.py): strict where photos are many, kinder to the rare old ones
_keep = _judged = None
# the site names no region outside the official map: a photo whose file name says Kurdistan is left out (user's decision)
NO_NAME = re.compile(r"kurdist|kürdist|kurdyst|kurdes?tan", re.I)


def worth(r: dict, known: dict) -> bool:
    """A view of a place worth showing: not plainly something else to CLIP, and passing the check learned from photos judged by eye."""
    global _keep, _judged
    if _keep is None:
        import keep_model
        _keep = keep_model.Keep()
        f = h.ROOT / "data" / "judged.json"   # looked at by eye: that decision stands
        _judged = json.loads(f.read_text("utf-8")) if f.exists() else {}
    if NO_NAME.search(r["title"]):
        return False
    if r["title"] in _judged:
        return bool(_judged[r["title"]])
    no, vec = known[r["title"]]
    if no == no and no >= cl.DROP_AT:   # (nan for photos looked at only by keep_model)
        return False
    return float(_keep.score([vec])[0]) >= (KEEP_OLD if r["y"] < RECENT else KEEP_NEW)


def views(rs: list[dict], known: dict) -> list[list[dict]]:
    """Group a cell's photos into views: each joins the first view whose photos it resembles closely enough."""
    import numpy as np
    groups: list[tuple[np.ndarray, list[dict]]] = []
    for r in sorted(rs, key=lambda r: r["y"]):
        v = known[r["title"]][1].astype(np.float32)
        j = max(range(len(groups)), key=lambda i: float(groups[i][0] @ v), default=None)
        if j is not None and float(groups[j][0] @ v) >= SAME_VIEW:
            mean, members = groups[j]
            members.append(r)
            m = mean * (len(members) - 1) + v
            groups[j] = (m / np.linalg.norm(m), members)
        else:
            groups.append((v, [r]))
    # the view seen across the most periods first: that is the one that tells how the place changed
    return sorted((g[1] for g in groups), key=lambda g: (-len({period(r["y"]) for r in g}), -len(g)))


def spots(rows: list[dict], known: dict) -> list[list[dict]]:
    """Photos grouped by what they show: each joins the most alike view taken within NEAR_VIEW, if alike enough,
    whichever 60 m square it fell in; oldest first, so a view grows from its oldest photo."""
    import numpy as np
    step = NEAR_VIEW * 1000 / 111320
    grid, groups = defaultdict(list), []
    for r in sorted(rows, key=lambda r: r["y"]):
        v = known[r["title"]][1].astype(np.float32)
        gx, gy = int(r["lat"] // step), int(r["lon"] // (step / math.cos(math.radians(r["lat"]))))
        near = [g for dx in (-1, 0, 1) for dy in (-1, 0, 1) for g in grid[(gx + dx, gy + dy)]
                if haversine(g["lat"], g["lon"], r["lat"], r["lon"]) <= NEAR_VIEW]
        best = max(near, key=lambda g: float(g["mean"] @ v), default=None)
        if best is not None and float(best["mean"] @ v) >= SAME_VIEW:
            best["rows"].append(r)
            m = best["mean"] * (len(best["rows"]) - 1) + v
            best["mean"] = m / np.linalg.norm(m)
        else:
            g = {"mean": v, "rows": [r], "lat": r["lat"], "lon": r["lon"]}
            grid[(gx, gy)].append(g)
            groups.append(g)
    return [g["rows"] for g in groups]


def haversine(a_lat, a_lon, b_lat, b_lon) -> float:
    x = math.radians(b_lon - a_lon) * math.cos(math.radians((a_lat + b_lat) / 2))
    return 6371 * math.hypot(x, math.radians(b_lat - a_lat))


def main(city: str) -> None:
    rows = thin(candidates(city))
    print(f"  {len(rows)} photos after the first cut", flush=True)
    known = look(city, rows)
    rows = [r for r in rows if r["title"] in known and (r.get("checked") or worth(r, known))]
    # what a landmark's page already shows is not repeated as a spot of its own (city_places.py runs first)
    shown = h.CACHE / city / "in_landmarks.json"
    if shown.exists():
        on = set(json.loads(shown.read_text("utf-8")))
        rows = [r for r in rows if r["title"] not in on]
    print(f"  {len(rows)} photos are views of places, not on a landmark's page", flush=True)
    out = h.PUB / "t" / city
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*_*.json"):   # tiles of an earlier build
        old.unlink()
    tiles = defaultdict(list)
    index, ids = [], set()
    for rs in spots(rows, known):
        lat = sorted(r["lat"] for r in rs)[len(rs) // 2]
        lon = sorted(r["lon"] for r in rs)[len(rs) // 2]
        tx, ty = merc(lat, lon, TILE_Z)
        sid = f"{int(lat * 1e5)}_{int(lon * 1e5)}"
        while sid in ids:
            sid = sid.rsplit("_", 1)[0] + "_" + str(int(sid.rsplit("_", 1)[1]) + 1)
        ids.add(sid)
        spot = {"id": sid, "lat": round(lat, 6), "lon": round(lon, 6),
                "views": [[{k: r[k] for k in ("y", "th", "by", "lic", "src", "name", "lat", "lon", "dir") if r.get(k) is not None}
                           for r in sorted(rs, key=lambda r: r["y"])]]}
        tiles[f"{tx}_{ty}"].append(spot)
        index.append([sid, spot["lat"], spot["lon"], len(rs), min(r["y"] for r in rs), len({period(r["y"]) for r in rs}), f"{tx}_{ty}"])
    for t, sp in tiles.items():
        (out / f"{t}.json").write_text(json.dumps(sp, ensure_ascii=False, separators=(",", ":")), "utf-8")
    (out / "cells.json").write_text(json.dumps(index, separators=(",", ":")), "utf-8")
    single = sum(1 for x in index if x[3] == 1)
    print(f"  {city}: {len(index)} spots ({single} with one photo) in {len(tiles)} tiles, {len(rows)} photos", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
