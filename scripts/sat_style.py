"""The map: satellite from afar, a sharp street map up close, one fading into the other.

Far out it is Sentinel-2 cloudless 2016 by EOX (CC BY 4.0, free, no key), about 10 m a pixel: lovely for a country,
soft for a street. Free imagery sharper than that does not exist under a licence an ad-funded site can use, so
between FADE_FROM and FADE_TO the streets, buildings and water of OpenFreeMap (OpenStreetMap data) fade in over it,
in dark earth colours that sit with the imagery, while the imagery fades to a faint texture underneath. There is no
moment where one map is swapped for another.
Built from public/paper.json (scripts/paper_style.py) so the vector layers stay Liberty's. Writes public/sat.json.

    python scripts/sat_style.py
"""

import json
import re
from pathlib import Path

PUB = Path(__file__).resolve().parent.parent / "public"
FADE_FROM, FADE_TO = 11.5, 13.8

# vector layers that fade in close up, and their colours
FILL = [(r"^water$", "#16252e"), (r"^park$|^landcover_(wood|grass)$", "#232619"), (r"^landuse_residential$", "#26211a"),
        (r"^building$", "#4b4034")]
LINE = [(r"^waterway_(river|other)$", "#1d3340"), (r"(road|bridge)_motorway(_link)?$", "#9c8158"),
        (r"(road|bridge)_trunk_primary$", "#8a765a"), (r"(road|bridge)_secondary_tertiary$", "#6e6250"),
        (r"(road|bridge)_(minor|street|link|service_track)$", "#4d453a"), (r"(road|bridge)_path_pedestrian$", "#433c32")]
# always there: borders and names, light on dark
LABELS = re.compile(r"^(boundary_[23]|water_name_point_label|highway-name-(major|minor)|label_(village|town|city|city_capital|country_[123]))$")
NAME = ["coalesce", ["get", "name:tr"], ["get", "name:latin"], ["get", "name"]]


def fade(lo=0.0, hi=1.0):
    return ["interpolate", ["linear"], ["zoom"], FADE_FROM, lo, FADE_TO, hi]


def colour(pats, lid):
    return next((c for p, c in pats if re.search(p, lid)), None)


def main() -> None:
    paper = json.loads((PUB / "paper.json").read_text("utf-8"))
    layers = [
        {"id": "background", "type": "background", "paint": {"background-color": "#1f1b16"}},
        {"id": "sat", "type": "raster", "source": "sat",
         "paint": {"raster-saturation": -0.08, "raster-contrast": 0.06, "raster-opacity": fade(1, 0.22)}},
    ]
    labels = []
    for src in paper["layers"]:
        l = json.loads(json.dumps(src))
        lid = l["id"]
        paint, layout = l.setdefault("paint", {}), l.setdefault("layout", {})
        if LABELS.match(lid):
            if l["type"] == "line":
                paint.update({"line-color": "#ffffff", "line-opacity": 0.5})
            else:
                layout["text-field"] = NAME
                paint.update({"text-color": "#fbf6ec", "text-halo-color": "rgba(10, 8, 6, 0.85)", "text-halo-width": 1.6, "text-halo-blur": 0.4})
                paint.pop("icon-opacity", None)
                layout.pop("icon-image", None)
                if lid.startswith("highway-name"):
                    paint["text-color"] = "#e9dcc3"
            labels.append(l)
            continue
        if l["type"] == "fill" and (c := colour(FILL, lid)):
            paint.pop("fill-pattern", None)
            paint.update({"fill-color": c, "fill-opacity": fade(), "fill-outline-color": "#6a5a47" if lid == "building" else c})
            l.pop("maxzoom", None)   # Liberty hands buildings to a 3D layer past 14; here they stay flat all the way in
            layers.append(l)
        elif l["type"] == "line" and not lid.endswith("_casing") and not lid.startswith("tunnel") and (c := colour(LINE, lid)):
            paint["line-color"] = c
            # the main roads show faintly over the imagery from afar; everything else only fades in close up
            paint["line-opacity"] = fade(0.35, 0.8) if re.search(r"motorway|trunk_primary", lid) else fade(0, 0.8)
            if "path" not in lid:
                paint.pop("line-dasharray", None)
            layers.append(l)
    style = {
        "version": 8,
        "name": "Once satellite",
        "glyphs": paper["glyphs"],
        "sprite": paper["sprite"],
        "sources": {
            "openmaptiles": paper["sources"]["openmaptiles"],
            "sat": {"type": "raster", "tileSize": 256, "maxzoom": 15,
                    "tiles": ["https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/{z}/{y}/{x}.jpg"],
                    "attribution": "Sentinel-2 cloudless 2016 by EOX (Copernicus Sentinel data 2016), CC BY 4.0"},
        },
        "layers": layers + labels,
    }
    (PUB / "sat.json").write_text(json.dumps(style, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"sat.json: {len(layers) + len(labels)} layers", flush=True)


if __name__ == "__main__":
    main()
