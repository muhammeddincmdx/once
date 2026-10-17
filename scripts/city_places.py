"""A city's landmarks, each with every photo that shows it, from any year and any angle.

Wikimedia Commons already files photos by what they show: "Category:Galata Bridge" holds the bridge seen from
Eminönü, from Karaköy, from the tower, in 1880 and in 2020. So a landmark here is a Wikidata item inside the city's
area with a Commons category (P373); its photos are that category's files and those of its subcategories (two
levels), leaving out the subcategories that are not views of it ("Views from …", interiors, people, events, maps,
art). Only the largest categories are taken, and only landmarks seen in at least MIN_PERIODS periods are kept.
Each photo then passes the same checks as the city's spots (free licence, known year, CLIP: a view of a place).

    python scripts/city_places.py istanbul
writes public/data/t/<city>/places.json and public/data/t/<city>/p/<id>.json
"""

from __future__ import annotations

import json
import re
import sys
import urllib.parse
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harvest as h  # noqa: E402
import city_harvest as ch  # noqa: E402
import city_build as cb  # noqa: E402

TOP = 450             # the largest landmark categories in the area
MIN_FILES = 12
MAX_FILES = 2500      # per landmark, before checks
PER_PERIOD = 10       # newer photos kept per landmark and period; older ones all kept
MIN_PERIODS = 2
SKIP_SUB = re.compile(r"\b(views? from|panoramas? from|seen from|interiors?|inside|iç|people|events?|exhibit|collection|maps?|plans?|"
                      r"drawings?|paintings?|engravings?|prints?|postcards? of people|details?|mosaics?|tiles?|ceilings?|"
                      r"tombs? of|graves?|sarcophag|artefacts?|objects?|logos?|videos?|audio|documents?|templates?)\b", re.I)
SPARQL = """SELECT ?item ?cat ?loc ?type ?tr ?en WHERE {
  SERVICE wikibase:box { ?item wdt:P625 ?loc .
    bd:serviceParam wikibase:cornerSouthWest "Point(%(w)s %(s)s)"^^geo:wktLiteral .
    bd:serviceParam wikibase:cornerNorthEast "Point(%(e)s %(n)s)"^^geo:wktLiteral . }
  ?item wdt:P373 ?cat .
  OPTIONAL { ?item wdt:P31 ?type }
  OPTIONAL { ?item rdfs:label ?tr FILTER(lang(?tr) = "tr") }
  OPTIONAL { ?item rdfs:label ?en FILTER(lang(?en) = "en") }
}"""
# districts, quarters, neighbourhoods and the city itself are areas, not landmarks
NOT_A_LANDMARK = h.NOT_LANDMARK | {
    "Q123705", "Q2983893", "Q17051044", "Q3957", "Q1147395", "Q2460358", "Q702492", "Q1907114", "Q13410441",   # areas: quarters, mahalles, districts
    "Q18340550", "Q4167836", "Q13406463",                                                                # timelines, categories, lists
    "Q1763828", "Q1154710", "Q483110", "Q641226", "Q974968", "Q2416723",                                  # sports venues, theme parks (events, miniatures)
    "Q3918", "Q875538", "Q902104", "Q3914", "Q9826", "Q372690", "Q43229", "Q4830453",                     # institutions rather than buildings
    "Q11315", "Q213441", "Q11707", "Q953806", "Q2175765", "Q928830", "Q22808403", "Q22808404", "Q1147171", "Q11606300",  # malls, shops, stops
    "Q173387", "Q135476985", "Q6034438", "Q28016054",                                                     # single graves and stones
    "Q406", "Q534799", "Q484652", "Q245065", "Q596850",                                                   # the city itself; organisations
}


