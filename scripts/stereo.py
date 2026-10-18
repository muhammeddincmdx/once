"""Stereo cards (two near-identical photos side by side on a printed mount) shown as one plain photo: the left image,
cut out of its mount. The cropped copies are served from public/img/stereo/; the credit still points at the
original on Commons. Which photos are stereo cards was decided by eye and is listed in data/stereo.json.

    python scripts/stereo.py        (after city_places.py)
"""

from __future__ import annotations

import hashlib
import json
import sys
import urllib.parse
import urllib.request
from io import BytesIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harvest as h  # noqa: E402

OUT = h.PUB.parent / "img" / "stereo"
LIST = h.ROOT / "data" / "stereo.json"


def crop_left(img):
    """The left photo of the pair: inside the left half, the run of rows and columns that is picture, not plain mount."""
    import numpy as np
    a = np.asarray(img.convert("L"), dtype=np.float32)
    half = a[:, : a.shape[1] // 2]
    def span(std, thr):
        """The widest unbroken run of picture: the printed label strip beside it is narrow and set apart by plain mount."""
        on = np.convolve(std > thr, np.ones(5) / 5, mode="same") > 0.5
        best, start = (0, len(std)), None
        for i, v in enumerate(list(on) + [False]):
            if v and start is None:
                start = i
            elif not v and start is not None:
                if i - start > best[1] - best[0] or best == (0, len(std)):
                    best = (start, i)
                start = None
        return best
    cols = half.std(axis=0)
    rows = half.std(axis=1)
    x0, x1 = span(cols, max(12.0, float(np.percentile(cols, 60)) * 0.45))
    y0, y1 = span(rows, max(12.0, float(np.percentile(rows, 60)) * 0.45))
    # a plain sky can break the run: when the cut looks too narrow or too low, take the usual place of the left photo
    hw, hh = half.shape[1], half.shape[0]
    if x1 - x0 < hw * 0.6:
        x0, x1 = int(hw * 0.06), int(hw * 0.97)
    if y1 - y0 < hh * 0.6:
        y0, y1 = int(hh * 0.07), int(hh * 0.93)
    # a little inside the found edge, so no sliver of mount or rounded corner remains
    mx, my = int((x1 - x0) * 0.03), int((y1 - y0) * 0.03)
    return img.crop((x0 + mx, y0 + my, x1 - mx, y1 - my))


def main() -> None:
    titles = set(json.loads(LIST.read_text("utf-8")))
    OUT.mkdir(parents=True, exist_ok=True)
    done = 0
    for f in (h.PUB / "city").glob("*.json"):
        photos = json.loads(f.read_text("utf-8"))
        changed = False
        for p in photos:
            if p["title"] not in titles:
                continue
            from PIL import Image
            card = p.get("stereo") or p["th"]
            data = urllib.request.urlopen(urllib.request.Request(card, headers=h.UA), timeout=60).read()
            img = crop_left(Image.open(BytesIO(data)).convert("RGB"))
            name = hashlib.md5(p["title"].encode("utf-8")).hexdigest()[:12] + ".jpg"
            img.save(OUT / name, quality=86)
            p["stereo"] = card               # the card itself, kept
            p["th"] = f"/img/stereo/{name}"
            p["w"], p["h"] = img.size
            changed = True
            done += 1
        if changed:
            f.write_text(json.dumps(photos, ensure_ascii=False, separators=(",", ":")), "utf-8")
    # the landmark pages (city_places.py writes them anew on every build, so this runs after it); a card cropped for the
    # city files is reused
    for f in (h.PUB / "t").glob("*/p/*.json"):
        photos = json.loads(f.read_text("utf-8"))
        changed = False
        for p in photos:
            if p["th"].startswith("/img/") or "File:" not in p.get("src", ""):
                continue
            title = "File:" + urllib.parse.unquote(p["src"].split("File:", 1)[1]).replace("_", " ")
            if title not in titles:
                continue
            name = hashlib.md5(title.encode("utf-8")).hexdigest()[:12] + ".jpg"
            if not (OUT / name).exists():
                from PIL import Image
                data = urllib.request.urlopen(urllib.request.Request(p["th"], headers=h.UA), timeout=60).read()
                crop_left(Image.open(BytesIO(data)).convert("RGB")).save(OUT / name, quality=86)
                done += 1
            p["th"] = f"/img/stereo/{name}"
            changed = True
        if changed:
            f.write_text(json.dumps(photos, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"{done} stereo cards cropped", flush=True)


if __name__ == "__main__":
    main()
