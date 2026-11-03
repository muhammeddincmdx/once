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
# never landmarks: areas (districts, quarters, mahalles), timelines and lists, the city itself, organisations
NOT_A_LANDMARK = h.NOT_LANDMARK | {
    "Q123705", "Q2983893", "Q17051044", "Q3957", "Q1147395", "Q2460358", "Q702492", "Q1907114", "Q13410441",
    "Q18340550", "Q4167836", "Q13406463", "Q406", "Q534799", "Q484652", "Q245065", "Q596850",
    # a strait, roads, a tram line, creeks, islands, quarters and ports: their photos are views of many places, not of one
    "Q35958", "Q1548026", "Q6389586", "Q6027425", "Q735550", "Q1226625", "Q6087362", "Q1258837", "Q6072820", "Q7231152", "Q7231163",
    # the other cities: a province, village or vilayet holds the city itself (İzmir's held Ephesus, Çanakkale's Gallipoli),
    # regions, cultural landscapes, an old town, a whole ancient city, a mountain or river, metro and light-rail lines,
    # ports, ministries and police, a bilateral relation: views of many places, or not a place at all
    "Q48336", "Q2716259", "Q1529096", "Q1462047", "Q4835091", "Q3502482", "Q137834770", "Q1129474", "Q676050",
    "Q15661340", "Q8502", "Q4022", "Q5503", "Q1268865", "Q44782", "Q15310171", "Q721207", "Q6589202", "Q327333",
    "Q35535", "Q15221623",
    # one item each: "the birth of the Ottoman Empire" (all of Bursa), İzmir's historic port city, the Halkevleri (every
    # People's House in the country)
    "Q60846866", "Q90824159", "Q3826858",
}
# the same by name, since the types differ from country to country (the world check, 3 Nov 2026): a governorate,
# municipality, province or numbered district, the city as a whole ("City of Belgrade", "Sofia City"); and archives,
# whose photos are of the whole country (Skopje's State Archive held 444 photos of other towns)
NOT_A_PLACE_NAME = re.compile(r"\b(governorate|municipality(?! (building|hall|palace))|province|county|statistical region|metropolitan city|archives?)\b"
                              r"|\bdistrict( \d+)?$|^city of \w+$|^\w+ city$", re.I)
# a museum's or gallery's old photos are mostly of its collection (the Acropolis and Corinth under the Benaki Museum):
# before 1950 one is kept only when its caption names the building
COLLECTION = re.compile(r"\b(museum|museo|musée|gallery|galleria)\b", re.I)
COMMON_WORDS = set("the of and in on at de di del della la le san saint church museum museo musée musee gallery galleria "
                   "national city house".split())


def not_a_place(name: str) -> bool:
    return bool(NOT_A_PLACE_NAME.search(name or ""))


def collection_item(place: str, caption: str, year: int) -> bool:
    if year >= 1950 or not COLLECTION.search(place or ""):
        return False
    words = {w for w in re.findall(r"\w{4,}", place.lower()) if w not in COMMON_WORDS}
    return not words & set(re.findall(r"\w{4,}", (caption or "").lower()))


