"""Collect freely licensed old photographs of cities from Wikimedia Commons.

Only files whose licence is public domain, CC0, CC BY or CC BY-SA are kept; each keeps its
author, licence and a link back to its Commons page, which the site always shows.

Where a photo is:
- its own coordinates, if it has them;
- else the place in its sub-category ("Hagia Sophia in the 1910s" -> Hagia Sophia), whose
  coordinates come from the Wikidata item linked to "Category:Hagia Sophia";
- else only the city: it shows in the city's gallery but not as a pin on the map.

Incremental: each run handles up to MAX_CITIES cities that are not done yet, so the nightly
job always finishes and the rest follows on later runs.

    python scripts/harvest.py
"""

from __future__ import annotations

import json
import re
import time
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
PUB = ROOT / "public" / "data"
STATE = ROOT / "data" / "state.json"
UA = {"User-Agent": "once.mdworks.dev/1.0 (old photos of cities; https://mdworks.dev/contact)"}
COMMONS = "https://commons.wikimedia.org/w/api.php"
WIKIDATA = "https://www.wikidata.org/w/api.php"
NE = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_populated_places_simple.geojson"

DECADES = [f"{d}s" for d in range(1850, 1970, 10)]   # photographs of streets are rare before the 1850s
MAX_CITIES = 25            # per run (about an hour)
MAX_FILES_PER_CITY = 600
PER_DECADE = 70            # an even spread over the decades instead of the oldest 600
MIN_FILES = 25             # a city needs at least this many usable photos to get a page
# "No restrictions": Commons' tag for the Flickr Commons institutions' photos with no known copyright restrictions
FREE = re.compile(r"^(public domain|pd\b|cc0|cc[- ]by(-sa)?([- ][\d.]+)?|no restrictions)", re.I)
NOT_PHOTO = re.compile(r"\b(maps?|plans?|paintings?|drawings?|engravings?|etchings?|lithograph\w*|illustrations?|"
                       r"caricatures?|cartoons?|stamps?|coins?|banknotes?|medals?|documents?|newspapers?|posters?|"
                       r"manuscripts?|letters?|books?|covers?|logos?|coats? of arms|flags?|diagrams?|charts?|"
                       r"advertisements?|tickets?|signatures?|sculptures?|statues?|watercolou?rs?|aquarelles?|"
                       r"gravures?|stiche?|kupferstich|stahlstich|holzstich|lithographie|zeichnung|gem[aä]lde|grabados?|"
                       r"dibujos?|pinturas?|litograf[ií]as?|gravuras?|desenhos?|gravür|çizim|resim|plates?|tafel|"
                       r"universum|book|buch|libro|livre|frontispiece|vignettes?|bookplates?|ex libris)\b", re.I)
# a file counts as a photograph only if one of its (visible) categories says so
PHOTO_CAT = re.compile(r"photograph|photos\b|albumen|daguerreotyp|ambrotyp|tintype|glass plate|negatives?\b|"
                       r"stereo(card|graph|view)|photochrom|postcards?|fotograf|fotoğraf|photographie|fotografie|fotos\b", re.I)
ART_CAT = re.compile(r"paintings?|drawings?|engravings?|lithograph|etchings?|watercolou?r|illustrations?|prints? by|"
                     r"artworks?|caricatur|gravures?|gemälde|pinturas?|resimleri", re.I)
YEAR_SUB = re.compile(r"^Category:(1[89]\d\d) in (.+)$")
# a photo's own categories often name the street, square or quarter it shows; these are not places
NOT_PLACE = re.compile(r"\b(1[89]\d\d|photograph|photos|album|collection|negatives?|postcards?|black and white|scans?|images|files|uploaded|in the \d|century|people|men|women|"
                       r"portraits?|views of|panoramas?|by |taken with|cameras?|quality|license|template|stereo|lantern|archives?|library|museum collection)", re.I)
REPIN_PER_RUN = 60         # older cities checked again: people photos out, more pins from their own categories
# Once shows places. Ceremonies, awards, visits, portraits and group photos are about people, not the place.
PEOPLE = re.compile(r"\b(award\w*|ceremon\w*|portrait\w*|presentation|meeting|visit(s|ing)? (of|to|by)|delegation|reception|conference|banquet|"
                    r"wedding|funeral|team|group photo|class of|staff|interview|signing|handshake|medals?|prize\w*|honou?r\w*|"
                    r"ödül\w*|tören\w*|ziyaret\w*|heyet\w*|erkan\w*|düğün\w*|cenaze\w*|"
                    r"remise|décoration|cérémonie|portrait de|mariage|obsèques|inauguration|einweihung|hochzeit|besuch|empfang|"
                    r"soldiers?|troops|army|military|parade|procession|march past|servants|workers|pope|papal|training|drill|"
                    r"family|children|kinderen|familie|gezin|famille|hommes|enfants|kinder|familia|niños|bambini|famiglia|"
                    # "types" of people, costumes and rituals: the studio pictures sold as views of the city
                    r"dervish\w*|derviş\w*|derviche\w*|costumes?|kost[uü]m\w*|types? (de|of|turcs?|orientaux)|harem|odalisque|ladies|lady|women|woman|girls?|boys?|crowds?|foule|kalabal[iı]k|vrouw\w*|mannen|meisjes?|jongens?|frauen|femmes?|kad[iı]n\w*|"
                    r"vendors?|sellers?|marchands?|porters?|hamal\w*|beggars?|musicians?|dancers?|wrestlers?|janissar\w*|eunuchs?|"
                    # Dutch, Polish, Spanish, Portuguese, Italian, Hungarian
                    r"bezoek|ontvangst|plechtigheid|optocht|militairen|soldaten|portret|aangeboden|overschot|begrafenis|huwelijk|bedienden|paus|"
                    r"święt\w*|uroczyst\w*|wizyt\w*|żołnierz\w*|pogrzeb|ślub|zjazd|oddział\w*|"
                    r"ceremonia|visita|retrato|desfile|soldados|boda|entierro|homenaje|recepción|reunión|cerimônia|casamento|enterro|homenagem|"
                    r"cerimonia|ritratto|sfilata|soldati|matrimonio|funerale|udienza|papa|ünnepség\w*|látogatás\w*|katonák)\b"
                    # Chinese and Japanese captions: ceremony, meeting, group photo, welcome, speech, presenting, chairman, president, Mr, Mrs
                    r"|典禮|儀式|会議|會議|合影|合照|歡迎|欢迎|致詞|致辞|頒獎|颁奖|獻呈|献呈|委員長|委员长|主席|總統|总统|將軍|将军|夫人|先生|記念撮影|式典", re.I)
