"""The data the site shows: only the countries that are open (Türkiye first), from the whole archive in public/data.

- merges places gathered twice under different names (İzmir and its Konak quarter, Ankara and Altındağ) into one
- leaves out every photo listed in data/rejected.json (checked by eye: documents, interiors, people, wrong place)
- writes public/data/live/cities.json, pins.json and places.json; the photos stay in public/data/city/<slug>.json

    python scripts/live.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harvest as h  # noqa: E402

LIVE = {"TR"}
# gathered twice: the town file is folded into the city's
MERGE = {"tr-izmir": "izmir", "tr-konak": "izmir", "tr-ankara": "ankara", "tr-altindag": "ankara"}
REJECTED = h.ROOT / "data" / "rejected.json"   # file titles, with why, kept in the repo so the choice is reviewable


def merge(index: list[dict]) -> list[dict]:
    """Fold the duplicates into the main city file, once; the index loses the duplicate entries."""
    slugs = {c["slug"] for c in index}
    for dup, main in MERGE.items():
        if dup not in slugs or main not in slugs:
            continue
        a, b = h.PUB / "city" / f"{main}.json", h.PUB / "city" / f"{dup}.json"
        photos = json.loads(a.read_text("utf-8"))
        have = {p["title"] for p in photos}
        extra = [p for p in json.loads(b.read_text("utf-8")) if p["title"] not in have] if b.exists() else []
        a.write_text(json.dumps(photos + extra, ensure_ascii=False, separators=(",", ":")), "utf-8")
        if b.exists():
            b.unlink()
        index = [c for c in index if c["slug"] != dup]
        print(f"  {dup} -> {main}: {len(extra)} photos added", flush=True)
    return index


def main() -> None:
    index = merge(json.loads((h.PUB / "cities.json").read_text("utf-8")))
    (h.PUB / "cities.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")), "utf-8")
    h.build_index()   # the whole archive's index, after the merge
    index = json.loads((h.PUB / "cities.json").read_text("utf-8"))
    rejected = set(json.loads(REJECTED.read_text("utf-8"))) if REJECTED.exists() else set()
    cities, pins, places = [], [], {}
    for c in index:
        if c.get("cc") not in LIVE:
            continue
        photos = json.loads((h.PUB / "city" / f"{c['slug']}.json").read_text("utf-8"))
        keep = [p for p in photos if p["title"] not in rejected]
        if len(keep) != len(photos):   # the city file itself loses them, so every view agrees
            (h.PUB / "city" / f"{c['slug']}.json").write_text(json.dumps(keep, ensure_ascii=False, separators=(",", ":")), "utf-8")
        if len(keep) < 2:
            continue
        ci = len(cities)
        cities.append({**c, "n": len(keep), "pins": sum(1 for p in keep if "lat" in p)})
        for pi, p in enumerate(keep):
            if "lat" not in p:
                continue
            pins.append([p["lat"], p["lon"], ci, pi])
            if p.get("place"):
                e = places.setdefault((p["place"], c["slug"]), {"n": p["place"], "c": c["slug"], "lat": p["lat"], "lon": p["lon"], "k": 0})
                e["k"] += 1
    out = h.PUB / "live"
    out.mkdir(exist_ok=True)
    (out / "cities.json").write_text(json.dumps(cities, ensure_ascii=False, separators=(",", ":")), "utf-8")
    (out / "pins.json").write_text(json.dumps({"cities": [c["slug"] for c in cities], "pins": pins}, separators=(",", ":")), "utf-8")
    (out / "places.json").write_text(json.dumps(sorted(places.values(), key=lambda e: -e["k"]), ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"live: {len(cities)} places, {sum(c['n'] for c in cities)} photos, {len(pins)} on the map", flush=True)


if __name__ == "__main__":
    main()
