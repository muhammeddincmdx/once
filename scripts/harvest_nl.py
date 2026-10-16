"""Old street photographs of every town and village in the Netherlands, from the Cultural Heritage Agency (RCE).

The RCE photographed the country's listed buildings street by street from the 1890s on; nearly half a million of
those photos are on Wikimedia Commons under CC BY-SA 4.0. This keeps the ones taken before 1970, of the outside of
buildings, and places each on the map: by the file's own coordinates, else by its address through PDOK, the Dutch
government's free address service.

Resumable: every step writes to cache/, so a run can stop at any point and the next one carries on.

    python scripts/harvest_nl.py            # all steps, as far as time allows
"""

from __future__ import annotations

import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harvest as h  # noqa: E402  (call, slug, strip_html, clean_name, PEOPLE, INTERIOR, FREE)

CACHE = h.CACHE / "nl"
TITLES = CACHE / "titles.json"
META = CACHE / "meta.jsonl"
GEO = CACHE / "geo.json"
CATEGORY = "Category:Images from the Rijksdienst voor het Cultureel Erfgoed"
PDOK = "https://api.pdok.nl/bzk/locatieserver/search/v3_1/free?"
BEFORE = 1970
MIN_FILES = 3   # a village with fewer old photos than this gets no page of its own yet

# survey photos of details, drawings and furnishings: not a view of the street
NOT_STREET = re.compile(r"interieur|detail|ontwerp|tekening|plattegrond|doorsnede|kaart|gevelsteen|schilderij|orgel|preekstoel|"
                        r"glas.in.lood|bouwtekening|plafond|\btrap|schouw|\bkast|meubel|grafsteen|grafmonument|\bwapen|luidklok|"
                        r"uurwerk|\bbeeld|ornament|sluitsteen|kapiteel|\bdeur\b|venster|\braam\b|\bbalk|gewelf|kansel|altaar|koorbank|"
                        r"lambrisering|tegel|\bhaard|zolder|kelder|\bkap\b|maquette|reproductie|kerkbank|bank\b|\bvloer|wandschildering|"
                        r"epitaaf|zerk|herenbank|doopvont|kroonluchter|sacristie|consistorie|stucwerk|beschildering|inventaris|verbouwing|"
                        r"opmeting|situatie|gevelaanzicht|prent|gravure|litho", re.I)
YEAR_CAT = re.compile(r"^(1[89]\d\d) in (.+)$")
ADDRESS_CAT = re.compile(r"^(.+? \d+[a-zA-Z]?(?:-\d+)?), (.+)$")


def titles() -> list[str]:
    """Every file in the RCE category (about half a million), listed once and cached."""
    if TITLES.exists():
        return json.loads(TITLES.read_text("utf-8"))
    out, cont = [], {}
    while True:
        d = h.call(h.COMMONS, action="query", list="categorymembers", cmtitle=CATEGORY, cmtype="file", cmlimit="500", **cont)
        out += [m["title"] for m in d.get("query", {}).get("categorymembers", [])]
        if len(out) % 25000 < 500:
            print(f"  listed {len(out)}", flush=True)
        if "continue" not in d:
            break
        cont = d["continue"]
    CACHE.mkdir(parents=True, exist_ok=True)
    TITLES.write_text(json.dumps(out, ensure_ascii=False), "utf-8")
    return out


def nice(s: str) -> str:
    """'exterieur naar het oosten (opmerking: Fotonummer 9853)' -> 'Exterieur naar het oosten'"""
    s = re.sub(r"\s*\((opmerking|fotonummer|negatief)[^)]*\)", "", h.clean_name(s), flags=re.I).strip(" ,.")
    return s[:1].upper() + s[1:]


def town_from_title(t: str) -> str:
    m = re.search(r" - ([^-]+?) - \d{5,} - RCE\.\w+$", t)
    return m.group(1).strip() if m else ""