PEOPLE_CAT = re.compile(r"^(people|men|women|children|groups of people|crowds|soldiers|military|parades|processions|ceremonies|funerals|weddings|events|visits|portraits|popes?|royal|state visits)\b|"
                        r"\b(portraits|ceremonies|parades|processions|funerals|weddings|state visits|military personnel)\b", re.I)
PLACE_SUB = re.compile(r"^Category:(.+?) in the (1[89]\d0s)$")

# Old views of some cities sit outside the "<City> in the 1890s" categories: in the work of the photographers who
# sold them (Sébah & Joaillier, Abdullah Frères...) and in scanned albums (Gallica, the Library of Congress's
# Abdul Hamid II albums), all public domain on Commons. Each source: category, how deep to follow its
# sub-categories, and the decade to fall back on when a photo carries no date (the years the photographer worked).
EXTRA = {
    "Istanbul": {
        "names": r"istanbul|i̇stanbul|constantinop|konstantinop|costantinopoli|stamboul|stambul|pera\b|galata|scutari|[uü]sk[uü]dar|"
                 r"bosph|bospor|bo[gğ]azi[cç]i|golden horn|corne d.or|hali[cç]|ey[uü]p|beyo[gğ]lu|kad[iı]k[oö]y|hagia sophia|"
                 r"sainte.sophie|st\.? sophia|aya ?sofya|ayasofya|yeni cami|s[uü]leymaniye|dolmabah[cç]e|y[iı]ld[iı]z|topkap[iı]|"
                 r"seraglio|s[ée]rail|sultanahmet|blue mosque|mosqu[ée]e? (bleue|d.ahmed)|tophane|be[sş]ikta[sş]|ortak[oö]y|rumeli ?hisar|"
                 r"anadolu ?hisar|kuleli|bebek|emin[oö]n[uü]|sirkeci|kumkap[iı]|fatih|eminonu|hippodrom",
        # the same photographers and albums show other Ottoman cities too
        "not": r"sk[oö]p(je|lje)|[uü]sk[uü]p|tiflis|tbilisi|smyrn|izmir|salonique|saloni[ck]|thessalon|bursa|brousse|edirne|andrinople|adrianople|"
               r"cairo|le caire|egypt|[ée]gypte|jerusalem|j[ée]rusalem|damas|beirut|beyrouth|athens|ath[èe]nes|tr[ée]bizonde|trabzon|baalbek|"
               r"palestin|syria|syrie|bagdad|baghdad|aleppo|alep|konya|ankara|angora|sofia|plovdiv|bucarest|belgrad|sarajevo|crimea|odessa|"
               r"macedonia|kosovo|montenegro|albania|serbia|bulgaria|greece|bitola|monastir|veles|mitrovica|shkod[eë]?r|podgorica|prizren|"
               r"new york|london|paris theat|asie centrale|persan|teheran|t[ée]h[ée]ran|nubia|luxor|karnak|alexandri",
        "sources": [
            ("Sebah & Joaillier", 2, "1890s"),
            ("Pascal Sebah", 2, "1870s"),
            ("Abdullah frères", 2, "1880s"),
            ("Photographs by Basile Kargopoulo", 1, "1870s"),
            ("Photographs by Boghos Tarkulian", 1, "1900s"),
            ("Constantinople by James Robertson", 1, "1850s"),
            ("Panorama of Constantinople by Guillaume Berggren (1880s)", 0, "1880s"),
            ("Guillaume Berggren", 2, "1880s"),
            ("Souvenir de Constantinople", 0, "1890s"),
        ],
        # scanned albums (Gallica's are named "... - btv1b...") and single files, found by Commons search; no fallback decade
        "albums": ["Constantinople btv1b", "Istanboul btv1b", "Stamboul btv1b", "Bosphore btv1b"],
        "search": ["Constantinople photograph", "Stamboul photograph", "Konstantinopel Photographie", "Constantinople albumen", "Constantinople stereograph", "Istanbul 1890", "Istanbul 1900", "Istanbul 1910"],
    },
}
MAX_FILES_EXTRA = 1500     # a city with an EXTRA entry may keep this many in all
PER_DECADE_EXTRA = 220


def call(base: str, **params) -> dict:
    # maxlag keeps us polite on Commons; Wikidata's lag is often above it for long stretches
    extra = {"maxlag": "5"} if base == COMMONS else {}
    url = base + "?" + urllib.parse.urlencode({"format": "json", **extra, **params})
    for attempt in range(4):
        try:
            d = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read())
            if d.get("error", {}).get("code") == "maxlag":
                time.sleep(5)
                continue
            return d
        except Exception:
            time.sleep(3 * (attempt + 1))
    return {}


