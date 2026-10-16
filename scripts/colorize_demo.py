"""Trial: a few old photos of one place, sharper and in colour, side by side with the originals.

Sharper: the large original scan from Commons instead of the 960 px copy the site shows now.
Colour: DDColor (Alibaba DAMO, Apache 2.0), run locally; it predicts the colour channels at 512 px and lays them over
the full-resolution greys, so the detail of the scan is kept.

    python scripts/colorize_demo.py istanbul 41.0256 28.9741 0.35 6
writes public/renk/<n>-old.jpg and <n>-new.jpg and public/renk/index.html
"""

from __future__ import annotations

import json
import os
import sys
import urllib.request
from pathlib import Path

os.environ.setdefault("USE_TF", "0")
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, "C:/md/tools/DDColor")
import harvest as h  # noqa: E402

OUT = h.PUB.parent / "renk"


def big(url: str, width: int = 2000) -> str:
    return h.re.sub(r"/(\d+)px-([^/]+)$", rf"/{width}px-\2", url)


def main(slug: str, lat: float, lon: float, radius: float, n: int) -> None:
    import cv2
    import numpy as np
    import torch
    from huggingface_hub import hf_hub_download
    from ddcolor import DDColor, ColorizationPipeline, build_ddcolor_model

    photos = [p for p in json.loads((h.PUB / "city" / f"{slug}.json").read_text("utf-8"))
              if "lat" in p and h.near(p["lat"], p["lon"], lat, lon, radius) and "upload.wikimedia.org" in p["th"]]
    # different spots and years rather than six of the same panorama
    seen, pick = set(), []
    for p in sorted(photos, key=lambda p: (p.get("y") or 0)):
        key = (round(p["lat"], 3), round(p["lon"], 3), p["dec"])
        if key in seen:
            continue
        seen.add(key)
        pick.append(p)
    pick = pick[:n]
    weights = hf_hub_download("piddnad/DDColor-models", "ddcolor_modelscope.pth")
    model = build_ddcolor_model(DDColor, model_path=weights, input_size=512, model_size="large")
    pipe = ColorizationPipeline(model, input_size=512)
    OUT.mkdir(parents=True, exist_ok=True)
    cards = []
    for k, p in enumerate(pick):
        data = None
        for w in (2400, 1600, 1280, 960):
            try:
                data = urllib.request.urlopen(urllib.request.Request(big(p["th"], w), headers=h.UA), timeout=60).read()
                break
            except Exception:
                continue
        if not data:
            continue
        img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        with torch.no_grad():
            col = pipe.process(img)
        cv2.imwrite(str(OUT / f"{k}-old.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 88])
        cv2.imwrite(str(OUT / f"{k}-new.jpg"), col, [cv2.IMWRITE_JPEG_QUALITY, 88])
        cards.append((k, p, img.shape[1], img.shape[0]))
        print(f"  {k}: {p['name'][:60]} ({img.shape[1]}x{img.shape[0]})", flush=True)
    page = "".join(f"""<figure><div class="ba" style="aspect-ratio:{w}/{hh}"><img src="{k}-old.jpg" alt=""><img class="new" src="{k}-new.jpg" alt="">
<input type="range" min="0" max="100" value="50" oninput="this.parentNode.style.setProperty('--cut', this.value + '%')"></div>
<figcaption><b>{p.get('y') or p['dec']}</b> {h.strip_html(p.get('place') or p['name'])} · {p['by']} · {p['lic']}</figcaption></figure>""" for k, p, w, hh in cards)
    (OUT / "index.html").write_text(f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>Once · renk denemesi</title>
<style>body{{margin:0;background:#120f0c;color:#f5eee2;font:15px system-ui,sans-serif}}main{{max-width:1100px;margin:0 auto;padding:20px;display:grid;gap:34px}}
h1{{font:400 28px Georgia,serif;margin:10px 0 0}}p{{color:#b9ad9a;margin:0}}figure{{margin:0}}.ba{{position:relative;width:100%;overflow:hidden;border-radius:6px;--cut:50%}}
.ba img{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}}.ba .new{{clip-path:inset(0 0 0 var(--cut))}}
.ba input{{position:absolute;inset:0;width:100%;height:100%;opacity:0;cursor:ew-resize;margin:0}}
.ba::after{{content:'';position:absolute;top:0;bottom:0;left:var(--cut);width:2px;background:#f5eee2;box-shadow:0 0 6px #000a;pointer-events:none}}
figcaption{{color:#b9ad9a;font-size:13px;margin-top:8px}}figcaption b{{color:#f5eee2;margin-right:6px}}</style>
<main><h1>Galata, renkli ve net</h1><p>Soldaki taramanın kendisi (büyük boy), sağdaki renklendirilmiş hali. Ortadaki çizgiyi kaydır.</p>{page}</main>""", "utf-8")


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], float(a[1]), float(a[2]), float(a[3]), int(a[4]))