def describe(batch: list[str]) -> list[dict]:
    d = h.call(h.COMMONS, action="query", titles="|".join(batch), prop="imageinfo|coordinates|categories", clshow="!hidden",
               cllimit="max", coprimary="all", iiprop="url|size|extmetadata", iiurlwidth="960",
               iiextmetadatafilter="LicenseShortName|Artist|DateTimeOriginal|ImageDescription|ObjectName")
    out = []
    for p in d.get("query", {}).get("pages", {}).values():
        info = (p.get("imageinfo") or [{}])[0]
        m = info.get("extmetadata", {}) if isinstance(info.get("extmetadata"), dict) else {}
        get = lambda k: h.strip_html((m.get(k) or {}).get("value", "") if isinstance(m.get(k), dict) else "")
        cats = [c["title"][9:] for c in p.get("categories", [])]
        rec = {"title": p.get("title", "")}
        year, town = None, ""
        y = re.search(r"\b(1[89]\d\d|20[0-2]\d)\b", get("DateTimeOriginal"))
        if y:
            year = int(y.group(1))
        for c in cats:
            ym = YEAR_CAT.match(c)
            if ym:
                year = year or int(ym.group(1))
                town = ym.group(2)
        town = town or town_from_title(rec["title"])
        desc, name = get("ImageDescription"), get("ObjectName")
        lic = get("LicenseShortName")
        text = {"title": rec["title"], "name": name, "desc": desc, "cats": cats}
        if not info.get("thumburl") or not year or year >= BEFORE or not h.FREE.match(lic) or not town \
                or h.indoors(text) or h.PEOPLE.search(rec["title"] + " " + desc[:300]):
            rec["skip"] = 1
            out.append(rec)
            continue
        address = next((c for c in cats if ADDRESS_CAT.match(c) and not YEAR_CAT.match(c)), "")
        rec.update({
            "town": town, "y": year, "dec": f"{str(year)[:3]}0s", "th": info["thumburl"].split("?")[0],
            "w": info.get("thumbwidth"), "h": info.get("thumbheight"), "lic": lic,
            "by": re.sub(r"^(.+?)$", r"", get("Artist"))[:80] or "RCE",
            "name": nice(desc.split(":", 1)[-1].strip() if desc else name) or nice(name),
            "desc": desc[:200], "src": info.get("descriptionurl"), "address": address,
        })
        co = (p.get("coordinates") or [None])[0]
        if co:
            rec["lat"], rec["lon"], rec["pin"] = round(co["lat"], 6), round(co["lon"], 6), "photo"
        out.append(rec)
    return out


def read_meta() -> dict[str, dict]:
    done = {}
    if META.exists():
        for line in META.read_text("utf-8").splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue   # a line cut short when a run was stopped: that file is simply asked again
            done[r["title"]] = r
    return done


def collect(budget_s: float) -> None:
    """Metadata for the files not seen yet, fifty at a time, until the time budget runs out."""
    all_titles = titles()
    done = read_meta()
    todo = [t for t in all_titles if t not in done]
    # the title alone rules out most details, drawings and interiors: no need to ask Commons about those
    skipped = [t for t in todo if NOT_STREET.search(t)]
    todo = [t for t in todo if not NOT_STREET.search(t)]
    start = time.time()
    with META.open("a", encoding="utf-8") as f:
        for t in skipped:
            f.write(json.dumps({"title": t, "skip": 1}, ensure_ascii=False) + "\n")
        print(f"  {len(skipped)} skipped by title, {len(todo)} to describe", flush=True)
        # four batches in flight at a time: one at a time would take a day for the whole country
        from concurrent.futures import ThreadPoolExecutor
        batches = [todo[i:i + 50] for i in range(0, len(todo), 50)]
        with ThreadPoolExecutor(4) as pool:
            for k in range(0, len(batches), 40):
                for recs in pool.map(describe, batches[k:k + 40]):
                    for r in recs:
                        f.write(json.dumps(r, ensure_ascii=False) + "\n")
                f.flush()
                print(f"  described {min((k + 40) * 50, len(todo))} / {len(todo)}", flush=True)
                if time.time() - start > budget_s:
                    print("  time is up for this run", flush=True)
                    return


def geocode(budget_s: float) -> None:
    """Addresses without coordinates, through PDOK (free, no key). Cached, so each address is asked once."""
    geo = json.loads(GEO.read_text("utf-8")) if GEO.exists() else {}
    need = sorted({r["address"] for r in read_meta().values() if not r.get("skip") and "lat" not in r and r.get("address")} - set(geo))
    print(f"  {len(need)} addresses to place", flush=True)
    start = time.time()

    def place(a: str):
        try:
            url = PDOK + urllib.parse.urlencode({"q": a, "rows": 1, "fq": "type:adres", "fl": "weergavenaam,centroide_ll,score"})
            doc = (json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=h.UA), timeout=20).read())["response"]["docs"] or [None])[0]
            pt = re.findall(r"-?[\d.]+", doc["centroide_ll"]) if doc and doc.get("score", 0) >= 8 else None
            return a, ([round(float(pt[1]), 6), round(float(pt[0]), 6)] if pt else None)
        except Exception:
            return a, "retry"

    # four at a time, like the descriptions; PDOK is a public service built for this kind of use
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(4) as pool:
        for k in range(0, len(need), 400):
            for a, pt in pool.map(place, need[k:k + 400]):
                if pt != "retry":
                    geo[a] = pt
            GEO.write_text(json.dumps(geo, ensure_ascii=False), "utf-8")
            print(f"  placed {min(k + 400, len(need))} / {len(need)}", flush=True)
            if time.time() - start > budget_s:
                break
    GEO.write_text(json.dumps(geo, ensure_ascii=False), "utf-8")