def members(cat: str, kind: str, limit: int = 2000) -> list[dict]:
    out, cont = [], {}
    while len(out) < limit:
        d = call(COMMONS, action="query", list="categorymembers", cmtitle=cat, cmtype=kind, cmlimit="500", **cont)
        out += d.get("query", {}).get("categorymembers", [])
        if "continue" not in d:
            break
        cont = d["continue"]
    return out


def slug(s: str) -> str:
    # dotless ı and ø/æ/ß have no ASCII base letter to fall back to; spell them out first ("Yıldız" -> "yildiz")
    s = s.translate(str.maketrans({"ı": "i", "İ": "I", "ø": "o", "Ø": "O", "æ": "ae", "ß": "ss", "ł": "l", "Ł": "L"}))
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def clean_name(s: str) -> str:
    """Titles from museum uploads carry Wikidata markup ("title QS:P1476,en:..."); keep the readable part."""
    s = re.split(r"\s*(?:title|label)\s+QS:", s or "")[0]
    s = re.sub(r",?\s*RP-[A-Z]-[\w-]+$", "", s)          # Rijksmuseum object numbers
    s = re.sub(r"\s*\(\d{6,}\)$", "", s)                # Flickr ids
    return s.strip(" ,.-")[:120]


def strip_html(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s or "")).strip()


def cities() -> list[dict]:
    path = CACHE / "places.geojson"
    if not path.exists():
        CACHE.mkdir(exist_ok=True)
        path.write_bytes(urllib.request.urlopen(urllib.request.Request(NE, headers=UA), timeout=120).read())
    places = [f["properties"] for f in json.loads(path.read_text("utf-8"))["features"]]
    places = [p for p in places if (p.get("pop_max") or 0) >= 250_000 or p.get("adm0cap")]
    places.sort(key=lambda p: -(p.get("pop_max") or 0))
    out, seen = [], set()
    for p in places:
        for name in dict.fromkeys([p["name"], p.get("nameascii") or p["name"]]):
            if name not in seen:
                seen.add(name)
                out.append({"name": name, "lat": p["latitude"], "lon": p["longitude"], "cc": p.get("iso_a2") or ""})
                break
    return out


def decade_categories(city: str) -> list[str]:
    """The '<City> in the 1910s' / '1910s photographs of <City>' categories that exist and have content."""
    titles = [f"Category:{city} in the {d}" for d in DECADES] + [f"Category:{d} photographs of {city}" for d in DECADES]
    found = []
    for i in range(0, len(titles), 50):
        d = call(COMMONS, action="query", prop="categoryinfo", titles="|".join(titles[i:i + 50]))
        for p in d.get("query", {}).get("pages", {}).values():
            if p.get("categoryinfo", {}).get("size", 0) > 0:
                found.append(p["title"])
    return found


def collect(city: str) -> list[dict]:
    """Files from the decade categories and one level of their sub-categories, with what they tell us."""
    files: dict[str, dict] = {}
    for cat in decade_categories(city):
        dec = re.search(r"(1[89]\d0s)", cat).group(1)
        queue = [(cat, {"dec": dec})]
        for sub in members(cat, "subcat", 300):
            t = sub["title"]
            if NOT_PHOTO.search(t):
                continue
            m = YEAR_SUB.match(t)
            if m:
                queue.append((t, {"dec": dec, "y": int(m.group(1))}))
                continue
            m = PLACE_SUB.match(t)
            if m and m.group(1) not in (city,):
                queue.append((t, {"dec": dec, "place": m.group(1)}))
        for c, info in queue:
            for f in members(c, "file", 600):
                t = f["title"]
                if not re.search(r"\.(jpe?g|tiff?|png)$", t, re.I) or NOT_PHOTO.search(t):
                    continue
                cur = files.setdefault(t, {"title": t, "pageid": f["pageid"], "dec": info["dec"]})
                for k in ("y", "place"):
                    if k in info and k not in cur:
                        cur[k] = info[k]
            if len(files) >= MAX_FILES_PER_CITY * 2:
                break
    return list(files.values())


def collect_extra(city: str) -> list[dict]:
    """Files from the city's EXTRA sources, following sub-categories (albums, places) a level or two down."""
    files: dict[str, dict] = {}
    for cat, depth, dec in EXTRA[city]["sources"]:
        seen, level = set(), [f"Category:{cat}"]
        for d in range(depth + 1):
            nxt = []
            for c in level:
                if c in seen:
                    continue
                seen.add(c)
                for f in members(c, "file", 2000):
                    t = f["title"]
                    if re.search(r"\.(jpe?g|tiff?|png)$", t, re.I) and not NOT_PHOTO.search(t):
                        files.setdefault(t, {"title": t, "pageid": f["pageid"], "dec": dec})
                if d < depth:
                    nxt += [s["title"] for s in members(c, "subcat", 300) if not NOT_PHOTO.search(s["title"]) and not PEOPLE_CAT.search(s["title"][9:])]
            level = nxt
        print(f"    {cat}: {len(files)} files so far", flush=True)
    for q in EXTRA[city].get("albums", []):
        for hit in search(q, 14, 50):
            for f in members(hit, "file", 600):
                if re.search(r"\.(jpe?g|tiff?|png)$", f["title"], re.I) and not NOT_PHOTO.search(f["title"]):
                    files.setdefault(f["title"], {"title": f["title"], "pageid": f["pageid"], "dec": ""})
        print(f"    albums '{q}': {len(files)} files so far", flush=True)
    for q in EXTRA[city].get("search", []):
        for t in search(q + " filetype:bitmap", 6, 1000):
            if not NOT_PHOTO.search(t):
                files.setdefault(t, {"title": t, "pageid": 0, "dec": ""})
        print(f"    search '{q}': {len(files)} files so far", flush=True)
    return list(files.values())


