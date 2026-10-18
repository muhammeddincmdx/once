"""Asks Wikimedia once for every photo size the site shows (960 px on the timeline, 330 px in grids and as the first,
quick copy), so each thumbnail is already made and cached when a visitor opens it. Run after a city is built:

    python scripts/warm_thumbs.py istanbul

Polite: a handful of requests at a time, identified with a contact address, as Wikimedia asks of bots.
"""
import json
import re
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "mdworks-once/1.0 (https://once.mdworks.dev; mdworks.help@gmail.com) thumbnail warm-up"}


def sized(url, w):
    return re.sub(r"/(\d+)px-([^/]+)$", lambda m: f"/{w}px-{m.group(2)}", url)


def fetch(url):
    for wait in (0, 5, 20):
        time.sleep(wait)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                r.read()
                return r.status
        except Exception as e:   # 429 or a slow render: try again a little later
            last = e
    return f"fail {last}"


def main(city):
    urls = []
    for f in sorted((ROOT / "public" / "data" / "t" / city / "p").glob("*.json")):
        for p in json.loads(f.read_text(encoding="utf-8")):
            urls += [p["th"], sized(p["th"], 330)]
    for f in sorted((ROOT / "public" / "data" / "t" / city).glob("*_*.json")):
        for s in json.loads(f.read_text(encoding="utf-8")):
            for v in s.get("views", []):
                for p in v:
                    urls += [p["th"], sized(p["th"], 330)]
    urls = list(dict.fromkeys(urls))
    print(f"{len(urls)} thumbnails", flush=True)
    done = bad = 0
    with ThreadPoolExecutor(max_workers=4) as pool:
        for status in pool.map(fetch, urls):
            done += 1
            if status != 200:
                bad += 1
            if done % 500 == 0:
                print(f"{done}/{len(urls)} warm, {bad} failed", flush=True)
    print(f"done: {done - bad} warm, {bad} failed", flush=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "istanbul")
