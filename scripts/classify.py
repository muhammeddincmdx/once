"""Look at every photo and keep only views of places: no documents, maps, drawings, interiors or portraits.

Titles and categories miss a lot (an album's title page, a scanned letter, a floor plan filed as a photo). This asks
CLIP, an open image model (OpenAI, MIT licence, run locally on the GPU if there is one), how well each thumbnail fits
a set of descriptions, and drops a photo when it fits the "not a place" ones better.

Results are cached in cache/clip.json by file title, so each photo is looked at once.

    python scripts/classify.py            # classify everything not seen yet, then drop what is not a place
    python scripts/classify.py --sample   # classify a few cities and write cache/clip_review.html to check by eye
"""

from __future__ import annotations

import json
import os
import sys

# PyTorch only: a broken TensorFlow install must not be loaded by transformers
os.environ.setdefault("USE_TF", "0")
os.environ.setdefault("TRANSFORMERS_NO_TF", "1")
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harvest as h  # noqa: E402

CACHE = h.CACHE / "clip.json"
MODEL = "openai/clip-vit-base-patch32"

PLACE = [
    "an old photograph of a street with houses", "an old photograph of buildings in a town", "an old photograph of a town square",
    "an old photograph of a harbour with boats", "an old photograph of a church seen from outside", "an old photograph of a mosque seen from outside",
    "an old photograph of a bridge over a river", "an old aerial photograph of a town", "an old photograph of a canal with houses",
    "an old photograph of a village and fields", "an old photograph of a castle or city walls", "an old photograph of a farmhouse",
    "an old postcard of a city view", "an old photograph of a monument in a park", "an old photograph of the facade of a house",
    "an old stereoscopic photograph of a street, two images side by side", "an old photograph of a landscape mounted on a card",
]
NOT_PLACE = [
    "a scanned page of text", "a page of a book", "a handwritten letter or document", "a printed form or certificate", "a newspaper page",
    "a map", "an architectural drawing", "a floor plan", "a technical drawing", "a painting", "an engraving or etching",
    "the interior of a room", "the inside of a church", "a portrait of a person", "a group of people posing for a photo",
    "a close-up of a carved decoration", "a sculpture", "a coin, medal or stamp", "a photo album cover or title page",
    "a museum object on a plain background",
]
DROP_AT = 0.6   # share of probability on NOT_PLACE above which a photo goes


def load_model():
    import torch
    from transformers import CLIPModel, CLIPProcessor
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    model = CLIPModel.from_pretrained(MODEL).to(dev).eval()
    proc = CLIPProcessor.from_pretrained(MODEL)
    with torch.no_grad():
        t = proc(text=PLACE + NOT_PLACE, return_tensors="pt", padding=True).to(dev)
        text = model.get_text_features(**t)
        text = text / text.norm(dim=-1, keepdim=True)
    return torch, model, proc, text, dev


def fetch(p: dict):
    from PIL import Image
    url = p["th"]
    if "upload.wikimedia.org" in url:
        url = h.re.sub(r"/(\d+)px-([^/]+)$", r"/330px-\2", url)
    for attempt in range(3):
        try:
            data = urllib.request.urlopen(urllib.request.Request(url, headers=h.UA), timeout=30).read()
            return p["title"], Image.open(BytesIO(data)).convert("RGB")
        except Exception:
            time.sleep(1 + attempt * 2)
    return p["title"], None


def classify(photos: list[dict], known: dict) -> None:
    torch, model, proc, text, dev = load_model()
    todo = [p for p in photos if p["title"] not in known]
    print(f"  {len(todo)} photos to look at", flush=True)
    start = time.time()
    with ThreadPoolExecutor(24) as pool:   # the downloads are the slow part, not the model
        for k in range(0, len(todo), 64):
            batch = [x for x in pool.map(fetch, todo[k:k + 64]) if x[1] is not None]
            if batch:
                with torch.no_grad():
                    inp = proc(images=[img for _, img in batch], return_tensors="pt").to(dev)
                    im = model.get_image_features(**inp)
                    im = im / im.norm(dim=-1, keepdim=True)
                    prob = (100 * im @ text.T).softmax(dim=-1).cpu()
                for (title, _), pr in zip(batch, prob):
                    no = float(pr[len(PLACE):].sum())
                    top = int(pr.argmax())
                    known[title] = [round(no, 3), (PLACE + NOT_PLACE)[top]]
            if k % 2048 == 0:
                CACHE.write_text(json.dumps(known, ensure_ascii=False), "utf-8")
                rate = (k + 64) / max(1, time.time() - start)
                print(f"  looked at {k + 64} / {len(todo)} ({rate:.0f}/s)", flush=True)
    CACHE.write_text(json.dumps(known, ensure_ascii=False), "utf-8")


def all_photos(slugs=None) -> list[dict]:
    out = []
    for f in sorted((h.PUB / "city").glob("*.json")):
        if slugs and f.stem not in slugs:
            continue
        out += json.loads(f.read_text("utf-8"))
    return out


def review(known: dict, slugs) -> None:
    """A page of what would be dropped and what is borderline, to check the threshold by eye."""
    rows = []
    for p in all_photos(slugs):
        r = known.get(p["title"])
        if r and r[0] >= DROP_AT - 0.15:
            rows.append((r[0], r[1], p))
    rows.sort(key=lambda x: -x[0])
    cells = "".join(f'<figure style="{"opacity:.45" if x[0] < DROP_AT else ""}"><img src="{x[2]["th"]}" loading="lazy">'
                    f'<figcaption><b>{x[0]:.2f}</b> {x[1]}</figcaption></figure>' for x in rows)
    (h.CACHE / "clip_review.html").write_text(
        f'<meta charset="utf-8"><style>body{{font:12px sans-serif;display:flex;flex-wrap:wrap;gap:8px}}figure{{width:180px;margin:0}}img{{width:180px;height:135px;object-fit:cover}}</style>'
        f'<p style="width:100%">Dropped at {DROP_AT} and above; faded ones are borderline and stay. {len([r for r in rows if r[0] >= DROP_AT])} dropped.</p>{cells}', "utf-8")


def apply() -> None:
    """Drop the photos that are not places from every city file; then the index is rebuilt."""
    known = json.loads(CACHE.read_text("utf-8"))
    gone = 0
    index = json.loads((h.PUB / "cities.json").read_text("utf-8"))
    for c in index:
        f = h.PUB / "city" / f"{c['slug']}.json"
        if not f.exists():
            continue
        photos = json.loads(f.read_text("utf-8"))
        keep = [p for p in photos if (known.get(p["title"]) or [0])[0] < DROP_AT]
        if len(keep) != len(photos):
            gone += len(photos) - len(keep)
            f.write_text(json.dumps(keep, ensure_ascii=False, separators=(",", ":")), "utf-8")
            c["n"], c["pins"] = len(keep), sum(1 for p in keep if "lat" in p)
    index = [c for c in index if c["n"] >= 2]
    (h.PUB / "cities.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"  {gone} photos that are not views of a place dropped", flush=True)


if __name__ == "__main__":
    known = json.loads(CACHE.read_text("utf-8")) if CACHE.exists() else {}
    if "--sample" in sys.argv:
        slugs = {"istanbul", "tr-izmir", "tr-edirne", "tr-bursa", "nl-bolsward", "nl-zierikzee", "paris", "cairo"}
        classify(all_photos(slugs), known)
        review(known, slugs)
    else:
        classify(all_photos(), known)
        apply()
        h.build_index()