def search(q: str, ns: int, limit: int) -> list[str]:
    out, cont = [], {}
    while len(out) < limit:
        d = call(COMMONS, action="query", list="search", srsearch=q, srnamespace=str(ns), srlimit="500", **cont)
        out += [x["title"] for x in d.get("query", {}).get("search", [])]
        if "continue" not in d:
            break
        cont = d["continue"]
    return out[:limit]


def in_city(photos: list[dict], city: str) -> list[dict]:
    """A photographer worked in many places: keep the photos whose title, caption or categories name this city."""
    names, other = re.compile(EXTRA[city]["names"], re.I), re.compile(EXTRA[city].get("not", r"^$"), re.I)
    text = lambda p: " ".join([p["title"], p.get("name", ""), p.get("desc", ""), *p.get("cats", [])])
    return [p for p in photos if p.get("dec") in DECADES and names.search(text(p)) and not other.search(text(p))]


def describe(files: list[dict]) -> list[dict]:
    """Licence, author, date, size, thumbnail and own coordinates; drops anything not freely licensed."""
    keep = []
    for i in range(0, len(files), 50):
        batch = {f["title"]: f for f in files[i:i + 50]}
        d = call(COMMONS, action="query", titles="|".join(batch), prop="imageinfo|coordinates|categories", clshow="!hidden", cllimit="max",
                 iiprop="url|size|mime|extmetadata",
                 iiurlwidth="900", iiextmetadatafilter="LicenseShortName|Artist|DateTimeOriginal|ImageDescription|ObjectName",
                 colimit="max")
        for p in d.get("query", {}).get("pages", {}).values():
            f = batch.get(p.get("title"))
            info = (p.get("imageinfo") or [{}])[0]
            if not f or not info.get("thumburl"):
                continue
            m = info.get("extmetadata", {})
            lic = strip_html(m.get("LicenseShortName", {}).get("value"))
            desc = strip_html(m.get("ImageDescription", {}).get("value"))
            if not FREE.match(lic) or info.get("width", 0) < 500 or NOT_PHOTO.search(desc[:200]) or \
                    PEOPLE.search(f["title"] + " " + desc[:300] + " " + strip_html(m.get("ObjectName", {}).get("value"))):
                continue
            f["cats"] = [c["title"][9:] for c in p.get("categories", [])]
            if indoors({**f, "desc": desc, "name": strip_html(m.get("ObjectName", {}).get("value"))}):
                continue
            cats = " | ".join(c["title"] for c in p.get("categories", []))
            if not PHOTO_CAT.search(cats) or ART_CAT.search(cats):
                continue
            when = strip_html(m.get("DateTimeOriginal", {}).get("value"))
            y = re.search(r"\b(18[3-9]\d|19[0-6]\d)\b", when)
            if y and "y" not in f:
                f["y"] = int(y.group(1))
            if f.get("y") and (not f["dec"] or not str(f["y"]).startswith(f["dec"][:3])):
                f["dec"] = f"{str(f['y'])[:3]}0s"   # the file's own date wins over the category
            f.update({
                "th": info["thumburl"].split("?")[0], "w": info.get("thumbwidth"), "h": info.get("thumbheight"),
                "lic": lic, "by": strip_html(m.get("Artist", {}).get("value"))[:80] or "Unknown",
                "name": clean_name(strip_html(m.get("ObjectName", {}).get("value"))) or clean_name(re.sub(r"\.\w+$", "", f["title"][5:])),
                "desc": desc[:200], "src": info.get("descriptionurl"),
            })
            if p.get("coordinates"):
                f["lat"], f["lon"] = round(p["coordinates"][0]["lat"], 6), round(p["coordinates"][0]["lon"], 6)
                f["pin"] = "photo"
            keep.append(f)
    return keep


def spread(photos: list[dict], per: int = PER_DECADE, most: int = MAX_FILES_PER_CITY) -> list[dict]:
    """At most `per` photos a decade, placed photos first, so every era of the city shows up."""
    by_dec: dict[str, list[dict]] = {}
    for p in photos:
        if p["dec"] in DECADES:
            by_dec.setdefault(p["dec"], []).append(p)
    out = []
    for dec in sorted(by_dec):
        group = sorted(by_dec[dec], key=lambda p: ("lat" not in p and not p.get("place"), p.get("y") or 0))
        out += group[:per]
    return out[:most]


def place_coords(places: set[str]) -> dict[str, tuple[float, float]]:
    """Coordinates for 'Hagia Sophia' via Category:Hagia Sophia -> its Wikidata item -> P625."""
    items: dict[str, str] = {}
    names = sorted(places)
    for i in range(0, len(names), 50):
        d = call(COMMONS, action="query", prop="pageprops", ppprop="wikibase_item",
                 titles="|".join(f"Category:{n}" for n in names[i:i + 50]))
        for p in d.get("query", {}).get("pages", {}).values():
            q = p.get("pageprops", {}).get("wikibase_item")
            if q:
                items[p["title"][9:]] = q
    def lookup(qids: list[str]) -> tuple[dict[str, tuple[float, float]], dict[str, str]]:
        """P625 for each item; for category items, their 'category's main topic' (P301) to follow."""
        found, topic = {}, {}
        for i in range(0, len(qids), 50):
            d = call(WIKIDATA, action="wbgetentities", ids="|".join(qids[i:i + 50]), props="claims")
            for q, e in d.get("entities", {}).items():
                claims = e.get("claims", {})
                c = (claims.get("P625") or [{}])[0].get("mainsnak", {}).get("datavalue", {}).get("value")
                if c and "latitude" in c:
                    found[q] = (round(c["latitude"], 6), round(c["longitude"], 6))
                t = (claims.get("P301") or [{}])[0].get("mainsnak", {}).get("datavalue", {}).get("value", {})
                if not c and isinstance(t, dict) and t.get("id"):
                    topic[q] = t["id"]
        return found, topic

    # Commons categories usually link to a "Wikimedia category" item; its main topic holds the coordinates
    by_q, topic = lookup(sorted(set(items.values())))
    more, _ = lookup(sorted(set(topic.values())))
    coords: dict[str, tuple[float, float]] = {}
    for name, q in items.items():
        if q in by_q:
            coords[name] = by_q[q]
        elif topic.get(q) in more:
            coords[name] = more[topic[q]]
    return coords


