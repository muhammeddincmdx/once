"""Old photographs of Türkiye's towns, gathered from every free source there is.

Free, old photos of ordinary Turkish towns are rare online; this collects what exists:
- each town's own Commons category, looking only into its historical sub-categories (years before 1970, "history",
  "old photographs", postcards), not the thousands of recent photos;
- Ottoman-era photographers and albums (Sébah & Joaillier, Abdullah Frères, Gallica albums), matched to towns by
  the names of their time (Smyrne → İzmir, Brousse → Bursa, Angora → Ankara...);
- Europeana, the catalogue of Europe's museums and archives, open licences only, real photographs only.
Every photo keeps its licence, author and source. Resumable through cache/tr/.

    python scripts/harvest_tr.py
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
import harvest as h  # noqa: E402

CACHE = h.CACHE / "tr"
PLACES = h.CACHE / "tr_places.json"
DONE = CACHE / "done.json"
EUROPEANA = "https://api.europeana.eu/record/v2/search.json?"
MIN_FILES = 2

NOT_A_TOWN = re.compile(r"province|archeparchy|eparchy|diocese|vicariate|apostolic|middle east|^turkey$|metropolitan municipality|"
                        r"exarchate|patriarchate|electoral|region", re.I)
OLD_SUB = re.compile(r"\b(1[89]\d0s|1[89]\d\d|history|historical|old photographs|old maps|postcards?|kartpostal|ottoman|"
                     r"osmanl|black and white photographs|photochrom|eski|tarihi)\b", re.I)
NEW_SUB = re.compile(r"\b(19[7-9]\d|20[0-2]\d)\b")
# names a town carried in old captions
ALIASES = {
    "İzmir": r"izmir|smyrn|smirne|smyrne", "Bursa": r"bursa|brous+e|brussa|brousa|prusa", "Ankara": r"ankara|angora|ancyra",
    "Edirne": r"edirne|andrinople|adrianople|adrianopel", "Trabzon": r"trabzon|tr[ée]bizond|trapezunt|trebisonda",
    "Konya": r"konya|konia|iconium", "Kayseri": r"kayseri|c[ée]sar[ée]e|caesarea", "Erzurum": r"erzurum|erzeroum|erzerum",
    "Diyarbakır": r"diyarbak|diarbekir|diarbekr", "Sivas": r"sivas|sebaste", "Antakya": r"antakya|antioch|antioche",
    "Gaziantep": r"gaziantep|aintab|ayntab", "Şanlıurfa": r"urfa|edessa|[ée]desse", "Çanakkale": r"çanakkale|canakkale|dardanel",
    "İzmit": r"izmit|nicomedia|ismid", "İznik": r"iznik|nic(a|é)e|nicaea", "Bergama": r"bergama|pergam", "Mardin": r"mardin",
    "Gelibolu": r"gelibolu|gallipoli", "Amasya": r"amasya|amasia", "Tarsus": r"tarsus", "Mersin": r"mersin|mersina",
    "Adana": r"adana", "Samsun": r"samsun|samsoun", "Sinop": r"sinop|sinope", "Antalya": r"antalya|adalia|attalia",
}
FREE_RIGHTS = re.compile(r"publicdomain|/by/|/by-sa/|/zero/|mark/1\.0|NoC-US|InC-EDU", re.I)
# a Europeana title must say it is in Türkiye, or use the town's old name: "Bursa" alone is also Croatian for exchange
TR_CONTEXT = re.compile(r"turkey|türkiye|turkiye|turquie|türkei|turchia|turqu[ií]a|ottoman|osman|anatoli|asia minor|asie mineure|kleinasien|"
                        r"constantinople|levant", re.I)
# portraits of public figures are about the person, not the place
TR_PEOPLE = re.compile(r"mustafa kemal|atatürk|ataturk|inönü|inonu|latife|celal bayar|menderes|sultan \w+ (ii|iii|iv|v|vi)", re.I)
SPECIMEN = re.compile(r"natural history|naturalis|herbari|botanic|museum für naturkunde|zoolog", re.I)


# places whose names are also people, titles or seas: their Commons categories are about those, not the town
NOT_TOWN_NAMES = {"Atatürk", "Mustafa Kemal", "Yıldız", "Efendi", "Hisar", "Ilıca", "Marmara", "Menderes", "İstiklal", "Cumhuriyet",
                  "Pınar", "Kemer", "Bahçe", "Orta", "Ata", "Sur", "Of", "Çan", "Mut", "Side", "Gazi", "Zafer", "Fatih"}


def places() -> list[dict]:
    out, seen = [], set()
    for p in json.loads(PLACES.read_text("utf-8")):
        cat = p.get("cat")
        if not cat or cat in seen or p["name"] in NOT_TOWN_NAMES or NOT_A_TOWN.search(cat) or NOT_A_TOWN.search(p["name"]) or p["name"] in ("İstanbul",):
            continue
        lon, lat = map(float, re.findall(r"-?[\d.]+", p["coord"])[:2])
        if not (35.5 < lat < 42.5 and 25.5 < lon < 45):
            continue
        # Istanbul's quarters (Fatih, Balat, Kadıköy...) belong to Istanbul, which has its own page
        if h.near(lat, lon, 41.01, 28.98, 35):
            continue
        seen.add(cat)
        out.append({"name": p["name"], "cat": cat, "lat": lat, "lon": lon, "pop": p["pop"]})
    return out


def commons_files(cat: str) -> list[dict]:
    """Files of a town's category and of its historical sub-categories, two levels down at most."""
    files: dict[str, dict] = {}
    level, seen = [f"Category:{cat}"], set()
    for depth in range(3):
        nxt = []
        for c in level:
            if c in seen:
                continue
            seen.add(c)
            for f in h.members(c, "file", 500):
                t = f["title"]
                if re.search(r"\.(jpe?g|tiff?|png)$", t, re.I) and not h.NOT_PHOTO.search(t):
                    files.setdefault(t, {"title": t, "pageid": f["pageid"], "dec": ""})
            for s in h.members(c, "subcat", 300):
                name = s["title"][9:]
                if OLD_SUB.search(name) and not NEW_SUB.search(name) and not h.PEOPLE_CAT.search(name):
                    nxt.append(s["title"])
        level = nxt
    return list(files.values())