# landmarks only when much photographed: Kız Kulesi is also a restaurant, Sirkeci a terminus; a metro stop, a shop,
# a single grave or a sports hall is not, and its few photos are of events and interiors
MINOR = {
    "Q1763828", "Q1154710", "Q483110", "Q641226", "Q974968", "Q2416723",                                  # sports venues, theme parks
    "Q3918", "Q875538", "Q902104", "Q3914", "Q9826", "Q372690", "Q43229", "Q4830453",                     # institutions
    "Q11315", "Q213441", "Q11707", "Q953806", "Q2175765", "Q928830", "Q22808403", "Q22808404", "Q1147171", "Q11606300",  # shops, stops
    "Q173387", "Q135476985", "Q6034438", "Q28016054",                                                     # graves and stones
    "Q7543083", "Q54114", "Q83620",                     # avenues and boulevards: street scenes unless as famous as İstiklal
}
MINOR_UNLESS = 200   # photos in the category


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
    out = {q: x for q, x in out.items() if not types[q] & NOT_A_LANDMARK
           and not any(cb.NO_NAME.search(x[k] or "") for k in ("tr", "en", "cat")) and not not_a_place(x["en"] or x["cat"])}
    for q, x in out.items():
        x["minor"] = bool(types[q] & MINOR)
    print(f"  {len(out)} landmarks with a Commons category", flush=True)
    # the largest categories first
    items = list(out.values())
    for i in range(0, len(items), 50):
        d = h.call(h.COMMONS, action="query", prop="categoryinfo", titles="|".join("Category:" + x["cat"] for x in items[i:i + 50]))
        size = {p["title"][9:]: (p.get("categoryinfo") or {}) for p in d.get("query", {}).get("pages", {}).values()}
        for x in items[i:i + 50]:
            ci = size.get(x["cat"], {})
            x["size"] = ci.get("files", 0) + 30 * ci.get("subcats", 0)
    items = [x for x in items if x["size"] >= (MINOR_UNLESS if x.pop("minor") else MIN_FILES)]
    return sorted(items, key=lambda x: -x["size"])[:TOP]