NOT_TOWN = re.compile(r"^(unknown|onbekend|the netherlands|netherlands|nederland)$|\((province|provincie)\)|^limburg \(netherlands\)$|,\s*1[89]\d\d$", re.I)


def town_name(t: str) -> str:
    """'Utrecht (city)' -> 'Utrecht', 'Kampen, Netherlands' -> 'Kampen', 'Ham, Den' -> 'Den Ham'; '' for what is not a town."""
    t = (t or "").strip()
    if not t or NOT_TOWN.search(t):
        return ""
    t = re.sub(r"\s*\((city|stad|town)\)$", "", t, flags=re.I)
    t = re.sub(r",\s*(Netherlands|North Holland|South Holland|Noord-Holland|Zuid-Holland|Gelderland|Zeeland|Utrecht|Friesland|Groningen|"
               r"Drenthe|Overijssel|Flevoland|North Brabant|Noord-Brabant|Limburg)$", "", t, flags=re.I)
    m = re.match(r"^(.+?),\s*(de|den|het|'t|ter|ten)$", t, flags=re.I)
    if m:
        t = f"{m.group(2).capitalize()} {m.group(1)}"
    return t


def build() -> None:
    """One file per town, in the same shape as the cities, plus their entries in cities.json."""
    geo = json.loads(GEO.read_text("utf-8")) if GEO.exists() else {}
    towns: dict[str, list[dict]] = {}
    for r in read_meta().values():
        if r.get("skip"):
            continue
        if "lat" not in r and geo.get(r.get("address")):
            r["lat"], r["lon"] = geo[r["address"]]
            r["pin"] = "address"
        if r.get("address"):
            r["place"] = r["address"].rsplit(",", 1)[0]
        # photography began around 1840: an earlier date is a drawing; and later title rules apply to the cache too
        if (r.get("y") or 0) < 1850 or NOT_STREET.search(r["title"]):
            continue
        name = town_name(r["town"])
        if name:
            towns.setdefault(name, []).append(r)
    # earlier runs may have left files under names that are now cleaned or dropped
    for f in (h.PUB / "city").glob("nl-*.json"):
        f.unlink()
    index = json.loads((h.PUB / "cities.json").read_text("utf-8"))
    index = [c for c in index if c.get("cc") != "NL" or not c.get("nl")]
    added = 0
    for town, photos in towns.items():
        # a pin far from the rest of its town is a street of the same name elsewhere: keep the photo, drop the pin
        pinned = [p for p in photos if "lat" in p]
        if pinned:
            mlat = sorted(p["lat"] for p in pinned)[len(pinned) // 2]
            mlon = sorted(p["lon"] for p in pinned)[len(pinned) // 2]
            for p in pinned:
                if not h.near(p["lat"], p["lon"], mlat, mlon, 15):
                    for k in ("lat", "lon", "pin"):
                        p.pop(k, None)
        if len(photos) < MIN_FILES:
            continue
        photos.sort(key=lambda p: (p["y"], p["title"]))
        out = [{k: p[k] for k in ("title", "th", "w", "h", "dec", "y", "place", "lat", "lon", "pin", "lic", "by", "name", "desc", "src") if k in p}
               for p in photos]
        s = "nl-" + h.slug(town)
        (h.PUB / "city" / f"{s}.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), "utf-8")
        pinned = [p for p in out if "lat" in p]
        lat = sorted(p["lat"] for p in pinned)[len(pinned) // 2] if pinned else None
        lon = sorted(p["lon"] for p in pinned)[len(pinned) // 2] if pinned else None
        if lat is None:
            continue
        decs = sorted({p["dec"] for p in out})
        index.append({"slug": s, "name": town, "cc": "NL", "nl": 1, "group": "NL", "lat": lat, "lon": lon, "n": len(out), "pins": len(pinned),
                      "from": decs[0], "to": decs[-1]})
        added += 1
    (h.PUB / "cities.json").write_text(json.dumps(sorted(index, key=lambda x: -x["n"]), ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"  {added} Dutch towns and villages, {sum(len(v) for v in towns.values())} photos", flush=True)


if __name__ == "__main__":
    budget = float(sys.argv[1]) if len(sys.argv) > 1 else 3 * 3600
    collect(budget)
    geocode(budget / 2)
    build()
    h.build_index()
