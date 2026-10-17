"""Find then-and-now pairs that line up: an old photo and a recent free photo taken from (nearly) the same spot.

1. Candidates: for every old photo with a place on the map, the recent Commons photos taken within RADIUS metres of it
   (2005 or later, public domain / CC0 / CC BY / CC BY-SA, at least 1200 px wide, not interiors).
2. CLIP (open image model) ranks them by how alike they look to the old one: same subject, same framing.
3. LoFTR (kornia, Apache 2.0) matches points between the two despite a century of change; a homography fitted with
   MAGSAC tells whether they line up. A pair is kept only when enough points agree AND they are spread over a good
   part of the old picture (a single matching minaret is not a pair) AND the warp is a plausible change of viewpoint.
Results go to cache/pairs.json as they are found (a stopped run resumes), with cache/pairs/<n>.jpg
(old | recent warped onto old | half-and-half blend) to check by eye.

    python scripts/pairs_find.py istanbul paris lisbon ...
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path

os.environ.setdefault("USE_TF", "0")
os.environ.setdefault("TRANSFORMERS_NO_TF", "1")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import harvest as h  # noqa: E402

OUT = h.CACHE / "pairs"
STORE = h.CACHE / "pairs.json"
SEEN = h.CACHE / "pairs_seen.json"      # old photos already tried, so a resumed run skips them
RECENT = re.compile(r"\b(200[5-9]|201\d|202\d)\b")
RADIUS = 300            # metres around the old photo's pin
TRY = 7                 # recent photos per old one that go to the point matcher
MIN_INLIERS = 50
MIN_COVER = 0.05        # share of the old picture the agreeing points must span; the site zooms in to them
LONG = 960              # a standard Wikimedia thumbnail width (others are rendered on demand and slow)


def sized(url: str, w: int) -> str:
    return re.sub(r"/(\d+)px-([^/]+)$", rf"/{w}px-\2", url)


def image(url: str, width: int = LONG):
    from PIL import Image
    for w in (width, 960, 800):
        try:
            data = urllib.request.urlopen(urllib.request.Request(sized(url, w), headers=h.UA), timeout=60).read()
            return Image.open(BytesIO(data)).convert("RGB")
        except Exception:
            continue
    return None


def nearby(lat: float, lon: float) -> list[dict]:
    """Recent free photos taken within RADIUS metres, one API call."""
    d = h.call(h.COMMONS, action="query", generator="geosearch", ggscoord=f"{lat}|{lon}", ggsradius=str(RADIUS),
               ggsnamespace="6", ggslimit="100", prop="imageinfo", iiprop="url|size|extmetadata", iiurlwidth="330",
               iiextmetadatafilter="DateTimeOriginal|LicenseShortName|Artist")
    out = []
    for p in d.get("query", {}).get("pages", {}).values():
        ii = (p.get("imageinfo") or [{}])[0]
        m = ii.get("extmetadata") if isinstance(ii.get("extmetadata"), dict) else {}
        get = lambda k: h.strip_html((m.get(k) or {}).get("value", "") if isinstance(m.get(k), dict) else "")
        y = RECENT.search(get("DateTimeOriginal"))
        if (y and ii.get("thumburl") and h.FREE.match(get("LicenseShortName")) and not h.INTERIOR.search(p["title"])
                and ii.get("width", 0) >= 1200 and ii.get("width", 0) >= ii.get("height", 1) * 0.6):
            out.append({"title": p["title"], "th": ii["thumburl"].split("?")[0], "y": int(y.group(1)),
                        "lic": get("LicenseShortName"), "by": get("Artist")[:80], "src": ii.get("descriptionurl")})
    return out


def main(slugs: list[str]) -> None:
    import numpy as np
    import cv2
    import torch
    import kornia.feature as KF
    from transformers import CLIPModel, CLIPProcessor
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    clip = CLIPModel.from_pretrained("openai/clip-vit-base-patch32").to(dev).eval()
    proc = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")
    loftr = KF.LoFTR(pretrained="outdoor").to(dev).eval()

    def embed(imgs):
        with torch.no_grad():
            f = clip.get_image_features(**proc(images=imgs, return_tensors="pt").to(dev))
            return f / f.norm(dim=-1, keepdim=True)

    def gray(img, long=640):
        a = np.array(img.convert("L"))
        s = long / max(a.shape)
        a = cv2.resize(a, (int(a.shape[1] * s) // 8 * 8, int(a.shape[0] * s) // 8 * 8))
        return a, a.shape[1] / img.width, a.shape[0] / img.height

    def plausible(H, w, hh) -> bool:
        """The recent picture's frame, warped, must still be a convex, not wildly stretched quadrilateral."""
        c = cv2.perspectiveTransform(np.float32([[0, 0], [w, 0], [w, hh], [0, hh]])[None], H)[0]
        if not cv2.isContourConvex(c.astype(np.float32)):
            return False
        area = cv2.contourArea(c) / (w * hh)
        return 0.15 < area < 8

    results = json.loads(STORE.read_text("utf-8")) if STORE.exists() else []
    seen = set(json.loads(SEEN.read_text("utf-8"))) if SEEN.exists() else set()
    taken = {r["new"] for r in results}
    pool = ThreadPoolExecutor(16)
    OUT.mkdir(parents=True, exist_ok=True)
    for slug in slugs:
        olds = [p for p in json.loads((h.PUB / "city" / f"{slug}.json").read_text("utf-8"))
                if "lat" in p and (p.get("y") or 1999) <= 1960 and p["title"] not in seen]
        print(f"{slug}: {len(olds)} old photos to try", flush=True)
        found = 0
        for k, o in enumerate(olds):
            seen.add(o["title"])
            if k % 10 == 0:
                print(f"   {k} / {len(olds)}", flush=True)
                SEEN.write_text(json.dumps(sorted(seen), ensure_ascii=False), "utf-8")
            try:
                news = [x for x in nearby(o["lat"], o["lon"]) if x["title"] not in taken]
            except Exception:
                continue
            if not news:
                continue
            oi = image(o["th"])
            if oi is None:
                continue
            small = list(zip(news, pool.map(lambda x: image(x["th"], 330), news)))
            small = [(x, im) for x, im in small if im is not None]
            if not small:
                continue
            sims = (embed([oi]) @ embed([im for _, im in small]).T)[0].cpu().numpy()
            a, ax, ay = gray(oi)
            best = None
            order = [j for j in sims.argsort()[::-1][:TRY] if sims[j] >= 0.55]
            for j, ni in zip(order, pool.map(lambda j: image(small[j][0]["th"]), order)):
                x = small[j][0]
                if ni is None:
                    continue
                b, bx, by = gray(ni)
                with torch.no_grad():
                    r = loftr({"image0": torch.from_numpy(a)[None, None].float().to(dev) / 255,
                               "image1": torch.from_numpy(b)[None, None].float().to(dev) / 255})
                k0, k1, conf = r["keypoints0"].cpu().numpy(), r["keypoints1"].cpu().numpy(), r["confidence"].cpu().numpy()
                keep = conf > 0.3
                if keep.sum() < 25:
                    continue
                p0 = k0[keep] / [ax, ay]
                p1 = k1[keep] / [bx, by]
                H, mask = cv2.findHomography(p1, p0, cv2.USAC_MAGSAC, 6.0)
                if H is None:
                    continue
                inl = mask.ravel().astype(bool)
                cover = cv2.contourArea(cv2.convexHull(p0[inl].astype(np.float32))) / (oi.width * oi.height) if inl.sum() > 2 else 0
                ok = plausible(H, ni.width, ni.height)
                if inl.sum() >= 25:
                    print(f"      near miss: {int(inl.sum())} points over {cover:.0%}, {'plausible' if ok else 'implausible'}, clip {sims[j]:.2f}", flush=True)
                if inl.sum() < MIN_INLIERS or cover < MIN_COVER or not ok:
                    continue
                score = int(inl.sum()) * cover ** 0.5
                if best is None or score > best[0]:
                    q = p0[inl]
                    box = [round(float(q[:, 0].min()) / oi.width, 3), round(float(q[:, 1].min()) / oi.height, 3),
                           round(float(q[:, 0].max()) / oi.width, 3), round(float(q[:, 1].max()) / oi.height, 3)]
                    best = (score, int(inl.sum()), cover, x, ni, H, float(sims[j]), box)
            if not best:
                continue
            _, inl, cover, x, ni, H, sim, box = best
            n = len(results)
            o_arr = cv2.cvtColor(np.array(oi), cv2.COLOR_RGB2BGR)
            warped = cv2.warpPerspective(cv2.cvtColor(np.array(ni), cv2.COLOR_RGB2BGR), H, (o_arr.shape[1], o_arr.shape[0]))
            blend = cv2.addWeighted(o_arr, 0.5, warped, 0.5, 0)
            W, Hh = o_arr.shape[1], o_arr.shape[0]
            cv2.rectangle(blend, (int(box[0] * W), int(box[1] * Hh)), (int(box[2] * W), int(box[3] * Hh)), (0, 200, 255), 2)
            row = np.hstack([o_arr, warped, blend])
            cv2.imwrite(str(OUT / f"{n}.jpg"), cv2.resize(row, (row.shape[1] * 360 // row.shape[0], 360)), [cv2.IMWRITE_JPEG_QUALITY, 82])
            results.append({"n": n, "city": slug, "inliers": inl, "cover": round(cover, 3), "clip": round(sim, 3),
                            "old": o["title"], "old_th": o["th"], "old_y": o.get("y") or o["dec"], "old_by": o.get("by", ""),
                            "old_lic": o.get("lic", ""), "old_name": o.get("place") or o.get("name", ""), "lat": o["lat"], "lon": o["lon"],
                            "old_wh": [oi.width, oi.height], "new": x["title"], "new_th": x["th"], "new_y": x["y"],
                            "new_lic": x["lic"], "new_by": x["by"], "new_src": x["src"], "new_wh": [ni.width, ni.height], "H": H.tolist(), "box": box})
            taken.add(x["title"])
            found += 1
            STORE.write_text(json.dumps(results, ensure_ascii=False, indent=1), "utf-8")
            SEEN.write_text(json.dumps(sorted(seen), ensure_ascii=False), "utf-8")
            print(f"   pair {n}: {inl} points over {cover:.0%}, clip {sim:.2f}  {(o.get('place') or o['name'])[:40]}", flush=True)
        SEEN.write_text(json.dumps(sorted(seen), ensure_ascii=False), "utf-8")
        print(f"{slug}: {found} pairs line up", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
