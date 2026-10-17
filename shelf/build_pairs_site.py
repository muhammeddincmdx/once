"""Build the then-and-now pages from public/data/pairs.json (written by pairs_export.py).

public/index.html      the home: one large pair to drag across, then every pair as a card
public/p/<id>/         one page per pair: the comparison, the story, both photographers and licences, the map nearby
public/sitemap.xml
The map of the whole archive lives at /map/.

    python scripts/build_pairs_site.py
"""

from __future__ import annotations

import html
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harvest as h  # noqa: E402

PUBLIC = h.PUB.parent
SITE = "https://once.mdworks.dev"
V = 1   # bump to refresh pairs.css / pairs.js in browsers

HEAD = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
  <title>{title}</title>
  <meta name="description" content="{desc}" />
  <link rel="canonical" href="{url}" />
  <meta property="og:type" content="website" />
  <meta property="og:url" content="{url}" />
  <meta property="og:title" content="{title}" />
  <meta property="og:description" content="{desc}" />
  <meta property="og:image" content="{image}" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="theme-color" content="#1b1713" />
  <link rel="icon" type="image/svg+xml" href="/favicon.svg" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Young+Serif&family=Instrument+Sans:wght@400;500;600&display=swap" rel="stylesheet" />
  <link rel="stylesheet" href="/pairs.css?v={v}" />
  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5011839648327891" crossorigin="anonymous"></script>
</head>
<body>
  <header class="top">
    <a class="brand" href="/">Once</a>
    <nav><a href="/map/" data-en="The map of old photos" data-tr="Eski fotoğraflar haritası">The map of old photos</a>
      <span class="lang"><button data-lang="en">EN</button><button data-lang="tr">TR</button></span></nav>
  </header>
"""

FOOT = """  <footer class="foot">
    <p data-en="Every photograph is freely licensed and credited on its page. The recent ones are lined up with the old ones by matching thousands of points between them, then checked by eye."
       data-tr="Fotoğrafların hepsi serbest lisanslı ve kendi sayfasında sahibi yazılı. Yeni fotoğraflar eskilerin üstüne, aralarındaki binlerce ortak nokta eşleştirilerek oturtuldu, sonra tek tek gözle kontrol edildi.">Every photograph is freely licensed and credited on its page. The recent ones are lined up with the old ones by matching thousands of points between them, then checked by eye.</p>
    <p><a href="/map/" data-en="All old photos on the map" data-tr="Bütün eski fotoğraflar haritada">All old photos on the map</a> · <a href="https://mdworks.dev/" rel="noopener">mdworks</a> · <a href="https://mdworks.dev/privacy">Privacy</a></p>
  </footer>
  <script>window.mdHit=function(k){{try{{navigator.sendBeacon("https://mdworks.dev/api/hit",JSON.stringify({{s:location.hostname,p:location.pathname,r:document.referrer,k:k}}))}}catch(e){{}}}};mdHit()</script>
  <script src="/pairs.js?v={v}"></script>
