"""Turn the then-and-now pairs chosen by eye into the site's files.

cache/pairs.json holds every pair the finder lined up; cache/pairs_pick.json lists the ones checked by eye, with an
optional title and line of story:  [{"n": 3, "title": "...", "story": "..."}, ...]
For each one this fetches both pictures larger, warps the recent one onto the old one, crops both to the part they
share (no black edges), and writes public/pairs/<id>-then.jpg, <id>-now.jpg and public/data/pairs.json.

    python scripts/pairs_export.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harvest as h  # noqa: E402
from pairs_find import image  # noqa: E402

OUT = h.PUB.parent / "pairs"
BIG = 1600


def shared_box(mask):
    """Shrink the frame until it holds only pixels the warped picture covers: cut the side with most gaps first."""
    x0, y0, x1, y1 = 0, 0, mask.shape[1], mask.shape[0]
    while x1 - x0 > 50 and y1 - y0 > 50:
        m = mask[y0:y1, x0:x1]
        gaps = {"t": (m[0] == 0).mean(), "b": (m[-1] == 0).mean(), "l": (m[:, 0] == 0).mean(), "r": (m[:, -1] == 0).mean()}
        side, worst = max(gaps.items(), key=lambda kv: kv[1])
        if worst == 0:
            break
        step = 4
        if side == "t":
            y0 += step
        elif side == "b":
            y1 -= step
        elif side == "l":
            x0 += step
        else:
            x1 -= step
    return x0, y0, x1, y1


def main() -> None:
    import numpy as np
    import cv2
    pairs = {p["n"]: p for p in json.loads((h.CACHE / "pairs.json").read_text("utf-8"))}
    pick = json.loads((h.CACHE / "pairs_pick.json").read_text("utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    data = []
    for c in pick:
        p = pairs[c["n"]]
        oi, ni = image(p["old_th"], BIG), image(p["new_th"], BIG)
        if oi is None or ni is None:
            print(f"  {c['n']}: could not fetch", flush=True)
            continue
        # H maps recent@new_wh onto old@old_wh; rescale it to the sizes fetched now
        so = np.diag([oi.width / p["old_wh"][0], oi.height / p["old_wh"][1], 1])
        sn = np.diag([p["new_wh"][0] / ni.width, p["new_wh"][1] / ni.height, 1])
        H = so @ np.array(p["H"]) @ sn
        o = cv2.cvtColor(np.array(oi), cv2.COLOR_RGB2BGR)
        size = (o.shape[1], o.shape[0])
        warped = cv2.warpPerspective(cv2.cvtColor(np.array(ni), cv2.COLOR_RGB2BGR), H, size, flags=cv2.INTER_CUBIC)
        mask = cv2.warpPerspective(np.full(ni.size[::-1], 255, np.uint8), H, size, flags=cv2.INTER_NEAREST)
        mask = cv2.erode(mask, np.ones((5, 5), np.uint8))
        x0, y0, x1, y1 = shared_box(mask)
        if (x1 - x0) * (y1 - y0) < 0.35 * size[0] * size[1]:
            print(f"  {c['n']}: too little in common after cropping, skipped", flush=True)
            continue
        pid = f"{p['city']}-{c['n']}"
        cv2.imwrite(str(OUT / f"{pid}-then.jpg"), o[y0:y1, x0:x1], [cv2.IMWRITE_JPEG_QUALITY, 86])
        cv2.imwrite(str(OUT / f"{pid}-now.jpg"), warped[y0:y1, x0:x1], [cv2.IMWRITE_JPEG_QUALITY, 86])
        data.append({"id": pid, "city": p["city"], "w": x1 - x0, "h": y1 - y0, "lat": p["lat"], "lon": p["lon"],
                     "title": c.get("title") or h.strip_html(p["old_name"]), "story": c.get("story", ""),
                     "then": {"y": p["old_y"], "by": p["old_by"], "lic": p["old_lic"], "src": "https://commons.wikimedia.org/wiki/" + p["old"].replace(" ", "_")},
                     "now": {"y": p["new_y"], "by": p["new_by"], "lic": p["new_lic"], "src": p["new_src"]}})
        print(f"  {pid}: {x1 - x0}x{y1 - y0}", flush=True)
    (h.PUB / "pairs.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf-8")
    print(f"{len(data)} pairs written", flush=True)


if __name__ == "__main__":
    main()