def person_cats(cats: set[str]) -> set[str]:
    """Categories about a person (Wikidata: instance of human), except the photographers who took the pictures."""
    cats = {c for c in cats if not re.search(r"photograph|studio|atelier", c, re.I)}
    base = {c: re.sub(r"\s+in (the )?(1[89]\d0s|1[89]\d\d)$", "", c) for c in cats}
    items: dict[str, str] = {}
    names = sorted(set(base.values()))
    for i in range(0, len(names), 50):
        d = call(COMMONS, action="query", prop="pageprops", ppprop="wikibase_item", titles="|".join(f"Category:{n}" for n in names[i:i + 50]))
        for pg in d.get("query", {}).get("pages", {}).values():
            q = pg.get("pageprops", {}).get("wikibase_item")
            if q:
                items[pg["title"][9:]] = q

    def kinds(qids: list[str]) -> tuple[dict[str, list[str]], dict[str, str]]:
        out, topic = {}, {}
        for i in range(0, len(qids), 50):
            d = call(WIKIDATA, action="wbgetentities", ids="|".join(qids[i:i + 50]), props="claims")
            for q, e in d.get("entities", {}).items():
                cl = e.get("claims", {})
                out[q] = [((c.get("mainsnak") or {}).get("datavalue") or {}).get("value", {}).get("id") for c in cl.get("P31", [])]
                t = (cl.get("P301") or [{}])[0].get("mainsnak", {}).get("datavalue", {}).get("value", {})
                if isinstance(t, dict) and t.get("id"):
                    topic[q] = t["id"]
        return out, topic

    by_q, topic = kinds(sorted(set(items.values())))
    more, _ = kinds(sorted(set(topic.values())))
    human = {c for c, q in items.items() if "Q5" in by_q.get(q, []) or "Q5" in more.get(topic.get(q), [])}
    return {c for c, b in base.items() if b in human}


# Once shows streets and buildings from outside. Interiors (a mosque's prayer hall, a palace salon, a museum room)
# are recognised by their title, caption or categories, in the languages old captions are written in.
INTERIOR = re.compile(r"\b(interiors?|interior of|inside|indoors?|inneres|innenansicht|innenraum|interieur|intérieur|interno|interni|"
                      r"iç ?mekân|iç ?mekan|içi\b|içeriden|throne room|taht odası|reception room|salon|salle|saal|mihrab|minbar|minber|mimber|"
                      r"chandelier|avize|altar|nave|apse|apsis|choir stalls|staircase|stairwell|merdiveni|corridor|koridor|ceiling|tavan|"
                      r"mosaics? (in|of) the|kubbe içi|dome interior|harem room|library room|ballroom|dining room|bedroom|hall of mirrors)\b", re.I)


def indoors(p: dict) -> bool:
    return bool(INTERIOR.search(" ".join([p.get("title", ""), p.get("name", ""), p.get("desc", "")[:300], *p.get("cats", [])])))


# The same photograph often reaches Commons several times, scanned by different archives under different names.
# A difference hash of a small grey thumbnail recognises the copies; the best one is kept (pinned, dated, larger).
HASHES = CACHE / "dhash.json"