LANGS = "tr|en|fr|de|it|el|nl"
NOT_A_NAME = re.compile(r"^(istanbul|constantinople|galata|pera|stamboul|golden horn|haliç|beyoğlu|fatih)$", re.I)
# how the captions of the 1850s–1950s name the city's landmarks, which Wikidata does not list: travellers' French,
# English and German, and the Ottoman spellings of the studios; by the landmark's Turkish name
OLD_NAMES = {
    "Ayasofya": ["St. Sophia", "St Sophia", "Saint Sophia", "Sancta Sophia", "Sainte Sophie", "Sainte-Sophie", "Ste Sophie", "Aya Sofia", "Aya Sofya", "Santa Sofia", "Hagia Sofia", "Sophienkirche"],
    "Sultanahmet Camii": ["Sultan Ahmed", "Sultan Ahmet", "Ahmedieh", "Ahmediye", "Mosquée du Sultan Ahmed", "Mosque of Sultan Ahmed", "Blue Mosque", "Mosquée bleue"],
    "Galata Kulesi": ["Galata Tower", "Tour de Galata", "Galata-Turm", "Galataturm", "Torre di Galata"],
    "Galata Köprüsü": ["Galata Bridge", "Pont de Galata", "Galatabrücke", "Galata-Brücke", "Galata Brücke", "Ponte di Galata"],
    "Atmeydanı": ["Hippodrome", "Atmeidan", "At Meidan", "At Meydani", "Hippodrom"],
    "Yeni Cami": ["Yeni Djami", "Yeni Cami", "Yeni Jami", "Yeni Valide", "Valide Mosque", "New Mosque", "Mosquée Yeni", "Mosquée de la Validé"],
    "Süleymaniye Camii": ["Suleymanie", "Suleimanie", "Suleymaniye", "Suleimaniye", "Mosque of Suleiman", "Mosquée de Soliman", "Süleymaniye"],
    "Dolmabahçe Sarayı": ["Dolma Bagtché", "Dolma-Bagtché", "Dolmabagtche", "Dolma Baghtché", "Dolmabagche", "Dolma Bahtche", "Dolma Bagdche", "Dolmabahce"],
    "Beylerbeyi Sarayı": ["Beylerbey", "Beglerbeg", "Beylerbei", "Beylerbeyi"],
    "Rumeli Hisarı": ["Roumeli Hissar", "Rumeli Hissar", "Rumelihisar", "Roumeli Hissari", "Rumeli Hisari", "Rumelihisarı"],
    "Anadolu Hisarı": ["Anatoli Hissar", "Anadoli Hissar", "Anadolu Hissar", "Anadolu Hisari", "Anadoluhisarı"],
    "Kız Kulesi": ["Leander's Tower", "Leanders Tower", "Tour de Léandre", "Tour de Leandre", "Maiden's Tower", "Maidens Tower", "Kiz Kulesi", "Kız Kulesi", "Leanderturm"],
    "Konstantinopolis Surları": ["walls of Constantinople", "Theodosian walls", "Theodosian Wall", "land walls", "murailles de Constantinople", "Stadtmauer"],
    "Topkapı Sarayı": ["Topkapi", "Top Kapou", "Old Seraglio", "Vieux Sérail", "Seraglio Palace", "Palace of the Seraglio"],
    "Sarayburnu": ["Seraglio Point", "Pointe du Sérail", "Saray Burnu", "Sarayburnu", "Serail-Spitze"],
    "Çemberlitaş Sütunu": ["Burnt Column", "Burned Column", "Colonne brûlée", "Colonne de Constantin", "Column of Constantine", "Cemberlitas", "Çemberlitaş"],
    "Dikilitaş": ["Obelisk of Theodosius", "Egyptian Obelisk", "Obélisque de Théodose", "Obelisk of Thutmose"],
    "Örme Dikilitaş": ["Walled Obelisk", "Colossus", "Column of Constantine Porphyrogenitus", "Obélisque muré"],
    "Bayezid Camii": ["Mosque of Bayezid", "Bayezid Mosque", "Bayazid", "Bajazet", "Mosquée de Bajazet", "Beyazit Mosque", "Beyazıt Camii"],
    "Beyazıt Kulesi": ["Seraskier Tower", "Serasker Tower", "Tour du Séraskier", "Fire Tower", "Beyazit Tower"],
    "Kapalıçarşı": ["Grand Bazaar", "Grand Bazar", "Great Bazaar", "Kapali Carsi", "Kapalı Çarşı"],
    "Nusretiye Camii": ["Nousretieh", "Nusretiye", "Tophane Mosque", "Mosquée de Tophané"],
    "Ortaköy Camii": ["Ortakeuy", "Ortaköy Mosque", "Ortakoy Mosque", "Mecidiye Mosque", "Mosquée d'Ortakeuy"],
    "Yedikule Hisarı": ["Yedikule", "Seven Towers", "Sept Tours", "Château des Sept Tours", "Yedi Kule"],
    "İstanbul Boğazı": ["Bosphorus", "Bosporus", "Bosphore", "Bospor", "Boğaziçi"],
    "Haydarpaşa Garı": ["Haidar Pacha", "Haidarpacha", "Haydarpasa station", "Haidar-Pascha"],
    "Sirkeci Garı": ["Sirkeci station", "Sirkedji", "Gare de Sirkedji", "Orient Express station"],
    "Yıldız Camii": ["Hamidiye Mosque", "Yildiz Mosque", "Mosquée de Yildiz", "Selamlik", "Selamlık"],
    "Bozdoğan Kemeri": ["Aqueduct of Valens", "Valens Aqueduct", "Aqueduc de Valens", "Bozdogan"],
    "Fatih Camii": ["Mosque of Mehmed", "Mehmet II Mosque", "Mosquée de Mahomet II", "Fatih Mosque", "Mosque of the Conqueror"],
    "Şehzade Camii": ["Shehzade", "Chehzadé", "Sehzade Mosque", "Prince's Mosque"],
    "Eyüp Sultan Camii": ["Eyoub", "Eyub Mosque", "Eyup Sultan", "Mosquée d'Eyoub"],
    "Pera Palas Oteli": ["Pera Palace", "Péra Palace"],
    "İstiklal Caddesi": ["Grande Rue de Péra", "Grand Rue de Pera", "Grande rue de Pera", "Cadde-i Kebir", "Istiklal Avenue", "Istiklal Street"],
    "Kariye Camii": ["Kariye", "Chora Church", "Kahrié Djami", "Kahriye"],
    "Küçük Ayasofya Camii": ["Little Hagia Sophia", "Petite Sainte-Sophie", "Küçük Ayasofya", "Kutchuk Aya Sofia"],
    "Aya İrini": ["Hagia Irene", "Sainte-Irène", "St. Irene", "Saint Irene", "Aya Irini"],
}