def landmarks(city: str) -> list[dict]:
    s, w, n, e = ch.AREAS[city]
    url = "https://query.wikidata.org/sparql?" + urllib.parse.urlencode({"query": SPARQL % {"s": s, "w": w, "n": n, "e": e}, "format": "json"})
    rows = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=h.UA), timeout=180).read())["results"]["bindings"]
    out, types = {}, defaultdict(set)
    for b in rows:
        qid = b["item"]["value"].rsplit("/", 1)[1]
        if "type" in b:
            types[qid].add(b["type"]["value"].rsplit("/", 1)[1])
        lon, lat = map(float, re.findall(r"-?[\d.]+", b["loc"]["value"])[:2])
        out.setdefault(qid, {"id": qid, "cat": b["cat"]["value"], "lat": lat, "lon": lon,
                             "tr": (b.get("tr") or {}).get("value"), "en": (b.get("en") or {}).get("value")})
    out = {q: x for q, x in out.items() if not types[q] & NOT_A_LANDMARK}
    print(f"  {len(out)} landmarks with a Commons category", flush=True)
    # the largest categories first
    items = list(out.values())
    for i in range(0, len(items), 50):
        d = h.call(h.COMMONS, action="query", prop="categoryinfo", titles="|".join("Category:" + x["cat"] for x in items[i:i + 50]))
        size = {p["title"][9:]: (p.get("categoryinfo") or {}) for p in d.get("query", {}).get("pages", {}).values()}
        for x in items[i:i + 50]:
            ci = size.get(x["cat"], {})
            x["size"] = ci.get("files", 0) + 30 * ci.get("subcats", 0)
    return [x for x in sorted(items, key=lambda x: -x["size"]) if x["size"] >= MIN_FILES][:TOP]


def files_of(cat: str) -> list[str]:
    """Files of a category and of its subcategories two levels down, minus the ones that are not views of it."""
    seen, files, todo = {cat}, [], [(cat, 0)]
    while todo and len(files) < MAX_FILES:
        c, depth = todo.pop(0)
        cont = {}
        while True:
            d = h.call(h.COMMONS, action="query", list="categorymembers", cmtitle="Category:" + c, cmtype="file|subcat", cmlimit="500", **cont)
            for m in d.get("query", {}).get("categorymembers", []):
                if m["ns"] == 6:
                    files.append(m["title"])
                elif m["ns"] == 14 and depth < 2:
                    sub = m["title"][9:]
                    if sub not in seen and not SKIP_SUB.search(sub):
                        seen.add(sub)
                        todo.append((sub, depth + 1))
            cont = d.get("continue", {})
            if not cont or len(files) >= MAX_FILES:
                break
    return list(dict.fromkeys(files))[:MAX_FILES]