def dhash(url: str) -> int | None:
    from io import BytesIO
    from PIL import Image
    small = re.sub(r"/(\d+)px-([^/]+)$", r"/120px-\2", url)
    for attempt in range(3):
        try:
            data = urllib.request.urlopen(urllib.request.Request(small, headers=UA), timeout=30).read()
            img = Image.open(BytesIO(data)).convert("L").resize((9, 8))
            px = list(img.getdata())
            return sum(1 << i for i in range(64) if px[(i // 8) * 9 + i % 8] > px[(i // 8) * 9 + i % 8 + 1])
        except Exception:
            time.sleep(2 * (attempt + 1))
    return None


def dedupe(photos: list[dict]) -> list[dict]:
    from concurrent.futures import ThreadPoolExecutor
    known = json.loads(HASHES.read_text("utf-8")) if HASHES.exists() else {}
    todo = [p for p in photos if known.get(p["title"]) is None]
    # four at a time: a new connection per thumbnail is slow on its own, and Commons is fine with a few in parallel
    with ThreadPoolExecutor(4) as pool:
        for p, h in zip(todo, pool.map(lambda q: dhash(q["th"]), todo)):
            known[p["title"]] = h
    CACHE.mkdir(exist_ok=True)
    HASHES.write_text(json.dumps(known), "utf-8")
    best = sorted(photos, key=lambda p: ("lat" not in p, not p.get("y"), -(p.get("w") or 0) * (p.get("h") or 0)))
    kept, seen = [], []
    for p in best:
        h = known.get(p["title"])
        if h is not None and any(bin(h ^ o).count("1") <= 6 for o in seen):
            continue
        if h is not None:
            seen.append(h)
        kept.append(p)
    order = {id(p): i for i, p in enumerate(photos)}
    return sorted(kept, key=lambda p: order[id(p)])


def clean_city(city: dict) -> tuple[int, int]:
    """Interiors and repeated photos out of a city collected before these rules."""
    path = PUB / "city" / f"{city['slug']}.json"
    photos = json.loads(path.read_text("utf-8"))
    for i in range(0, len(photos), 50):
        d = call(COMMONS, action="query", titles="|".join(p["title"] for p in photos[i:i + 50]), prop="categories", clshow="!hidden", cllimit="max")
        cats = {pg["title"]: [c["title"][9:] for c in pg.get("categories", [])] for pg in d.get("query", {}).get("pages", {}).values()}
        for p in photos[i:i + 50]:
            p["cats"] = cats.get(p["title"], [])
    inside = [p for p in photos if indoors(p)]
    photos = [p for p in photos if not indoors(p)]
    n = len(photos)
    photos = dedupe(photos)
    for p in photos:
        p.pop("cats", None)
    path.write_text(json.dumps(photos, ensure_ascii=False, separators=(",", ":")), "utf-8")
    return len(inside), n - len(photos)


def clean_old() -> None:
    state = json.loads(STATE.read_text("utf-8")) if STATE.exists() else {"done": [], "empty": []}
    done = set(state.setdefault("clean1", []))
    index = json.loads((PUB / "cities.json").read_text("utf-8")) if (PUB / "cities.json").exists() else []
    for c in [c for c in index if c["slug"] not in done and not c.get("group")][:REPIN_PER_RUN]:
        inside, twice = clean_city(c)
        photos = json.loads((PUB / "city" / f"{c['slug']}.json").read_text("utf-8"))
        c["n"], c["pins"] = len(photos), sum(1 for p in photos if "lat" in p)
        state["clean1"].append(c["slug"])
        print(f"  {c['name']}: {inside} interiors and {twice} repeated photos out, {c['n']} left", flush=True)
        (PUB / "cities.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")), "utf-8")
        STATE.write_text(json.dumps(state, ensure_ascii=False), "utf-8")


def without_people(photos: list[dict]) -> list[dict]:
    people = person_cats({c for p in photos for c in p.get("cats", [])})
    return [p for p in photos if not any(c in people or PEOPLE_CAT.search(c) for c in p.get("cats", []))]


def place_name(cat: str) -> str:
    """'Rue du Pont-Neuf (Paris)' -> 'Rue du Pont-Neuf', 'Grand Bazaar, Istanbul' -> 'Grand Bazaar'."""
    return re.sub(r"\s*\([^)]*\)$", "", re.sub(r",\s*[^,]+$", "", cat)).strip() or cat


def pin(photos: list[dict], city: dict) -> None:
    """Coordinates for photos without their own: from a 'Place in the 1950s' sub-category, else from a place named in
    the photo's own categories (a street, a square, a quarter) that has coordinates on Wikidata."""
    cands = {p["place"] for p in photos if p.get("place") and "lat" not in p}
    for p in photos:
        if "lat" not in p:
            cands.update(c for c in p.get("cats", []) if len(c) >= 4 and re.search("[a-z]", c) and not NOT_PLACE.search(c) and c != city["name"])
    coords = place_coords(cands)
    for p in photos:
        if "lat" not in p:
            if p.get("place") in coords:
                p["lat"], p["lon"] = coords[p["place"]]
                p["pin"] = "place"
            else:
                hit = next((c for c in p.get("cats", []) if c in coords and near(*coords[c], city["lat"], city["lon"], 60)), None)
                if hit:
                    p["lat"], p["lon"] = coords[hit]
                    p["pin"] = "place"
                    p.setdefault("place", place_name(hit))
        # a pin far outside the city is a mistake in the data; keep the photo, drop the pin
        if "lat" in p and not near(p["lat"], p["lon"], city["lat"], city["lon"], 60):
            for k in ("lat", "lon", "pin"):
                p.pop(k, None)


# a city, a country or an empire is not a place in the city to pin a photo on
NOT_LANDMARK = {"Q515", "Q1549591", "Q5119", "Q1637706", "Q200250", "Q6256", "Q3624078", "Q3024240", "Q48349", "Q1620908",
                "Q1250464", "Q15284", "Q1093829", "Q148837", "Q2264924", "Q7275", "Q133442", "Q1307214", "Q82794", "Q107390"}


def landmarks(city: dict, km: int = 20) -> list[tuple[re.Pattern, str, float, float]]:
    """Notable places around the city with coordinates and their names in several languages, longest names first."""
    q = f"""SELECT ?item ?name ?coord ?type ?en ?tr WHERE {{
      SERVICE wikibase:around {{ ?item wdt:P625 ?coord. bd:serviceParam wikibase:center "Point({city['lon']} {city['lat']})"^^geo:wktLiteral .
        bd:serviceParam wikibase:radius "{km}" . }}
      ?item wikibase:sitelinks ?links. FILTER(?links >= 4)
      OPTIONAL {{ ?item wdt:P31 ?type }}
      OPTIONAL {{ ?item rdfs:label ?en FILTER(LANG(?en) = "en") }}
      OPTIONAL {{ ?item rdfs:label ?tr FILTER(LANG(?tr) = "tr") }}
      {{ ?item rdfs:label ?name }} UNION {{ ?item skos:altLabel ?name }}
      FILTER(LANG(?name) IN ("en", "tr", "fr", "de", "nl", "it"))
    }}"""
    url = "https://query.wikidata.org/sparql?" + urllib.parse.urlencode({"query": q, "format": "json"})
    try:
        rows = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read())["results"]["bindings"]
    except Exception:
        return []
    city_names = re.compile(EXTRA.get(city["name"], {}).get("names", re.escape(city["name"])), re.I)
    items: dict[str, dict] = {}
    for r in rows:
        # the name shown for the place, whichever language matched: English, else Turkish, else the matched name
        it = items.setdefault(r["item"]["value"], {"names": set(), "types": set(), "coord": r["coord"]["value"],
                                                   "label": (r.get("en") or r.get("tr") or {}).get("value", "")})
        it["names"].add(r["name"]["value"].strip())
        if "type" in r:
            it["types"].add(r["type"]["value"].rsplit("/", 1)[-1])
    out, seen = [], set()
    for it in items.values():
        # the city itself under any of its names ("Constantinople", "Istanboel"), and countries, empires, districts
        if it["types"] & NOT_LANDMARK or any(city_names.fullmatch(n) for n in it["names"]):
            continue
        lon, lat = map(float, re.findall(r"-?[\d.]+", it["coord"])[:2])
        for name in it["names"]:
            # short or generic names ("Bridge", "Pera") match too much; long ones are treaties and the like
            if not 7 <= len(name) <= 50 or name.lower() in seen or re.search(r"district|province|metropolitan|municipality|il[cç]esi|\bili\b|empire|rijk|reich|empire|convention", name, re.I):
                continue
            seen.add(name.lower())
            out.append((re.compile(r"(?<!\w)" + re.escape(name).replace(r"\ ", r"[\s-]+") + r"(?!\w)", re.I), it["label"] or name, round(lat, 6), round(lon, 6)))
    out.sort(key=lambda x: -len(x[1]))
    return out


