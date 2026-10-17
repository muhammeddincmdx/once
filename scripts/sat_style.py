"""The satellite map: Sentinel-2 cloudless 2016 by EOX (CC BY 4.0, free, no key) with borders, main roads and place
names from OpenFreeMap on top, drawn light on dark so they read over the ground.

Built from public/paper.json (scripts/paper_style.py) so the vector layers stay Liberty's. The imagery is about 10 m a
pixel, sharp to zoom 14 and soft by 15; the site stops zooming there, so the ground never changes under the photos.
Writes public/sat.json.

    python scripts/sat_style.py
"""

import json
import re
from pathlib import Path

PUB = Path(__file__).resolve().parent.parent / "public"
MAXZOOM = 15

KEEP = re.compile(r"^(boundary_[23]|road_motorway|road_trunk_primary|road_secondary_tertiary|highway-name-major|water_name_point_label|label_(village|town|city|city_capital|country_[123]))$")
# Turkish names where the map has them (Selanik, Halep), else the local name in Latin letters
NAME = ["coalesce", ["get", "name:tr"], ["get", "name:latin"], ["get", "name"]]


def main() -> None:
    paper = json.loads((PUB / "paper.json").read_text("utf-8"))
    layers = [
        {"id": "background", "type": "background", "paint": {"background-color": "#14110d"}},
        {"id": "sat", "type": "raster", "source": "sat", "paint": {"raster-saturation": -0.08, "raster-contrast": 0.06}},
    ]
    for l in paper["layers"]:
        if not KEEP.match(l["id"]):
            continue
        l = json.loads(json.dumps(l))
        paint, layout = l.setdefault("paint", {}), l.setdefault("layout", {})
        if l["type"] == "line":
            road = l["id"].startswith("road_")
            paint["line-color"] = "#f3e3c0" if road else "#ffffff"
            paint["line-opacity"] = 0.35 if road else 0.55
            if road:
                l["minzoom"] = max(l.get("minzoom", 0), 8)
        else:
            layout["text-field"] = NAME
            paint.update({"text-color": "#fbf6ec", "text-halo-color": "rgba(10, 8, 6, 0.85)", "text-halo-width": 1.6, "text-halo-blur": 0.4})
            paint.pop("icon-opacity", None)
            layout.pop("icon-image", None)
        layers.append(l)
    style = {
        "version": 8,
        "name": "Once satellite",
        "glyphs": paper["glyphs"],
        "sprite": paper["sprite"],
        "sources": {
            "openmaptiles": paper["sources"]["openmaptiles"],
            "sat": {"type": "raster", "tileSize": 256, "maxzoom": MAXZOOM,
                    "tiles": ["https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/{z}/{y}/{x}.jpg"],
                    "attribution": "Sentinel-2 cloudless 2016 by EOX (Copernicus Sentinel data 2016), CC BY 4.0"},
        },
        "layers": layers,
    }
    (PUB / "sat.json").write_text(json.dumps(style, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"sat.json: {len(layers)} layers", flush=True)


if __name__ == "__main__":
    main()