def names(lms: list[dict], city: str) -> dict[str, list[str]]:
    """Every name a landmark goes by, in the languages old captions are written in, from Wikidata; cached."""
    f = h.CACHE / city / "names.json"
    if f.exists():
        return json.loads(f.read_text("utf-8"))
    out = {}
    ids = [x["id"] for x in lms]
    for i in range(0, len(ids), 50):
        d = h.call("https://www.wikidata.org/w/api.php", action="wbgetentities", ids="|".join(ids[i:i + 50]), props="labels|aliases", languages=LANGS)
        for q, e in d.get("entities", {}).items():
            ns = {v["value"] for v in e.get("labels", {}).values()}
            ns |= {a["value"] for al in e.get("aliases", {}).values() for a in al}
            # a name must say which building it is: long enough, and not just the quarter or the city
            out[q] = [n for n in ns if len(n) >= 8 and not NOT_A_NAME.match(n)]
    for x in lms:   # the old spellings, on top of Wikidata's
        out.setdefault(x["id"], [])
        out[x["id"]] = sorted(set(out[x["id"]]) | set(OLD_NAMES.get(x.get("tr") or "", [])), key=len, reverse=True)
    f.write_text(json.dumps(out, ensure_ascii=False), "utf-8")
    return out


FROM_NEAR = re.compile(r"\b(pris[e]? d(e(puis)?)?|vu[e]? d(e(puis)?)?|depuis|from|seen from|view from|vom|von der|gezien vanaf|vanaf|"
                       r"près de|pres de|nabij|bij de|near|beside|next to|bei|dans le quartier de|in the quarter of|quartier)\W*(la |le |l'|the |de |du )?\W*$", re.I)


def named(rows: list[dict], lms: list[dict], city: str) -> dict[str, list[str]]:
    """Photos without a place (the city's period categories) given to the landmark their caption names; when several
    are named, the longest name wins (the "Galata Bridge" over "Galata")."""
    pats = []
    for x in lms:
        for n in names(lms, city).get(x["id"], []):
            pats.append((len(n), x["id"], re.compile(r"(?<!\w)" + re.escape(n).replace(r"\ ", r"[\s_-]+") + r"(?!\w)", re.I)))
    pats.sort(key=lambda p: -p[0])
    out = defaultdict(list)
    for r in rows:
        text = " ".join([r["title"][5:].rsplit(".", 1)[0], r.get("name", ""), r.get("desc", "")[:240]])
        m = next(((q, pm) for _, q, pat in pats for pm in [pat.search(text)] if pm), None)
        # the place must be what the photo shows: "Panorama de Constantinople pris de la tour de Galata" is a view from the
        # tower, "Fontaine de Selim III près de Ste Sophie" a fountain beside the church
        if m and not FROM_NEAR.search(text[max(0, m[1].start() - 28):m[1].start()]):
            out[m[0]].append(r["title"])
    return out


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


def play_order(rows: list[dict], known: dict) -> list[int]:
    """The order of a landmark's "play" (bullet time): photos that look alike form a view, shown from its oldest photo to
    its newest; the next view is the one that looks most like the last, so the angle turns a step at a time while the years
    run forward within each view. Indices into rows (which are sorted by year)."""
    import numpy as np
    vec = []
    for r in rows:
        v = known[r["title"]][1].astype(np.float32)
        vec.append(v / (float(np.linalg.norm(v)) or 1.0))
    groups: list[list] = []   # [mean, [i...]]
    for i in range(len(rows)):
        j = max(range(len(groups)), key=lambda g: float(groups[g][0] @ vec[i]), default=None)
        if j is not None and float(groups[j][0] @ vec[i]) >= cb.SAME_VIEW - 0.04:
            groups[j][1].append(i)
            m = np.mean([vec[k] for k in groups[j][1]], axis=0)
            groups[j][0] = m / (float(np.linalg.norm(m)) or 1.0)
        else:
            groups.append([vec[i], [i]])
    order, left, cur = [], list(range(len(groups))), 0   # from the view that holds the oldest photo
    while left:
        left.remove(cur)
        order += groups[cur][1]
        if left:
            last = vec[groups[cur][1][-1]]
            cur = max(left, key=lambda g: float(groups[g][0] @ last))
    return order


SAME_SHOT = 0.93    # CLIP likeness of two photos taken a moment apart (Kocatepe 02/04/05, Pakistan Pavilion 4/5): one is enough
SAME_FILE = 0.97    # a crop or another upload of the same photo, whatever year each says