def relabel(photos: list[dict], city: dict) -> int:
    """Photos pinned by name before places had one name each ("Galatabrug"): give them the place's own name."""
    marks, n = landmarks(city), 0
    for p in photos:
        if p.get("pin") != "name" or not p.get("place"):
            continue
        hit = next((m for m in marks if m[0].fullmatch(p["place"])), None)
        if hit and hit[1] != p["place"]:
            p["place"] = hit[1]
            n += 1
    return n


def pin_by_name(photos: list[dict], city: dict) -> int:
    """Pin a photo whose title names a landmark ("Galata Bridge", "Süleymaniye Mosque"); its caption only if the title names none."""
    marks, n = landmarks(city), 0
    for p in photos:
        if "lat" in p:
            continue
        for text in (p.get("name", "") + " " + p["title"][5:], p.get("desc", "")[:200]):
            hit = next((m for m in marks if m[0].search(text)), None)
            if hit:
                p["lat"], p["lon"], p["pin"] = hit[2], hit[3], "name"
                p.setdefault("place", hit[1])
                n += 1
                break
    return n


def repin(city: dict) -> int:
    """For a city collected before these rules: read every photo's categories, drop people photos, pin what we can."""
    path = PUB / "city" / f"{city['slug']}.json"
    photos = json.loads(path.read_text("utf-8"))
    for i in range(0, len(photos), 50):
        d = call(COMMONS, action="query", titles="|".join(p["title"] for p in photos[i:i + 50]), prop="categories", clshow="!hidden", cllimit="max")
        cats = {pg["title"]: [c["title"][9:] for c in pg.get("categories", [])] for pg in d.get("query", {}).get("pages", {}).values()}
        for p in photos[i:i + 50]:
            p["cats"] = cats.get(p["title"], [])
    n = len(photos)
    photos = [p for p in without_people(photos) if not PEOPLE.search(p["title"] + " " + p.get("name", "") + " " + p.get("desc", ""))]
    print(f"    {city['name']}: {n - len(photos)} people photos removed", flush=True)
    for p in photos:
        if p.get("place") and (NOT_PLACE.search(p["place"]) or PEOPLE_CAT.search(p["place"])):
            del p["place"]
    before = sum(1 for p in photos if "lat" in p)
    pin(photos, city)
    for p in photos:
        p.pop("cats", None)
    path.write_text(json.dumps(photos, ensure_ascii=False, separators=(",", ":")), "utf-8")
    return sum(1 for p in photos if "lat" in p) - before


def near(a_lat, a_lon, b_lat, b_lon, km: float) -> bool:
    return abs(a_lat - b_lat) < km / 111 and abs(a_lon - b_lon) < km / 60


