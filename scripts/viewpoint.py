"""Where each old photo was taken from, and which way it looks.

The archive pins most photos on their subject (the mosque, the tower), not where the photographer stood, and almost
none record a direction. This finds the standpoint by matching the old photo against recent photos taken nearby whose
camera position is on record (phones save it): when the two show the same scene from the same spot, the old one was
taken from there too. The recent photos are only used for their position; they are never shown, so their licence
does not matter.

1. CLIP (open model, run locally) sorts out the views from high above (panoramas over the roofs, from towers and
   hills): they go to their own section, not on the street map.
2. For the rest, recent photos within RADIUS m (Commons geosearch, camera coordinates) are ranked by CLIP likeness
   and the best few matched point by point with LoFTR (kornia, Apache 2.0). A match needs MIN_INLIERS agreeing
   points spread over a fair part of the old picture.
3. The standpoint is the median of the matching photos' positions; the direction is from there to the subject.
Writes data/viewpoints.json and data/panoramas.json (applied by live.py), and cache/vp/<n>.jpg to check each match
by eye (old | recent warped onto it | blend).

    python scripts/viewpoint.py
"""

from __future__ import annotations

import json
import math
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

VIEWS = h.ROOT / "data" / "viewpoints.json"
PANOS = h.ROOT / "data" / "panoramas.json"
SEEN = h.CACHE / "vp_seen.json"
OUT = h.CACHE / "vp"
RADIUS = 700
TRY = 12
DEBUG = "--debug" in __import__("sys").argv
MIN_INLIERS = 40
MIN_COVER = 0.10
OLD_YEAR = re.compile(r"\b(1[89]\d\d|19[0-8]\d)\b")

PANO = ["a panoramic view over a city from a high viewpoint", "an aerial photograph of a town",
        "a view over the rooftops of a city", "a distant view of a town across the water", "a landscape seen from a hill"]
STREET = ["a photograph taken in a street", "a photograph of a building seen from the street", "a photograph of a mosque from nearby",
          "a photograph of a square", "a photograph of a fountain in a street", "a photograph of ruins seen from close by",
          "a photograph of a waterfront taken from the quay", "a photograph of a palace facade", "a photograph of a gate in a city wall"]


def sized(url: str, w: int) -> str:
    return re.sub(r"/(\d+)px-([^/]+)$", rf"/{w}px-\2", url)


def image(url: str, width: int = 960):
    from PIL import Image
    if url.startswith("/"):
        return Image.open(h.PUB.parent / url.lstrip("/")).convert("RGB")
    for w in (width, 960, 500):
        try:
            data = urllib.request.urlopen(urllib.request.Request(sized(url, w), headers=h.UA), timeout=60).read()
            return Image.open(BytesIO(data)).convert("RGB")
        except Exception:
            continue
    return None


def nearby(lat: float, lon: float) -> list[dict]:
    """Photos taken within RADIUS m, with the camera's position; old scans (dated before 1990) left out.
    The positions come in one call (up to 500); the pictures and dates 50 at a time, as Commons hands them out."""
    d = h.call(h.COMMONS, action="query", list="geosearch", gscoord=f"{lat}|{lon}", gsradius=str(RADIUS), gsnamespace="6", gslimit="500")
    at = {g["title"]: (g["lat"], g["lon"]) for g in d.get("query", {}).get("geosearch", []) if not h.INTERIOR.search(g["title"])}
    titles, out = list(at), []
    for i in range(0, len(titles), 50):
        d = h.call(h.COMMONS, action="query", titles="|".join(titles[i:i + 50]), prop="imageinfo", iiprop="url|extmetadata",
                   iiurlwidth="330", iiextmetadatafilter="DateTimeOriginal")
        for p in d.get("query", {}).get("pages", {}).values():
            ii = (p.get("imageinfo") or [{}])[0]
            m = ii.get("extmetadata") if isinstance(ii.get("extmetadata"), dict) else {}
            date = h.strip_html((m.get("DateTimeOriginal") or {}).get("value", "")) if isinstance(m.get("DateTimeOriginal"), dict) else ""
            if not ii.get("thumburl") or OLD_YEAR.search(date) or p["title"] not in at:
                continue
            out.append({"title": p["title"], "th": ii["thumburl"].split("?")[0], "lat": at[p["title"]][0], "lon": at[p["title"]][1]})
    return out