def same_shot(rows: list[dict], known: dict) -> list[dict]:
    """A landmark's photos without repeats: the same file twice, or nearly the same frame twice; the larger copy stays."""
    import numpy as np
    kept, vecs, seen = [], [], set()
    for r in sorted(rows, key=lambda r: -(r["w"] * r["h"])):
        if r["title"] in seen:
            continue
        v = known[r["title"]][1].astype(np.float32)
        if any(float(v @ u) >= (SAME_SHOT if abs(r["y"] - k["y"]) <= 1 else SAME_FILE) for u, k in zip(vecs, kept)):
            continue
        seen.add(r["title"])
        kept.append(r)
        vecs.append(v)
    return kept


def main(city: str) -> None:
    base = h.CACHE / city
    lms_file = base / "landmarks.json"
    before = {x["id"]: x for x in json.loads(lms_file.read_text("utf-8"))} if lms_file.exists() else {}
    if "--again" in sys.argv or not before:
        # the list again (the rules may have changed); a category walked before is not walked again
        lms = landmarks(city)
        new = [x for x in lms if x["id"] not in before]
        # walking a large city's categories takes hours (Paris, London): what is walked is kept as it goes, so a
        # restart of the computer picks up where it stopped
        part = base / "walked.json"
        walked = json.loads(part.read_text("utf-8")) if part.exists() else {}
        todo = [x for x in new if x["id"] not in walked]
        with ThreadPoolExecutor(3) as pool:
            for k, (x, fs) in enumerate(zip(todo, pool.map(lambda x: files_of(x["cat"]), todo)), 1):
                walked[x["id"]] = fs
                if k % 10 == 0:
                    part.write_text(json.dumps(walked, ensure_ascii=False), "utf-8")
                    print(f"  walk: {len(walked)} / {len(new)}", flush=True)
        for x in new:
            x["files"] = walked[x["id"]]
        for x in lms:
            x.setdefault("files", before.get(x["id"], {}).get("files", []))
        lms_file.write_text(json.dumps(lms, ensure_ascii=False), "utf-8")
        part.unlink(missing_ok=True)
        print(f"  {len(new)} landmarks new to the list", flush=True)
    else:
        lms = list(before.values())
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

    # photos of the city's periods ("Istanbul in the 1910s") that have no place: to the landmark they name
    dec = base / "info_decades.jsonl"
    if dec.exists():
        drows = [json.loads(line) for line in dec.read_text("utf-8").splitlines()]
        for r in drows:
            info.setdefault(r["title"], r)
        by = named(drows, [x for x in lms if x["id"] not in NOT_A_LANDMARK], city)
        for x in lms:
            x["files"] = list(dict.fromkeys(x["files"] + by.get(x["id"], [])))
        print(f"  {sum(len(v) for v in by.values())} photos without a place given to {len(by)} landmarks by name", flush=True)

    # the old studios' and albums' work (Sébah & Joaillier, Abdullah Frères, Robertson, Berggren, Gallica's albums), most of it
    # never filed under a place: to the landmark its caption names, like the period photos above. A photo with no date of its
    # own gets the decade its studio worked in, and is shown as that decade ("1890s"), not as a year.
    key = next((k for k in h.EXTRA if h.slug(k) == city), None)
    if key:
        lst = base / "collections.json"
        if not lst.exists():
            lst.write_text(json.dumps(h.collect_extra(key), ensure_ascii=False), "utf-8")
        files = json.loads(lst.read_text("utf-8"))
        col = base / "info_collections.jsonl"
        ch.info(city, {f["title"]: [None, None] for f in files}, col)   # resumes
        dec_of = {f["title"]: f.get("dec") or "" for f in files}
        elsewhere = re.compile(h.EXTRA[key]["not"], re.I)
        crows = []
        for line in col.read_text("utf-8").splitlines():
            r = json.loads(line)
            if not r.get("y") and dec_of.get(r["title"]):
                r["y"], r["circa"] = int(dec_of[r["title"]][:4]), True
            if elsewhere.search(" ".join([r["title"], r.get("name", ""), r.get("desc", "")[:240], r.get("cats", "")[:300]])):
                continue
            info.setdefault(r["title"], r)
            crows.append(r)
        by = named(crows, [x for x in lms if x["id"] not in NOT_A_LANDMARK], city)
        for x in lms:
            x["files"] = list(dict.fromkeys(x["files"] + by.get(x["id"], [])))
        print(f"  {sum(len(v) for v in by.values())} photos of the old studios and albums given to {len(by)} landmarks by name", flush=True)

    # the same checks as the spots: licence, year, size, words; then CLIP
    rows_by = {}
    for x in lms:
        rows = []
        for t in x["files"]:
            r = info.get(t)
            if not r:
                continue
            y = r.get("y")
            if not y or y < 1850 or y > 2026 or not h.FREE.match(r.get("lic", "")) or r.get("mime") not in ("image/jpeg", "image/png", "image/tiff") or not r.get("th"):
                continue
            if min(r.get("w", 0), r.get("h", 0)) < 500:
                continue
            text = " ".join([t, r.get("name", ""), r.get("desc", "")[:200], r.get("cats", "")[:300]])
            if h.INTERIOR.search(text) or cb.NOT_PLACE_WORDS.search(text) or cb.DRAWN.search(text):
                continue
            rows.append({"title": t, "y": y, "th": r["th"], "lic": r["lic"], "by": r.get("by") or "Unknown", "src": r["src"],
                         "name": r.get("name") or t[5:].rsplit(".", 1)[0], "w": r["w"], "h": r["h"],
                         **({"lat": r["lat"], "lon": r["lon"]} if r.get("lat") else {}), **({"c": 1} if r.get("circa") else {})})
        # all old photos; of each newer period the largest few
        by = defaultdict(list)
        for r in rows:
            by[cb.period(r["y"])].append(r)
        keep = []
        for p, group in by.items():
            # three times what is shown goes to the check, so the ones left out make room for the next best
            keep += group if group[0]["y"] < cb.RECENT else sorted(group, key=lambda r: -(r["w"] * r["h"]))[:3 * PER_PERIOD]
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
        rows = same_shot([r for r in rows_by[x["id"]] if r["title"] in known and cb.worth(r, known)
                          and not collection_item(x["en"] or x["cat"], r["name"], r["y"])], known)
        per = defaultdict(list)
        for r in sorted(rows, key=lambda r: -(r["w"] * r["h"])):
            per[cb.period(r["y"])].append(r)
        rows = [r for p, rs in per.items() for r in (rs if rs[0]["y"] < cb.RECENT else rs[:PER_PERIOD])]
        if len({cb.period(r["y"]) for r in rows}) < MIN_PERIODS or len(rows) < 4:
            continue
        rows.sort(key=lambda r: r["y"])
        (out / f"{x['id']}.json").write_text(json.dumps([{k: r[k] for k in ("y", "c", "th", "by", "lic", "src", "name", "lat", "lon") if k in r} for r in rows],
                                                       ensure_ascii=False, separators=(",", ":")), "utf-8")
        hero = next((r for r in rows if r["y"] < 1930 and r["w"] > r["h"]), rows[0])
        index.append({"id": x["id"], "tr": x["tr"] or x["en"] or x["cat"], "en": x["en"] or x["tr"] or x["cat"], "lat": round(x["lat"], 6),
                      "lon": round(x["lon"], 6), "n": len(rows), "from": rows[0]["y"], "to": rows[-1]["y"], "hero": hero["th"],
                      "o": play_order(rows, known)})
    index.sort(key=lambda x: -x["n"])
    # the photos on a landmark's page: city_build.py leaves them out of the spots
    on = sorted({r["title"] for x in lms if x["id"] not in NOT_A_LANDMARK for r in rows_by[x["id"]] if r["title"] in known and cb.worth(r, known)})
    (base / "in_landmarks.json").write_text(json.dumps(on, ensure_ascii=False), "utf-8")
    (h.PUB / "t" / city / "places.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"  {city}: {len(index)} landmarks, {sum(x['n'] for x in index)} photos", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