def main(city: str) -> None:
    base = h.CACHE / city
    lms_file = base / "landmarks.json"
    if lms_file.exists():
        lms = json.loads(lms_file.read_text("utf-8"))
    else:
        lms = landmarks(city)
        with ThreadPoolExecutor(3) as pool:
            for x, fs in zip(lms, pool.map(lambda x: files_of(x["cat"]), lms)):
                x["files"] = fs
        lms_file.write_text(json.dumps(lms, ensure_ascii=False), "utf-8")
    print(f"  {len(lms)} landmarks, {sum(len(x['files']) for x in lms)} files", flush=True)

    # describe the files the city harvest has not seen (photos without a camera position, old scans)
    info = {}
    for line in (base / "info.jsonl").read_text("utf-8").splitlines():
        r = json.loads(line)
        info[r["title"]] = r
    missing = {f: [None, None] for x in lms for f in x["files"] if f not in info}
    extra = base / "info_places.jsonl"   # kept apart: these have no camera position
    if missing:
        ch.info(city, missing, extra)    # resumes: skips what the file already holds
    if extra.exists():
        for line in extra.read_text("utf-8").splitlines():
            r = json.loads(line)
            info.setdefault(r["title"], r)

    if "--collect" in sys.argv:   # only the slow part that needs no GPU
        return

    # the same checks as the spots: licence, year, size, words; then CLIP
    rows_by = {}
    for x in lms:
        rows = []
        for t in x["files"]:
            r = info.get(t)
            if not r:
                continue
            y = r.get("y")
            if not y or y < 1850 or y > 2026 or not h.FREE.match(r.get("lic", "")) or r.get("mime") not in ("image/jpeg", "image/png") or not r.get("th"):
                continue
            if min(r.get("w", 0), r.get("h", 0)) < 500:
                continue
            text = " ".join([t, r.get("name", ""), r.get("desc", "")[:200], r.get("cats", "")[:300]])
            if h.INTERIOR.search(text) or cb.NOT_PLACE_WORDS.search(text) or cb.DRAWN.search(text):
                continue
            rows.append({"title": t, "y": y, "th": r["th"], "lic": r["lic"], "by": r.get("by") or "Unknown", "src": r["src"],
                         "name": r.get("name") or t[5:].rsplit(".", 1)[0], "w": r["w"], "h": r["h"],
                         **({"lat": r["lat"], "lon": r["lon"]} if r.get("lat") else {})})
        # all old photos; of each newer period the largest few
        by = defaultdict(list)
        for r in rows:
            by[cb.period(r["y"])].append(r)
        keep = []
        for p, group in by.items():
            keep += group if group[0]["y"] < cb.RECENT else sorted(group, key=lambda r: -(r["w"] * r["h"]))[:PER_PERIOD]
        rows_by[x["id"]] = keep
    known = cb.look(city, [r for rs in rows_by.values() for r in rs])
    out = h.PUB / "t" / city / "p"
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.json"):     # landmarks of an earlier build
        old.unlink()
    index = []
    for x in lms:
        if x["id"] in NOT_A_LANDMARK:   # also when the list was gathered before an item was ruled out
            continue
        rows = [r for r in rows_by[x["id"]] if r["title"] in known and cb.worth(r, known)]
        if len({cb.period(r["y"]) for r in rows}) < MIN_PERIODS or len(rows) < 4:
            continue
        rows.sort(key=lambda r: r["y"])
        (out / f"{x['id']}.json").write_text(json.dumps([{k: r[k] for k in ("y", "th", "by", "lic", "src", "name", "lat", "lon") if k in r} for r in rows],
                                                       ensure_ascii=False, separators=(",", ":")), "utf-8")
        hero = next((r for r in rows if r["y"] < 1930 and r["w"] > r["h"]), rows[0])
        index.append({"id": x["id"], "tr": x["tr"] or x["en"] or x["cat"], "en": x["en"] or x["tr"] or x["cat"], "lat": round(x["lat"], 6),
                      "lon": round(x["lon"], 6), "n": len(rows), "from": rows[0]["y"], "to": rows[-1]["y"], "hero": hero["th"]})
    index.sort(key=lambda x: -x["n"])
    # a spot whose photos are filed under a landmark takes the landmark's name: the photo shows it, wherever it was taken
    of = defaultdict(list)
    for x in lms:
        if x["id"] in NOT_A_LANDMARK:
            continue
        for r in rows_by[x["id"]]:
            of[r["src"]].append(x)
    for tile in (h.PUB / "t" / city).glob("*_*.json"):
        spots = json.loads(tile.read_text("utf-8"))
        for sp in spots:
            hits = [x for v in sp["views"] for p in v for x in of.get(p["src"], [])]
            if hits:
                best = max(hits, key=lambda x: (sum(1 for y in hits if y is x), -x["size"]))
                sp["name"] = {"tr": best["tr"] or best["en"] or best["cat"], "en": best["en"] or best["tr"] or best["cat"]}
        tile.write_text(json.dumps(spots, ensure_ascii=False, separators=(",", ":")), "utf-8")
    (h.PUB / "t" / city / "places.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"  {city}: {len(index)} landmarks, {sum(x['n'] for x in index)} photos", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
