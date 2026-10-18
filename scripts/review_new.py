"""Contact sheets of the old photos a rebuild added to a city's landmarks, for checking by eye before they go live.

    python scripts/review_new.py istanbul        -> cache/<city>/review/sheet-01.html ... (one per 40 photos)

A photo is "new" when its file is not on any landmark page in the last commit. Each tile shows the photo, the landmark
it was given to, its year and its caption; decisions go into data/judged.json (title: true to keep, false to drop).
"""
import html
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def committed(city):
    out = {}
    ls = subprocess.run(["git", "ls-tree", "--name-only", "HEAD", f"public/data/t/{city}/p/"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    for path in ls:
        data = subprocess.run(["git", "show", f"HEAD:{path}"], cwd=ROOT, capture_output=True).stdout.decode("utf-8")
        for p in json.loads(data or "[]"):
            out[p["src"]] = True
    return out


def local(th):
    """Stereo crops live with the site: show them from the folder."""
    return (ROOT / "public").as_uri() + th if th.startswith("/") else th


def main(city):
    before = committed(city)
    places = {p["id"]: p for p in json.loads((ROOT / "public/data/t" / city / "places.json").read_text("utf-8"))}
    new = []
    for f in sorted((ROOT / "public/data/t" / city / "p").glob("*.json")):
        for p in json.loads(f.read_text("utf-8")):
            if p["src"] not in before and p["y"] < 1960:
                new.append((places.get(f.stem, {}).get("tr", f.stem), p))
    out = ROOT / "cache" / city / "review"
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("sheet-*.html"):
        old.unlink()
    for i in range(0, len(new), 40):
        tiles = "".join(
            f'<figure><img src="{html.escape(local(p["th"]).replace("/960px-", "/330px-"))}"><figcaption><b>{n + 1 + i}. {html.escape(lm)}</b> · '
            f'{p["y"]}{"s" if p.get("c") else ""}<br>{html.escape(p.get("name", "")[:90])}</figcaption></figure>'
            for n, (lm, p) in enumerate(new[i:i + 40]))
        (out / f"sheet-{i // 40 + 1:02d}.html").write_text(
            "<!doctype html><meta charset=utf-8><style>body{margin:0;background:#222;color:#eee;font:11px sans-serif;display:grid;"
            "grid-template-columns:repeat(8,1fr);gap:6px;padding:6px}figure{margin:0}img{width:100%;aspect-ratio:4/3;object-fit:cover;"
            "display:block}figcaption{padding:2px 0}</style>" + tiles, "utf-8")
    (out / "new.json").write_text(json.dumps([{"lm": lm, **p} for lm, p in new], ensure_ascii=False, indent=0), "utf-8")
    print(f"{len(new)} new old photos, {(len(new) + 39) // 40} sheets in {out}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "istanbul")