def europeana(town: dict) -> list[dict]:
    names = [town["name"]] + ([a for a in ALIASES.get(town["name"], "").split("|") if len(a) > 4 and a.isalpha()][:2])
    out = []
    for n in dict.fromkeys(names):
        q = {"wskey": "api2demo", "query": f'"{n}"', "qf": ["TYPE:IMAGE", "YEAR:[1850 TO 1969]"], "reusability": "open",
             "rows": 100, "profile": "rich"}
        try:
            d = json.loads(urllib.request.urlopen(urllib.request.Request(EUROPEANA + urllib.parse.urlencode(q, doseq=True), headers=h.UA), timeout=60).read())
        except Exception:
            continue
        for it in d.get("items", []):
            provider = " ".join(it.get("dataProvider", []) + it.get("provider", []))
            title = (it.get("title") or [""])[0]
            rights = (it.get("rights") or [""])[0]
            img = (it.get("edmPreview") or it.get("edmIsShownBy") or [""])[0]   # Europeana's own preview: small and always served
            year = next((int(y) for y in it.get("year", []) if re.fullmatch(r"1[89]\d\d", str(y)) and int(y) < 1970), None)
            # the town must be named in the title, not just somewhere in a long record ("De tuin van sereniteit" for Bolu)
            hit = re.search(ALIASES.get(town["name"], re.escape(town["name"])), title, re.I)
            if not hit or TR_PEOPLE.search(title) or (hit.group(0).lower() == town["name"].lower() and not TR_CONTEXT.search(title)):
                continue
            if not img or not year or SPECIMEN.search(provider) or not FREE_RIGHTS.search(rights) \
                    or re.match(r"^[A-Z][a-z]+ [a-z]+( [A-Z(]|$)", title) or h.PEOPLE.search(title) or h.INTERIOR.search(title):
                continue
            rec = {"title": "europeana:" + it.get("id", ""), "th": img, "dec": f"{str(year)[:3]}0s", "y": year,
                   "lic": "Public domain" if re.search(r"publicdomain|mark|NoC", rights) else ("CC BY-SA" if "by-sa" in rights else "CC BY"),
                   "by": ((it.get("dcCreator") or [""])[0] or provider)[:80], "name": h.clean_name(title), "desc": "",
                   "src": it.get("guid") or f"https://www.europeana.eu/item{it.get('id', '')}"}
            if it.get("edmPlaceLatitude") and it.get("edmPlaceLongitude"):
                try:
                    lat, lon = float(it["edmPlaceLatitude"][0]), float(it["edmPlaceLongitude"][0])
                    if h.near(lat, lon, town["lat"], town["lon"], 25):
                        rec.update({"lat": round(lat, 6), "lon": round(lon, 6), "pin": "photo"})
                except (ValueError, TypeError):
                    pass
            out.append(rec)
        time.sleep(0.3)
    return out