</body>
</html>
"""


def esc(s) -> str:
    return html.escape(str(s or ""), quote=True)


def year(y) -> str:
    return str(y)   # a year, or a decade like "1890s" when the archive knows no better


def credit(side: dict) -> str:
    by = h.strip_html(side.get("by") or "") or "unknown"
    return f'{esc(by)} · <a href="{esc(side["src"])}" rel="noopener">{esc(side["lic"])}</a>'


def compare(p: dict, big: bool = False) -> str:
    """Old on top, cut by the slider; the recent one underneath. Both are the same crop, so they line up."""
    return f"""<div class="cmp{' big' if big else ''}" style="aspect-ratio:{p['w']}/{p['h']}">
      <img class="now" src="/pairs/{p['id']}-now.jpg" alt="{esc(p['title'])} in {p['now']['y']}" width="{p['w']}" height="{p['h']}"{'' if big else ' loading="lazy"'} />
      <img class="then" src="/pairs/{p['id']}-then.jpg" alt="{esc(p['title'])} in {year(p['then']['y'])}" width="{p['w']}" height="{p['h']}"{'' if big else ' loading="lazy"'} />
      <span class="yr l">{esc(year(p['then']['y']))}</span><span class="yr r">{p['now']['y']}</span>
      <i class="handle" aria-hidden="true"></i>
      <input type="range" min="0" max="100" value="50" aria-label="Drag between then and now" />
    </div>"""


def main() -> None:
    pairs = json.loads((h.PUB / "pairs.json").read_text("utf-8"))
    names = {c["slug"]: c["name"] for c in json.loads((h.PUB / "cities.json").read_text("utf-8"))}
    for p in pairs:
        p["cityname"] = names.get(p["city"], p["city"].replace("-", " ").title())

    # the map app moves to /map/ the first time
    if not (PUBLIC / "map" / "index.html").exists():
        (PUBLIC / "map").mkdir(exist_ok=True)
        shutil.copy(PUBLIC / "index.html", PUBLIC / "map" / "index.html")

    hero, rest = pairs[0], pairs[1:]
    cards = "\n".join(f"""    <a class="card" href="/p/{p['id']}/">
      <span class="pic" style="aspect-ratio:{p['w']}/{p['h']}"><img class="now" src="/pairs/{p['id']}-now.jpg" alt="" loading="lazy" /><img class="then" src="/pairs/{p['id']}-then.jpg" alt="{esc(p['title'])}" loading="lazy" /></span>
      <b>{esc(p['title'])}</b><small>{esc(p['cityname'])} · {esc(year(p['then']['y']))} → {p['now']['y']}</small>
    </a>""" for p in rest)
    home = HEAD.format(title="Once — the same place, a hundred years apart", v=V, url=SITE + "/", image=f"{SITE}/og.jpg",
                       desc=f"{len(pairs)} old photographs lined up with photographs taken from the same spot today. Drag across and watch a street change by a century.")
    home += f"""  <main class="home">
    <section class="hero">
      <h1 data-en="The same place, a hundred years apart" data-tr="Aynı yer, yüz yıl arayla">The same place, a hundred years apart</h1>
      <p class="lede" data-en="Old photographs lined up with ones taken from the very same spot today. Drag across the picture." data-tr="Eski fotoğraflar, bugün tam aynı yerden çekilmiş fotoğrafların üstünde. Resmin üstünde sağa sola kaydır.">Old photographs lined up with ones taken from the very same spot today. Drag across the picture.</p>
      {compare(hero, True)}
      <p class="cap"><a href="/p/{hero['id']}/"><b>{esc(hero['title'])}</b></a>, {esc(hero['cityname'])} · {esc(year(hero['then']['y']))} → {hero['now']['y']}</p>
    </section>
    <section class="cards">
{cards}
    </section>
  </main>
"""
    home += FOOT.format(v=V)
    (PUBLIC / "index.html").write_text(home, "utf-8")
    shutil.copy(PUBLIC / "pairs" / f"{hero['id']}-then.jpg", PUBLIC / "og.jpg")

    for i, p in enumerate(pairs):
        nxt = pairs[(i + 1) % len(pairs)]
        story_en = p.get("story") or ""
        story_tr = p.get("story_tr") or story_en
        page = HEAD.format(title=f"{p['title']}, {p['cityname']}: {year(p['then']['y'])} and {p['now']['y']} — Once", v=V,
                           url=f"{SITE}/p/{p['id']}/", image=f"{SITE}/pairs/{p['id']}-then.jpg",
                           desc=f"{p['title']} in {p['cityname']}, photographed in {year(p['then']['y'])} and again from the same spot in {p['now']['y']}. Drag across to compare.")
        page += f"""  <main class="pair">
    <p class="kicker"><a href="/" data-en="← All places" data-tr="← Bütün yerler">← All places</a></p>
    <h1>{esc(p['title'])}</h1>
    <p class="where">{esc(p['cityname'])} · {esc(year(p['then']['y']))} → {p['now']['y']}</p>
    {compare(p, True)}
    {f'<p class="story" data-en="{esc(story_en)}" data-tr="{esc(story_tr)}">{esc(story_en)}</p>' if story_en else ''}
    <dl class="credits">
      <dt>{esc(year(p['then']['y']))}</dt><dd>{credit(p['then'])}</dd>
      <dt>{p['now']['y']}</dt><dd>{credit(p['now'])}</dd>
    </dl>
    <p class="actions"><a class="btn" href="/map/#at={p['lat']:.5f},{p['lon']:.5f}" data-en="More old photos around here" data-tr="Buranın çevresinde başka eski fotoğraflar">More old photos around here</a>
      <a class="btn ghost" href="/p/{nxt['id']}/"><span data-en="Next place" data-tr="Sıradaki yer">Next place</span> →</a></p>
  </main>
"""
        page += FOOT.format(v=V)
        d = PUBLIC / "p" / p["id"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(page, "utf-8")

    urls = [SITE + "/"] + [f"{SITE}/p/{p['id']}/" for p in pairs] + [SITE + "/map/"]
    (PUBLIC / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                        + "".join(f"  <url><loc>{u}</loc></url>\n" for u in urls) + "</urlset>\n", "utf-8")
    print(f"home + {len(pairs)} pair pages", flush=True)


if __name__ == "__main__":
    main()
