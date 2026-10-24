"""Every photo on Wikimedia Commons taken inside a city's area, from every year, with where the camera stood.

Step 1 (geo): Commons' geosearch returns at most 500 files per circle, so the area is covered with circles that split
into four smaller ones wherever a circle comes back full, down to MIN_R metres. Gives title and camera position.
Step 2 (info): date taken, licence, author, size and a thumbnail for each file, 50 at a time.
Only freely licensed photos (public domain, CC0, CC BY, CC BY-SA) with a known year are kept for the site; the rest
stay in the cache. Both steps resume where they stopped.

    python scripts/city_harvest.py istanbul
writes cache/<city>/geo.json and cache/<city>/info.jsonl
"""

from __future__ import annotations

import json
import math
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harvest as h  # noqa: E402

AREAS = {
    # the old city and the Bosporus shores first: the historic peninsula, Galata, Beyoğlu, Beşiktaş, Üsküdar, Kadıköy
    "istanbul": (40.965, 28.905, 41.125, 29.095),
    # the rest of Türkiye: each city's historic centre and what was photographed around it (south, west, north, east)
    "ankara": (39.895, 32.79, 39.965, 32.91),          # Ulus, the citadel, Kızılay, Anıtkabir
    "izmir": (38.395, 27.08, 38.475, 27.18),           # Konak, Kemeraltı, Kadifekale, the Kordon, Alsancak
    "tr-bursa": (40.165, 29.01, 40.205, 29.10),
    "tr-edirne": (41.655, 26.53, 41.70, 26.59),
    "tr-konya": (37.85, 32.46, 37.89, 32.53),
    "tr-trabzon": (40.985, 39.67, 41.02, 39.76),
    "tr-antalya": (36.87, 30.67, 36.90, 30.73),
    "tr-gaziantep": (37.05, 37.35, 37.085, 37.41),
    "tr-sanliurfa": (37.13, 38.76, 37.17, 38.81),
    "tr-mardin": (37.30, 40.70, 37.325, 40.76),
    "tr-diyarbakir": (37.895, 40.21, 37.925, 40.25),
    "tr-canakkale": (40.12, 26.36, 40.17, 26.42),       # the town and Kilitbahir across the strait
    "tr-iznik": (40.415, 29.70, 40.44, 29.735),
    "tr-selcuk": (37.925, 27.33, 37.96, 27.38),        # the town and Ephesus
    "tr-bergama": (39.11, 27.16, 39.135, 27.195),
    "tr-eskisehir": (39.76, 30.50, 39.79, 30.54),
    "tr-kayseri": (38.71, 35.47, 38.735, 35.505),
    "tr-amasya": (40.645, 35.82, 40.66, 35.85),
    "tr-sivas": (39.74, 37.00, 39.76, 37.03),
    "tr-kars": (40.595, 43.08, 40.615, 43.11),
}
NAMES = {"istanbul": "İstanbul", "ankara": "Ankara", "izmir": "İzmir", "tr-bursa": "Bursa", "tr-edirne": "Edirne", "tr-konya": "Konya",
         "tr-trabzon": "Trabzon", "tr-antalya": "Antalya", "tr-gaziantep": "Gaziantep", "tr-sanliurfa": "Şanlıurfa", "tr-mardin": "Mardin",
         "tr-diyarbakir": "Diyarbakır", "tr-canakkale": "Çanakkale", "tr-iznik": "İznik", "tr-selcuk": "Selçuk", "tr-bergama": "Bergama",
         "tr-eskisehir": "Eskişehir", "tr-kayseri": "Kayseri", "tr-amasya": "Amasya", "tr-sivas": "Sivas", "tr-kars": "Kars"}
import world_areas as wa  # noqa: E402   the cities beyond Türkiye, collected ahead of time
AREAS.update(wa.AREAS)
NAMES.update(wa.NAMES)
START_R, MIN_R = 1000, 120
YEAR = re.compile(r"\b(18[3-9]\d|19\d\d|20[0-2]\d)\b")


