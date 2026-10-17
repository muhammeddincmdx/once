"""Learn, from photos already judged by eye, which photos are views of a place worth showing.

Words in titles and CLIP's zero-shot descriptions catch the plain cases; the rest (Fossati's lithographs of Hagia
Sophia, interiors under a dome, a plaque, a tile panel, a printed page) needs examples. The examples:
- data/rejected.json: the Türkiye photos looked at one by one and left out, with why (the ones left out for not
  loading or for being in the wrong place are not about the picture and are not used), and the ones kept;
- data/judged.json: photos from a city's spots and landmarks marked by eye, {"title": 1 or 0}.
A logistic regression on the CLIP picture vector and its likeness to a set of descriptions; cross-validated, then fitted
on everything and written to cache/keep_model.npz for city_build.py and city_places.py.

    python scripts/keep_model.py
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

os.environ.setdefault("USE_TF", "0")
os.environ.setdefault("TRANSFORMERS_NO_TF", "1")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import harvest as h  # noqa: E402

MODEL = h.CACHE / "keep_model.npz"
POS = ["a photograph of a building seen from outside", "a photograph of a street with buildings", "a photograph of a city view across the water",
       "a photograph of a mosque seen from outside", "a photograph of a bridge over water", "a photograph of a waterfront with boats",
       "a photograph of a square", "a photograph of a palace", "a photograph of a tower", "a photograph of old city walls",
       "a photograph of a fountain in a street", "an old photograph of a street", "an old photograph of a mosque", "a photograph of houses on the shore"]
NEG = ["the interior of a mosque or a church, inside, with columns, arches and a dome above", "inside a large hall",
       "a lithograph or a coloured print", "an engraving", "a pencil drawing", "a painting", "a printed page of a book or magazine with text",
       "a stereoscopic card with two photos side by side", "a sign or a plaque with writing", "calligraphy or an inscription on stone",
       "a tile panel", "a gravestone", "a close-up of a wall, a window or a door", "a dark photograph taken at night",
       "a tree or plants, close up", "a crowd of people", "a statue close up", "a bell or an object", "a photograph of an advertisement or a shop sign",
       "a portrait of a person", "a group of people posing", "a map", "a postcard back with handwriting", "an album page with several photos"]
NOT_ABOUT_THE_PICTURE = ("missing", "wrong place")


def texts(torch, model, proc, dev):
    with torch.no_grad():
        t = model.get_text_features(**proc(text=POS + NEG, return_tensors="pt", padding=True).to(dev))
        return (t / t.norm(dim=-1, keepdim=True)).cpu().numpy()


def features(vecs, T):
    import numpy as np
    p = 100 * vecs @ T.T
    p = np.exp(p - p.max(1, keepdims=True))
    return np.hstack([vecs, p / p.sum(1, keepdims=True)])


class Keep:
    """score(vectors) -> probability that each is a view of a place worth showing."""
    def __init__(self):
        import numpy as np
        m = np.load(MODEL)
        self.w, self.b, self.T = m["w"], float(m["b"]), m["T"]

    def score(self, vecs):
        import numpy as np
        z = features(np.asarray(vecs, dtype=np.float32), self.T) @ self.w + self.b
        return 1 / (1 + np.exp(-z))


def main() -> None:
    import numpy as np
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import StratifiedKFold, cross_val_predict
    import classify as cl
    import city_build as cb
    from concurrent.futures import ThreadPoolExecutor

    labels = {}
    rejected = json.loads((h.ROOT / "data" / "rejected.json").read_text("utf-8"))
    for t, why in rejected.items():
        if not why.startswith(NOT_ABOUT_THE_PICTURE):
            labels[t] = 0
    judged = h.ROOT / "data" / "judged.json"
    if judged.exists():
        labels.update(json.loads(judged.read_text("utf-8")))
    # the Türkiye photos kept after the look by eye, and the rejected ones, with their pictures
    rows = {}
    for c in json.loads((h.PUB / "live" / "cities.json").read_text("utf-8")):
        for p in json.loads((h.PUB / "city" / f"{c['slug']}.json").read_text("utf-8")):
            labels.setdefault(p["title"], 1)
            rows[p["title"]] = p
    git_old = {}
    for line in (h.CACHE / "rejected_th.jsonl").read_text("utf-8").splitlines() if (h.CACHE / "rejected_th.jsonl").exists() else []:
        r = json.loads(line)
        git_old[r["title"]] = r
    rows.update({t: r for t, r in git_old.items() if t not in rows})

    store = h.CACHE / "istanbul" / "clip.npz"
    known = dict(np.load(store, allow_pickle=True)["d"].item())
    torch, model, proc, _, dev = cl.load_model()
    todo = [rows[t] for t in labels if t not in known and t in rows]
    print(f"  {len(labels)} labels, {len(todo)} pictures to look at", flush=True)
    with ThreadPoolExecutor(8) as pool:
        for k in range(0, len(todo), 64):
            batch = [(r, im) for r, im in zip(todo[k:k + 64], pool.map(cb.thumb, todo[k:k + 64])) if im is not None]
            if not batch:
                continue
            with torch.no_grad():
                v = model.get_image_features(**proc(images=[im for _, im in batch], return_tensors="pt").to(dev))
                v = (v / v.norm(dim=-1, keepdim=True)).cpu().numpy().astype(np.float16)
            for (r, _), x in zip(batch, v):
                known[r["title"]] = (float("nan"), x)
    np.savez(store, d=np.array(known, dtype=object))
    T = texts(torch, model, proc, dev)
    ts = [t for t in labels if t in known]
    X = features(np.array([known[t][1] for t in ts], dtype=np.float32), T)
    Y = np.array([labels[t] for t in ts])
    print(f"  {len(Y)} examples, {int((Y == 0).sum())} to leave out", flush=True)
    clf = LogisticRegression(C=1, max_iter=5000, class_weight="balanced")
    pr = cross_val_predict(clf, X, Y, cv=StratifiedKFold(8, shuffle=True, random_state=1), method="predict_proba")[:, 1]
    for th in (0.4, 0.5, 0.6, 0.7):
        keep = pr >= th
        print(f"  at {th}: bad kept {int(((Y == 0) & keep).sum())}/{int((Y == 0).sum())}, good dropped {int(((Y == 1) & ~keep).sum())}/{int((Y == 1).sum())}", flush=True)
    clf.fit(X, Y)
    np.savez(MODEL, w=clf.coef_[0].astype(np.float32), b=np.float32(clf.intercept_[0]), T=T.astype(np.float32))


if __name__ == "__main__":
    main()