def build_index() -> None:
    """Small files the map needs up front: every pinned photo, and the named places for search."""
    cities = json.loads((PUB / "cities.json").read_text("utf-8")) if (PUB / "cities.json").exists() else []
    pins, places = [], {}
    for ci, c in enumerate(cities):
        path = PUB / "city" / f"{c['slug']}.json"
        if not path.exists():
            continue
        photos = json.loads(path.read_text("utf-8"))
        # the cover of the city's card: an early, wide street photo that has a place on the map
        wide = [p for p in photos if "lat" in p and p.get("place") and (p.get("w") or 0) > (p.get("h") or 1)]
        if wide:
            # around 1910: old enough to surprise, late enough to be a sharp street photograph rather than a print
            c["hero"] = min(wide, key=lambda p: abs((p.get("y") or int(p["dec"][:4]) + 5) - 1910))["th"]
        for pi, p in enumerate(photos):
            if "lat" in p:
                pins.append([p["lat"], p["lon"], ci, pi])
            if p.get("place") and "lat" in p:
                key = (p["place"], c["slug"])
                e = places.setdefault(key, {"n": p["place"], "c": c["slug"], "lat": p["lat"], "lon": p["lon"], "k": 0})
                e["k"] += 1
    (PUB / "cities.json").write_text(json.dumps(cities, ensure_ascii=False, separators=(",", ":")), "utf-8")
    (PUB / "pins.json").write_text(json.dumps({"cities": [c["slug"] for c in cities], "pins": pins}, separators=(",", ":")), "utf-8")
    (PUB / "places.json").write_text(json.dumps(sorted(places.values(), key=lambda e: -e["k"]), ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"index: {len(pins)} pins, {len(places)} named places", flush=True)


def run() -> None:
    PUB.mkdir(parents=True, exist_ok=True)
    (PUB / "city").mkdir(exist_ok=True)
    STATE.parent.mkdir(exist_ok=True)
    state = json.loads(STATE.read_text("utf-8")) if STATE.exists() else {"done": [], "empty": []}
    index = {c["slug"]: c for c in json.loads((PUB / "cities.json").read_text("utf-8"))} if (PUB / "cities.json").exists() else {}
    todo = [c for c in cities() if c["name"] not in state["done"] and c["name"] not in state["empty"]][:MAX_CITIES]
    print(f"{len(state['done'])} cities done, {len(state['empty'])} without photos, this run: {len(todo)}", flush=True)

    for c in todo:
        raw = collect(c["name"])
        photos = spread(dedupe(without_people(describe(raw)))) if raw else []
        if len(photos) < MIN_FILES:
            state["empty"].append(c["name"])
            print(f"  {c['name']}: {len(photos)} usable, skipped", flush=True)
            STATE.write_text(json.dumps(state, ensure_ascii=False), "utf-8")
            continue
        pin(photos, c)
        photos.sort(key=lambda p: (p["dec"], p.get("y") or 0))
        s = slug(c["name"])
        out = [{k: p[k] for k in ("title", "th", "w", "h", "dec", "y", "place", "lat", "lon", "pin", "lic", "by", "name", "desc", "src") if k in p}
               for p in photos]
        (PUB / "city" / f"{s}.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), "utf-8")
        decs = sorted({p["dec"] for p in photos})
        index[s] = {"slug": s, "name": c["name"], "cc": c["cc"], "lat": c["lat"], "lon": c["lon"], "n": len(photos),
                    "pins": sum(1 for p in photos if "lat" in p), "from": decs[0], "to": decs[-1]}
        state["done"].append(c["name"])
        state.setdefault("checked5", []).append(s)
        print(f"  {c['name']}: {len(photos)} photos, {index[s]['pins']} with a pin, {decs[0]}-{decs[-1]}", flush=True)
        (PUB / "cities.json").write_text(json.dumps(sorted(index.values(), key=lambda x: -x["n"]), ensure_ascii=False, separators=(",", ":")), "utf-8")
        STATE.write_text(json.dumps(state, ensure_ascii=False), "utf-8")


def repin_old() -> None:
    STATE.parent.mkdir(exist_ok=True)
    state = json.loads(STATE.read_text("utf-8")) if STATE.exists() else {"done": [], "empty": []}
    done = set(state.setdefault("checked5", []))
    index = json.loads((PUB / "cities.json").read_text("utf-8")) if (PUB / "cities.json").exists() else []
    # towns gathered country by country (harvest_nl, harvest_tr) are cleaned by their own scripts
    for c in [c for c in index if c["slug"] not in done and not c.get("group")][:REPIN_PER_RUN]:
        gained = repin(c)
        photos = json.loads((PUB / "city" / f"{c['slug']}.json").read_text("utf-8"))
        c["pins"] = sum(1 for p in photos if "lat" in p)
        c["n"] = len(photos)
        state["checked5"].append(c["slug"])
        if c["n"] < MIN_FILES:   # mostly people, not the place: the city goes until better photos turn up
            (PUB / "city" / f"{c['slug']}.json").unlink()
            index = [x for x in index if x["slug"] != c["slug"]]
            state["empty"].append(c["name"])
            print(f"  {c['name']}: only {c['n']} place photos left, city removed", flush=True)
        else:
            decs = sorted({p["dec"] for p in photos})
            c["from"], c["to"] = decs[0], decs[-1]
            print(f"  {c['name']}: {gained} more photos pinned from their own categories ({c['pins']} in all)", flush=True)
        (PUB / "cities.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")), "utf-8")
        STATE.write_text(json.dumps(state, ensure_ascii=False), "utf-8")


def add_extra() -> None:
    """Once per city in EXTRA (and again when its sources change): add the photos from its other sources."""
    state = json.loads(STATE.read_text("utf-8")) if STATE.exists() else {"done": [], "empty": []}
    index = json.loads((PUB / "cities.json").read_text("utf-8")) if (PUB / "cities.json").exists() else []
    known = {c["name"]: c for c in index}
    for name, conf in EXTRA.items():
        key = f"{name}:{len(conf['sources'])}:{len(conf.get('albums', []))}:{len(conf.get('search', []))}"
        if key in state.setdefault("extra", []) or name not in known:
            continue
        c = known[name]
        path = PUB / "city" / f"{c['slug']}.json"
        old = json.loads(path.read_text("utf-8"))
        have = {p["title"] for p in old}
        new = dedupe([p for p in without_people(in_city(describe([f for f in collect_extra(name) if f["title"] not in have]), name))])
        pin(new, c)
        pin_by_name(old + new, c)
        photos = spread(old + new, PER_DECADE_EXTRA, MAX_FILES_EXTRA)
        photos.sort(key=lambda p: (p["dec"], p.get("y") or 0))
        out = [{k: p[k] for k in ("title", "th", "w", "h", "dec", "y", "place", "lat", "lon", "pin", "lic", "by", "name", "desc", "src") if k in p}
               for p in photos]
        path.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), "utf-8")
        decs = sorted({p["dec"] for p in out})
        c.update({"n": len(out), "pins": sum(1 for p in out if "lat" in p), "from": decs[0], "to": decs[-1]})
        state["extra"].append(key)
        print(f"  {name}: {len(new)} photos from other sources, {c['n']} in all, {c['pins']} with a pin", flush=True)
        (PUB / "cities.json").write_text(json.dumps(sorted(index, key=lambda x: -x["n"]), ensure_ascii=False, separators=(",", ":")), "utf-8")
        STATE.write_text(json.dumps(state, ensure_ascii=False), "utf-8")


if __name__ == "__main__":
    run()
    repin_old()
    add_extra()
    clean_old()
    build_index()