def ottoman_pool() -> list[dict]:
    """Photographers and albums of the Ottoman era, described once; matched to towns afterwards."""
    path = CACHE / "ottoman.json"
    if path.exists():
        return json.loads(path.read_text("utf-8"))
    files: dict[str, dict] = {}
    for cat, depth, dec in h.EXTRA["Istanbul"]["sources"]:
        for f in h.members(f"Category:{cat}", "file", 2000):
            files.setdefault(f["title"], {"title": f["title"], "pageid": f["pageid"], "dec": dec})
    # Paolo Monti photographed Türkiye in 1962 for the BEIC archive (CC BY-SA 4.0); his titles name the town
    for t in h.search('"Paolo Monti" Turchia', 6, 1000) + h.search('"Paolo Monti" "Serie fotografica" 1962', 6, 2000):
        files.setdefault(t, {"title": t, "pageid": 0, "dec": "1960s"})
    for q in ["Smyrne btv1b", "Brousse btv1b", "Anatolie btv1b", "Asie Mineure btv1b", "Trébizonde btv1b", "Angora btv1b", "Andrinople btv1b"]:
        for hit in h.search(q, 14, 30):
            for f in h.members(hit, "file", 600):
                files.setdefault(f["title"], {"title": f["title"], "pageid": f["pageid"], "dec": ""})
    described = [p for p in h.describe([f for f in files.values() if not h.NOT_PHOTO.search(f["title"])]) if p.get("dec") in h.DECADES]
    path.write_text(json.dumps(described, ensure_ascii=False), "utf-8")
    return described


def run(budget_s: float = 6 * 3600) -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    done = json.loads(DONE.read_text("utf-8")) if DONE.exists() else {}
    pool = ottoman_pool()
    by_slug: dict[str, str] = {}
    print(f"  {len(pool)} Ottoman-era photos to match", flush=True)
    start = time.time()
    for town in places():
        if town["cat"] in done:
            continue
        raw = commons_files(town["cat"])
        photos = [p for p in h.describe(raw) if p.get("dec") in h.DECADES] if raw else []
        photos = [p for p in h.without_people(photos) if not TR_PEOPLE.search(p["title"] + " " + p.get("name", ""))]
        # the old photographers' captions are matched by the town's name as a whole word, and only names long enough
        # not to be ordinary words ("Of", "Orta", "Sur", "Hisar") unless the town has known old names
        if town["name"] in ALIASES or len(town["name"]) >= 6:
            names = re.compile(r"(?<![\w])(?:" + ALIASES.get(town["name"], re.escape(town["name"])) + r")(?![\w])", re.I)
            photos += [dict(p) for p in pool if names.search(" ".join([p["title"], p.get("name", ""), p.get("desc", ""), *p.get("cats", [])]))]
        photos += europeana(town)
        seen, uniq = set(), []
        for p in photos:
            if p["title"] not in seen:
                seen.add(p["title"])
                uniq.append(p)
        photos = uniq
        if len(photos) >= MIN_FILES:
            c = {"name": town["name"], "lat": town["lat"], "lon": town["lon"]}
            h.pin(photos, c)
            h.pin_by_name(photos, c)
            photos = h.dedupe(photos)
            photos.sort(key=lambda p: (p["dec"], p.get("y") or 0))
            out = [{k: p[k] for k in ("title", "th", "w", "h", "dec", "y", "place", "lat", "lon", "pin", "lic", "by", "name", "desc", "src") if k in p}
                   for p in photos]
            s = "tr-" + h.slug(town["name"])
            if any(d_cat != town["cat"] and by_slug.get(d_cat) == s for d_cat in done):
                done[town["cat"]] = 0
                continue
            by_slug[town["cat"]] = s
            (h.PUB / "city" / f"{s}.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), "utf-8")
        done[town["cat"]] = len(photos)
        DONE.write_text(json.dumps(done, ensure_ascii=False), "utf-8")
        print(f"  {town['name']}: {len(photos)}", flush=True)
        if time.time() - start > budget_s:
            break
    index_towns()


def index_towns() -> None:
    """The Turkish towns in cities.json, each centred on its pinned photos (or the town itself)."""
    done = json.loads(DONE.read_text("utf-8")) if DONE.exists() else {}
    by_name = {t["cat"]: t for t in places()}
    index = [c for c in json.loads((h.PUB / "cities.json").read_text("utf-8")) if c.get("group") != "TR"]
    slugs = set()
    for cat, n in done.items():
        t = by_name.get(cat)
        if not t or n < MIN_FILES:
            continue
        s = "tr-" + h.slug(t["name"])
        if s in slugs:   # two places with the same name: the first (the larger) keeps the page
            continue
        slugs.add(s)
        path = h.PUB / "city" / f"{s}.json"
        if not path.exists():
            continue
        photos = json.loads(path.read_text("utf-8"))
        if not photos:
            continue
        decs = sorted({p["dec"] for p in photos})
        index.append({"slug": s, "name": t["name"], "cc": "TR", "group": "TR", "lat": t["lat"], "lon": t["lon"], "n": len(photos),
                      "pins": sum(1 for p in photos if "lat" in p), "from": decs[0], "to": decs[-1]})
    (h.PUB / "cities.json").write_text(json.dumps(sorted(index, key=lambda x: -x["n"]), ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"  {sum(1 for c in index if c.get('group') == 'TR')} Turkish towns in the index", flush=True)


if __name__ == "__main__":
    run(float(sys.argv[1]) if len(sys.argv) > 1 else 6 * 3600)
    h.build_index()