def circles(south, west, north, east, r):
    """Centres of circles of radius r metres that cover the box (spaced r·√2 apart, so the squares they cover touch)."""
    step = r * math.sqrt(2)
    dlat = step / 111320
    lat = south + dlat / 2
    while lat < north + dlat / 2:
        dlon = step / (111320 * math.cos(math.radians(lat)))
        lon = west + dlon / 2
        while lon < east + dlon / 2:
            yield lat, lon
            lon += dlon
        lat += dlat


def geo(city: str) -> dict:
    out = h.CACHE / city / "geo.json"
    found = json.loads(out.read_text("utf-8")) if out.exists() else {}
    if found.get("_done"):
        return found
    queue = [(lat, lon, START_R) for lat, lon in circles(*AREAS[city], START_R)]
    asked = 0
    while queue:
        lat, lon, r = queue.pop()
        d = h.call(h.COMMONS, action="query", list="geosearch", gscoord=f"{lat}|{lon}", gsradius=str(r), gsnamespace="6", gslimit="500")
        g = d.get("query", {}).get("geosearch", [])
        for x in g:
            found[x["title"]] = [round(x["lat"], 6), round(x["lon"], 6)]
        if len(g) >= 500 and r > MIN_R:
            # full: four smaller circles covering this one's square
            q = r / 2 / 111320
            for a in (-1, 1):
                for b in (-1, 1):
                    queue.append((lat + a * q, lon + b * q / math.cos(math.radians(lat)), r / 2 * 1.42))
        asked += 1
        if asked % 50 == 0:
            out.write_text(json.dumps(found, ensure_ascii=False), "utf-8")
            print(f"  geo: {asked} circles asked, {len(queue)} waiting, {len(found)} files", flush=True)
    found["_done"] = True
    out.write_text(json.dumps(found, ensure_ascii=False), "utf-8")
    print(f"  geo: {len(found) - 1} files", flush=True)
    return found


def info(city: str, found: dict, out: Path | None = None) -> None:
    out = out or h.CACHE / city / "info.jsonl"
    have = set()
    if out.exists():
        for line in out.read_text("utf-8").splitlines():
            have.add(json.loads(line)["title"])
    titles = [t for t in found if t != "_done" and t not in have]
    print(f"  info: {len(titles)} files to describe", flush=True)

    def batch(ts):
        d = h.call(h.COMMONS, action="query", titles="|".join(ts), prop="imageinfo", iiprop="url|size|mime|extmetadata",
                   iiurlwidth="960", iiextmetadatafilter="DateTimeOriginal|DateTime|LicenseShortName|Artist|ObjectName|ImageDescription|Categories")
        rows = []
        for p in d.get("query", {}).get("pages", {}).values():
            ii = (p.get("imageinfo") or [{}])[0]
            m = ii.get("extmetadata") if isinstance(ii.get("extmetadata"), dict) else {}
            get = lambda k: h.strip_html((m.get(k) or {}).get("value", "")) if isinstance(m.get(k), dict) else ""
            date = get("DateTimeOriginal")
            y = YEAR.search(date) or YEAR.search(p["title"])
            rows.append({"title": p["title"], "lat": found[p["title"]][0], "lon": found[p["title"]][1],
                         "y": int(y.group(1)) if y else None, "date": date[:20], "lic": get("LicenseShortName"),
                         "by": get("Artist")[:90], "name": get("ObjectName")[:120], "desc": get("ImageDescription")[:240],
                         "cats": get("Categories")[:400], "mime": ii.get("mime", ""), "w": ii.get("width", 0), "h": ii.get("height", 0),
                         "th": (ii.get("thumburl") or "").split("?")[0], "src": ii.get("descriptionurl", "")})
        return rows

    chunks = [titles[i:i + 50] for i in range(0, len(titles), 50)]
    done = 0
    with ThreadPoolExecutor(3) as pool, out.open("a", encoding="utf-8") as f:
        for rows in pool.map(batch, chunks):
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
            done += 1
            if done % 40 == 0:
                f.flush()
                print(f"  info: {done * 50} / {len(titles)}", flush=True)
    print("  info: done", flush=True)


if __name__ == "__main__":
    city = sys.argv[1]
    (h.CACHE / city).mkdir(parents=True, exist_ok=True)
    info(city, geo(city))