def bearing(a_lat, a_lon, b_lat, b_lon) -> float:
    r = math.pi / 180
    y = math.sin((b_lon - a_lon) * r) * math.cos(b_lat * r)
    x = math.cos(a_lat * r) * math.sin(b_lat * r) - math.sin(a_lat * r) * math.cos(b_lat * r) * math.cos((b_lon - a_lon) * r)
    return (math.atan2(y, x) / r + 360) % 360


def km(a_lat, a_lon, b_lat, b_lon) -> float:
    r = math.pi / 180
    x = (b_lon - a_lon) * r * math.cos((a_lat + b_lat) / 2 * r)
    return 6371 * math.hypot(x, (b_lat - a_lat) * r)


def main() -> None:
    import numpy as np
    import cv2
    import torch
    import kornia.feature as KF
    from transformers import CLIPModel, CLIPProcessor
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    clip = CLIPModel.from_pretrained("openai/clip-vit-base-patch32").to(dev).eval()
    proc = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")
    loftr = KF.LoFTR(pretrained="outdoor").to(dev).eval()
    pool = ThreadPoolExecutor(6)

    def embed(imgs):
        with torch.no_grad():
            f = clip.get_image_features(**proc(images=imgs, return_tensors="pt").to(dev))
            return f / f.norm(dim=-1, keepdim=True)
    with torch.no_grad():
        t = clip.get_text_features(**proc(text=PANO + STREET, return_tensors="pt", padding=True).to(dev))
        text = t / t.norm(dim=-1, keepdim=True)

    def gray(img, long=640):
        a = np.array(img.convert("L"))
        s = long / max(a.shape)
        a = cv2.resize(a, (int(a.shape[1] * s) // 8 * 8, int(a.shape[0] * s) // 8 * 8))
        return a, a.shape[1] / img.width, a.shape[0] / img.height

    def plausible(H, w, hh) -> bool:
        c = cv2.perspectiveTransform(np.float32([[0, 0], [w, 0], [w, hh], [0, hh]])[None], H)[0]
        return bool(cv2.isContourConvex(c.astype(np.float32))) and 0.05 < cv2.contourArea(c) / (w * hh) < 10

    views = json.loads(VIEWS.read_text("utf-8")) if VIEWS.exists() else {}
    panos = json.loads(PANOS.read_text("utf-8")) if PANOS.exists() else {}
    seen = set(json.loads(SEEN.read_text("utf-8"))) if SEEN.exists() else set()
    OUT.mkdir(parents=True, exist_ok=True)
    photos = [p for c in json.loads((h.PUB / "live" / "cities.json").read_text("utf-8"))
              for p in json.loads((h.PUB / "city" / f"{c['slug']}.json").read_text("utf-8"))]
    todo = [p for p in photos if p["title"] not in seen]
    if DEBUG:   # a few street-level photos of known places, nothing saved
        import random
        random.seed(3)
        todo = random.sample([p for p in photos if p.get("place") and "lat" in p], 6)
        views, panos, seen = {}, {}, set()
        globals().update(VIEWS=h.CACHE / "dbg_v.json", PANOS=h.CACHE / "dbg_p.json", SEEN=h.CACHE / "dbg_s.json")
    print(f"{len(todo)} photos to place", flush=True)
    for k, p in enumerate(todo):
        if k % 10 == 0:
            print(f"  {k} / {len(todo)}, {len(views)} placed, {len(panos)} panoramas", flush=True)
        seen.add(p["title"])
        oi = image(p["th"])
        if oi is None:
            continue
        oe = embed([oi])
        pr = (100 * oe @ text.T).softmax(dim=-1)[0].cpu().numpy()
        if pr[: len(PANO)].sum() > 0.55:
            panos[p["title"]] = round(float(pr[: len(PANO)].sum()), 2)
            continue
        if "lat" not in p:
            continue
        slat, slon = p.get("subj") or (p["lat"], p["lon"])   # the subject, wherever the pin stands now
        try:
            news = nearby(slat, slon)
        except Exception:
            continue
        if DEBUG:
            print(f"  -- {p['name'][:60]}: {len(news)} nearby", flush=True)
        small = [(x, im) for x, im in zip(news, pool.map(lambda x: image(x["th"], 330), news)) if im is not None]
        if not small:
            continue
        sims = (oe @ embed([im for _, im in small]).T)[0].cpu().numpy()
        order = [j for j in sims.argsort()[::-1][:TRY] if sims[j] >= 0.55]
        a, ax, ay = gray(oi)
        hits = []
        for j, ni in zip(order, pool.map(lambda j: image(small[j][0]["th"]), order)):
            if ni is None:
                continue
            b, bx, by = gray(ni)
            with torch.no_grad():
                r = loftr({"image0": torch.from_numpy(a)[None, None].float().to(dev) / 255,
                           "image1": torch.from_numpy(b)[None, None].float().to(dev) / 255})
            keep = r["confidence"].cpu().numpy() > 0.3
            if DEBUG:
                print(f"      {sims[j]:.2f} {int(keep.sum())} pts  {small[j][0]['title'][5:60]}", flush=True)
            if keep.sum() < MIN_INLIERS:
                continue
            p0 = r["keypoints0"].cpu().numpy()[keep] / [ax, ay]
            p1 = r["keypoints1"].cpu().numpy()[keep] / [bx, by]
            H, mask = cv2.findHomography(p1, p0, cv2.USAC_MAGSAC, 6.0)
            if H is None:
                continue
            inl = mask.ravel().astype(bool)
            if inl.sum() < MIN_INLIERS:
                continue
            cover = cv2.contourArea(cv2.convexHull(p0[inl].astype(np.float32))) / (oi.width * oi.height)
            if DEBUG:
                print(f"         -> {int(inl.sum())} agree, cover {cover:.2f}, plausible {plausible(H, ni.width, ni.height)}", flush=True)
            # a wide old view where the subject is small still counts when very many points agree on it
            if cover < (0.03 if inl.sum() >= 60 else MIN_COVER) or not plausible(H, ni.width, ni.height):
                continue
            hits.append((int(inl.sum()), cover, small[j][0], ni, H))
        if not hits:
            continue
        hits.sort(key=lambda x: -x[0] * x[1] ** 0.5)
        best = hits[0]
        # the standpoint: the best match, and any others that stood within 80 m of it
        near = [x for x in hits if km(x[2]["lat"], x[2]["lon"], best[2]["lat"], best[2]["lon"]) < 0.08]
        lat = float(np.median([x[2]["lat"] for x in near]))
        lon = float(np.median([x[2]["lon"] for x in near]))
        d = km(lat, lon, slat, slon)
        e = {"cam": [round(lat, 6), round(lon, 6)], "via": best[2]["title"], "pts": best[0], "cover": round(best[1], 2), "n": len(near)}
        if p.get("place") and 0.012 < d < 3:     # the subject is known and not under the photographer's feet
            e["dir"] = round(bearing(lat, lon, slat, slon))
        n = len(views)
        e["check"] = n
        views[p["title"]] = e
        o = cv2.cvtColor(np.array(oi), cv2.COLOR_RGB2BGR)
        warped = cv2.warpPerspective(cv2.cvtColor(np.array(best[3]), cv2.COLOR_RGB2BGR), best[4], (o.shape[1], o.shape[0]))
        row = np.hstack([o, warped, cv2.addWeighted(o, 0.5, warped, 0.5, 0)])
        cv2.imwrite(str(OUT / f"{n}.jpg"), cv2.resize(row, (row.shape[1] * 220 // row.shape[0], 220)), [cv2.IMWRITE_JPEG_QUALITY, 80])
        VIEWS.write_text(json.dumps(views, ensure_ascii=False, indent=1), "utf-8")
        PANOS.write_text(json.dumps(panos, ensure_ascii=False, indent=1), "utf-8")
        SEEN.write_text(json.dumps(sorted(seen), ensure_ascii=False), "utf-8")
    VIEWS.write_text(json.dumps(views, ensure_ascii=False, indent=1), "utf-8")
    PANOS.write_text(json.dumps(panos, ensure_ascii=False, indent=1), "utf-8")
    SEEN.write_text(json.dumps(sorted(seen), ensure_ascii=False), "utf-8")
    print(f"done: {len(views)} placed, {len(panos)} panoramas", flush=True)


if __name__ == "__main__":
    main()
