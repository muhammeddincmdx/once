"""Applies city_places.py's later rules to cities already built, without building them again:

    python scripts/prune_places.py            (every built world city; --dry only reports)

The Turkish cities were checked by eye photo by photo and are left as they are (the rule would take Ankara's War of
Independence Museum, the first parliament, whose old captions do not name the museum).

Drops the "landmarks" that are not places (not_a_place) and a museum's old photos of its collection (collection_item),
then writes places.json again: count, years, hero and play order. A landmark left with too few photos goes, as in
city_places.py. Their photos stay off the map: in_landmarks.json keeps them out of the spots.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import city_build as cb  # noqa: E402
import city_places as cp  # noqa: E402

T = ROOT / "public" / "data" / "t"


def prune(city: Path, dry: bool) -> None:
    places = json.loads((city / "places.json").read_text("utf-8"))
    keep, gone, photos_out = [], [], 0
    for x in places:
        f = city / "p" / f"{x['id']}.json"
        if cp.not_a_place(x["en"]):
            gone.append(x["en"])
            if not dry:
                f.unlink(missing_ok=True)
            continue
        rows = json.loads(f.read_text("utf-8"))
        stay = [i for i, r in enumerate(rows) if not cp.collection_item(x["en"], r.get("name"), r["y"])]
        if len(stay) < len(rows):
            photos_out += len(rows) - len(stay)
            rows2 = [rows[i] for i in stay]
            if len({cb.period(r["y"]) for r in rows2}) < cp.MIN_PERIODS or len(rows2) < 4:
                gone.append(x["en"])
                if not dry:
                    f.unlink(missing_ok=True)
                continue
            new = {old: k for k, old in enumerate(stay)}
            hero = x["hero"] if any(r["th"] == x["hero"] for r in rows2) else next((r for r in rows2 if r["y"] < 1930), rows2[0])["th"]
            x.update({"n": len(rows2), "from": rows2[0]["y"], "to": rows2[-1]["y"], "hero": hero,
                      "o": [new[i] for i in x["o"] if i in new]})
            if not dry:
                f.write_text(json.dumps(rows2, ensure_ascii=False, separators=(",", ":")), "utf-8")
        keep.append(x)
    if gone or photos_out:
        print(f"{city.name}: {len(gone)} not places ({'; '.join(gone)}), {photos_out} collection photos out")
    if not dry:
        (city / "places.json").write_text(json.dumps(keep, ensure_ascii=False, separators=(",", ":")), "utf-8")


if __name__ == "__main__":
    for d in sorted(T.iterdir()):
        if d.name.startswith("w-") and (d / "places.json").exists():
            prune(d, "--dry" in sys.argv)
