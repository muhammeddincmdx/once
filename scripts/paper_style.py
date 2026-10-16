"""Turn OpenFreeMap's Liberty style into Once's paper map: cream land, faded water, sepia roads, quiet labels.

The layers and their logic stay Liberty's (OpenMapTiles schema); only colours, fonts and a few layers change.
Writes public/paper.json, which the site loads instead of the Liberty URL.

    python scripts/paper_style.py
"""

import json
import re
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "public" / "paper.json"
UA = {"User-Agent": "once.mdworks.dev/1.0 (https://mdworks.dev/contact)"}

PAPER = "#efe6d3"
INK = "#4f3f2c"
HALO = "#efe6d3"
COLOURS = [  # (layer id pattern, paint property, colour), first match wins per property
    (r"^background$", "background-color", PAPER),
    (r"^water$", "fill-color", "#c3d0cc"),
    (r"^waterway", "line-color", "#b4c4c0"),
    (r"^park$|^landcover_(wood|grass)", "fill-color", "#dcd9bb"),
    (r"^park_outline$", "line-color", "#cfc9a6"),
    (r"^landuse_|^landcover_", "fill-color", "#e8dec8"),
    (r"^aeroway", "fill-color", "#e3d8c2"),
    (r"^aeroway", "line-color", "#d9ccb1"),
    (r"^building$", "fill-color", "#e1d3b6"),
    (r"^building$", "fill-outline-color", "#cdb894"),
    (r"casing", "line-color", "#c2a982"),
    (r"motorway|trunk_primary", "line-color", "#d6ae74"),
    (r"secondary_tertiary", "line-color", "#e5c797"),
    (r"minor|street|link|service_track", "line-color", "#f6eddb"),
    (r"path_pedestrian", "line-color", "#bfa77e"),
    (r"rail", "line-color", "#a3917a"),
    (r"boundary", "line-color", "#b19b7a"),
    (r"road_area_pattern", "fill-color", "#f3ead7"),
]
HIDE = re.compile(r"^natural_earth$|^building-3d$|^poi_|shield|one_way|^airport$|hatching")


def main() -> None:
    style = json.loads(urllib.request.urlopen(urllib.request.Request("https://tiles.openfreemap.org/styles/liberty", headers=UA), timeout=60).read())
    style["name"] = "Once paper"
    style["sources"] = {k: v for k, v in style["sources"].items() if k == "openmaptiles"}
    layers = []
    for layer in style["layers"]:
        lid = layer["id"]
        if HIDE.search(lid) or layer.get("source") == "ne2_shaded":
            continue
        paint = layer.setdefault("paint", {})
        done = set()
        for pattern, prop, colour in COLOURS:
            if prop in done or not re.search(pattern, lid):
                continue
            if prop in paint or prop in ("fill-outline-color",) and layer["type"] == "fill":
                paint[prop] = colour
                done.add(prop)
        if layer["type"] == "symbol":
            lay = layer.setdefault("layout", {})
            paint["text-color"] = INK if not lid.startswith("water") else "#6f8580"
            paint["text-halo-color"] = HALO
            paint["text-halo-width"] = 1.2
            # quarters, towns and water names in italic, like an old map
            if re.search(r"label_(other|village|town)|water_name|waterway", lid):
                lay["text-font"] = ["Noto Sans Italic"]
            lay.pop("icon-image", None)
        layers.append(layer)
    style["layers"] = layers
    OUT.write_text(json.dumps(style, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"{len(layers)} layers -> {OUT}")


if __name__ == "__main__":
    main()
