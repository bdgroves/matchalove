"""Build the MatchaLove page (docs/index.html) from the observations.

Everything on the page comes from data/: the shop observations, the summary,
the hand-entered teas, the source list and the map. Run after build.py:

    python3 scripts/build.py && python3 scripts/site.py
"""
import html, json, math, re, urllib.parse
from datetime import date
from pathlib import Path
import yaml
import pages

ROOT = Path(__file__).resolve().parent.parent
DATA, DOCS = ROOT / 'data', ROOT / 'docs'
SHOP_NAMES = {'yunomi': 'Yunomi', 'kettl': 'Kettl', 'nio': 'Nio Teas', 'ippodo': 'Ippodo', 'mizuba': 'Mizuba', 'naoki': 'Naoki Matcha', 'jadeleaf': 'Jade Leaf'}

# Tea towns pinned on the map (lon, lat). Labels only: the shading is the data.
# (label, lon, lat, label dx, label dy): offsets keep the Kyoto-to-Aichi cluster apart.
TOWNS = [
    ('Uji', 135.800, 34.884, -14, -10), ('Wazuka', 135.905, 34.80, -14, 28),
    ('Tsuchiyama', 136.28, 34.93, 6, -16), ('Nishio', 137.06, 34.867, 12, 26),
    ('Shizuoka', 138.383, 34.976, 14, 7), ('Yame', 130.56, 33.21, -14, 7),
    ('Chiran', 130.44, 31.376, -14, 7), ('Kirishima', 130.76, 31.74, 14, 7),
]

# What the cultivar cards say, each line from a source we can link.
CULTIVAR_NOTES = {
    'Okumidori': ('Rich in chlorophyll, so a very deep green; used for sencha, gyokuro and tencha alike.',
                  'Yunomi', 'https://yunomi.life/products/cultivar-comparison-10g-x-10-types-azuma-tea-garden-matcha'),
    'Samidori': ('Bred for tencha: bright color and rich umami.',
                 'Yunomi', 'https://yunomi.life/products/cultivar-comparison-10g-x-10-types-azuma-tea-garden-matcha'),
    'Asahi': ('Selected in 1953 from Uji seed plants; prized for tencha and for competitions.',
              'Yunomi', 'https://yunomi.life/products/cultivar-comparison-10g-x-10-types-azuma-tea-garden-matcha'),
    'Gokou': ('Registered in Kyoto in 1953; sweet and milky from high umami.',
              'Yunomi', 'https://yunomi.life/products/cultivar-comparison-10g-x-10-types-azuma-tea-garden-matcha'),
    'Ujihikari': ('One of the Uji family of cultivars, with Samidori, Asahi, Komakage and Gokou.',
                  'Kyo Hayashiya', 'https://kyohayashiyamatcha.com/blogs/journal/understanding-matcha-tea-cultivars-a-guide-for-tea-enthusiasts'),
    'Yabukita': ('Japan\'s most planted tea, about three-quarters of all production.',
                 'Harney & Sons', 'https://www.harney.com/pages/matcha-cultivars'),
}


CULT_SLUGS = {c['name']: c['slug'] for c in yaml.safe_load((DATA / 'cultivars.yml').read_text())}


def load():
    teas = []
    for f in sorted((DATA / 'observations').glob('*.json')):
        teas += json.loads(f.read_text())['teas']
    summary = json.loads((DATA / 'summary.json').read_text())
    aff = yaml.safe_load((DATA / 'affiliates.yml').read_text()) or {}
    mine = [yaml.safe_load(f.read_text()) for f in sorted((DATA / 'matcha').glob('*.yml'))]
    geo = json.loads((ROOT / 'site' / 'japan.json').read_text())
    return teas, summary, aff, mine, geo


def shop_link(url, shop, aff):
    a = aff.get(shop) or {}
    if a.get('awin') and a.get('joined'):      # Awin tracking link, once the shop has approved us
        return (f"https://www.awin1.com/cread.php?awinmid={a['awin']}&awinaffid={aff['awin']['publisher']}"
                f"&ued={urllib.parse.quote(url, safe='')}")
    p = (a.get('param') or '').strip()
    if not p:
        return url
    return url + ('&' if '?' in url else '?') + p


def grade_of(t):
    for k in ('tag', 'title', 'tags'):
        for g in (t['grade'].get(k) or []):
            gl = g.lower()
            for name in ('competition', 'ceremonial', 'premium', 'latte', 'culinary'):
                if name in gl or (name == 'latte' and 'barista' in gl):
                    return name
    return None


def clean_name(s):
    """Drop shop bookkeeping from the front of a name: stock notes, item numbers."""
    s = re.sub(r'^\s*[\(\[]\s*while stock lasts?\s*[\)\]]\s*', '', s, flags=re.I)
    s = re.sub(r'^\s*#\d+(\.\w+)?\s*', '', s)
    s = re.sub(r'^\s*\d{4,6}:\s*', '', s)
    return s.strip(' -')


def compact(teas, aff):
    rows = []
    for t in teas:
        per30 = round(t['price_per_g'] * 30, 2) if t.get('price_per_g') else None
        name = clean_name(t['name'])
        rows.append({
            'n': name, 's': t['shop'], 'u': shop_link(t['url'], t['shop'], aff),
            'p': (t.get('producer') or {}).get('value'),
            'c': t.get('cultivar_best') or [],
            'f': (t.get('prefecture') or []),
            'g': grade_of(t),
            'o': bool(t.get('organic')),
            'x': per30, 'cur': t.get('currency'),
            't': (t.get('taste') or {}).get('value'),
            'd': t.get('disagrees') or [],
            'sc': t.get('single_cultivar'),
            'pg': pages.tea_path(t),
            'a': pages.amazon_url(t['id']),
            'r': pages.shop_rel(t['shop']),
        })
    rows.sort(key=lambda r: r['n'].lower())
    return rows


def project(lon, lat, geo):
    k, lat0 = geo['k'], geo['lat0']
    return ((lon - 128.5) * math.cos(math.radians(lat0)) * k, (45.7 - lat) * k)


def map_svg(geo, by_pref):
    vb = geo['viewBox']
    # Map only the main islands south of Hokkaido: that's where the tea is.
    # Crop the viewBox to Honshu, Shikoku and Kyushu; Hokkaido gets left off.
    ax, ay = project(128.55, 37.9, geo)          # northwest corner: Kyushu to Kanto
    bx, by = project(141.0, 30.85, geo)
    x0, y0, w, h = round(ax), round(ay), round(bx - ax), round(by - ay)
    parts = [f'<svg class="jp" viewBox="{x0} {y0} {w} {h}" role="img" aria-labelledby="map-t map-d">',
             '<title id="map-t">Matcha by prefecture</title>',
             '<desc id="map-d">Japan\'s prefectures shaded by how many teas in MatchaLove come from each. '
             'The table beside the map lists the same numbers.</desc>',
             '<defs><filter id="glow" x="-50%" y="-50%" width="200%" height="200%">'
             '<feGaussianBlur stdDeviation="6" result="b"/><feMerge><feMergeNode in="b"/>'
             '<feMergeNode in="SourceGraphic"/></feMerge></filter></defs>',
             '<g class="prefs">']
    for name, d in sorted(geo['prefectures'].items()):
        if name == 'Hokkaido':
            continue
        n = by_pref.get(name, 0)
        parts.append(f'<path d="{d}" data-pref="{html.escape(name)}" data-n="{n}" class="pf b{bin_of(n)}" tabindex="{0 if n else -1}"/>')
    parts.append('</g><g class="towns" aria-hidden="true">')
    for label, lon, lat, dx, dy in TOWNS:
        x, y = project(lon, lat, geo)
        anchor = 'start' if dx >= 0 else 'end'
        minor = ' minor' if label in ('Wazuka', 'Tsuchiyama') else ''
        parts.append(f'<g class="town{minor}"><circle cx="{x:.1f}" cy="{y:.1f}" r="4.5"/>'
                     f'<text x="{x + dx:.1f}" y="{y + dy:.1f}" text-anchor="{anchor}">{label}</text></g>')
    parts.append('</g></svg>')
    return ''.join(parts)


BINS = [0, 1, 5, 20, 50]          # 0 · 1–4 · 5–19 · 20–49 · 50+
def bin_of(n):
    b = 0
    for i, lo in enumerate(BINS):
        if n >= lo:
            b = i
    return b


def esc(s):
    return html.escape(str(s if s is not None else ''))


def page(teas, summary, aff, mine, geo):
    rows = compact(teas, aff)
    by_pref = {k: v for k, v in summary['by_prefecture'].items() if not k.startswith('(')}
    not_stated = summary['by_prefecture'].get('(not stated)', 0)
    cultivars = summary['by_cultivar']
    n_cult = len(cultivars)
    n_pref = len(by_pref)
    fetched = max(json.loads(f.read_text())['fetched'] for f in (DATA / 'observations').glob('*.json'))
    import fetch_shops
    words = {4: 'four', 5: 'five', 6: 'six', 7: 'seven', 8: 'eight'}
    shop_count = words.get(len(fetch_shops.SHOPS), str(len(fetch_shops.SHOPS)))
    links = [f'<a href="{base}/" rel="noopener">{SHOP_NAMES[k]}</a>' for k, (base, _) in fetch_shops.SHOPS.items()]
    shop_list = ', '.join(links[:-1]) + ' and ' + links[-1]

    # top cultivars per prefecture for the tooltips
    pref_cult = {}
    for r in rows:
        for p in r['f']:
            for c in r['c']:
                pref_cult.setdefault(p, {}).setdefault(c, 0)
                pref_cult[p][c] += 1
    pref_top = {p: [c for c, _ in sorted(d.items(), key=lambda x: -x[1])[:3]] for p, d in pref_cult.items()}

    pref_table = ''.join(
        f'<tr data-pref="{esc(p)}"><th scope="row"><button type="button" class="pref-btn" data-pref="{esc(p)}">{esc(p)}</button></th>'
        f'<td class="num">{n}</td><td class="bar"><span style="width:{100 * n / max(by_pref.values()):.0f}%"></span></td></tr>'
        for p, n in sorted(by_pref.items(), key=lambda x: -x[1]))

    top = list(cultivars.items())[:8]
    cmax = top[0][1] if top else 1
    cult_cards = ''
    for c, n in top:
        note = CULTIVAR_NOTES.get(c)
        cult_cards += (f'<article class="cult"><button type="button" class="cult-btn" data-cult="{esc(c)}">'
                       f'<span class="cult-n">{n}</span><span class="cult-name">{esc(c)}</span></button>'
                       f'<span class="cult-bar"><span style="width:{100 * n / cmax:.0f}%"></span></span>'
                       + (f'<p>{esc(note[0])} <a href="{esc(note[2])}" rel="noopener">{esc(note[1])}</a></p>' if note else '')
                       + (f'<p class="cult-more"><a href="cultivars/{CULT_SLUGS[c]}/">All about {esc(c)} →</a></p>' if c in CULT_SLUGS else '')
                       + '</article>')
    rest = ', '.join(f'{esc(c)} ({n})' for c, n in list(cultivars.items())[8:])

    dis = ''.join(f'<li><a href="{esc(shop_link(next(t["url"] for t in teas if t["id"] == d["id"]), d["id"].split("/")[0], aff))}" rel="noopener">'
                  f'{esc(clean_name(d["name"])[:90])}</a>'
                  f'<span>{esc("; ".join(d["notes"]))}</span></li>' for d in summary['disagreements'])

    # hand-entered teas (the cupboard)
    cup = ''
    AX = ['sweetness', 'dryness', 'umami', 'thickness', 'acidity', 'vegetal']
    for m in mine:
        tobs = ((m.get('taste') or {}).get('observations') or [{}])[0]
        bars = ''.join(f'<div class="tb"><span>{a}</span><span class="tb-track" role="img" aria-label="{a} {tobs.get(a, 0)} of 5">'
                       + ''.join(f'<i class="{"on" if i < (tobs.get(a) or 0) else ""}"></i>' for i in range(5))
                       + f'</span><span class="tb-v">{tobs.get(a, "–")}</span></div>' for a in AX)
        caf = ((m.get('caffeine') or {}).get('observations') or [{}])[0]
        prep = ((m.get('prepare') or {}).get('observations') or [{}])[0]
        cv = (m.get('cultivar') or {}).get('value') if isinstance(m.get('cultivar'), dict) else m.get('cultivar')
        cup += f'''<article class="tin">
  <figure><img src="cards/{esc(m["slug"])}.jpg" alt="The Nio Teas card for {esc(m["name"])}: origin, tasting notes and a six-bar taste profile" loading="lazy" width="600" height="800"></figure>
  <div>
    <p class="kicker">From the cupboard · {esc(SHOP_NAMES.get(m.get("seller", "").split("-")[0], m.get("seller")))}</p>
    <h3>{esc(m["name"])}</h3>
    <dl class="facts">
      <div><dt>Cultivar</dt><dd>{esc(cv or "not on the card")}</dd></div>
      <div><dt>Grown</dt><dd>{esc(m["origin"]["place"].title())}, {esc(m["origin"]["prefecture"])}</dd></div>
      <div><dt>Whisk</dt><dd>{prep.get("powder_g")} g · {prep.get("water_ml")} ml · {prep.get("water_c")} °C</dd></div>
      <div><dt>Caffeine</dt><dd>~{caf.get("value")} mg a bowl</dd></div>
    </dl>
    <p class="aroma">{esc(m["aroma"]["summary"].strip())}</p>
    <div class="taste" aria-label="Taste profile from the card, 1 to 5">{bars}</div>
    <p class="note"><strong>Two answers on one card.</strong> {esc(m["meta"]["notes"].strip())}</p>
  </div>
</article>'''

    data_js = json.dumps({'teas': rows, 'prefTop': pref_top, 'shops': SHOP_NAMES},
                         ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    kofi = 'https://ko-fi.com/brooksgroves'
    n = len(rows)
    title = 'MatchaLove — look at the tin, know the tea'
    desc = (f'{n} matcha from {len(summary["shops"])} shops, traced to the cultivar and the hillside. '
            'Every fact cited, and where the shops disagree, both answers stay.')

    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="https://brooksgroves.com/matchalove/">
<script type="application/ld+json">{{"@context":"https://schema.org","@type":"WebSite","name":"MatchaLove","alternateName":"MatchaLove matcha guide","url":"https://brooksgroves.com/matchalove/","description":"A free guide to matcha from specialty shops, traced to the cultivar, with taste profiles and cited sources.","publisher":{{"@type":"Person","name":"Brooks Groves","url":"https://brooksgroves.com/"}}}}</script>
<meta property="og:type" content="website">
<meta property="og:title" content="MatchaLove 🍵❤️">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="https://brooksgroves.com/matchalove/">
<meta property="og:image" content="https://brooksgroves.com/matchalove/og-2.jpg">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22><text y=%22.9em%22 font-size=%2290%22>🍵</text></svg>">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,400;0,600;0,900;1,400;1,600&family=Libre+Baskerville:ital,wght@0,400;0,700;1,400&family=DM+Mono:wght@300;400;500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="matchalove.css">
</head>
<body>
<header class="top">
  <a class="home" href="https://brooksgroves.com/">Brooks Groves</a>
  <nav><a href="#map">Map</a><a href="cultivars/">Cultivars</a><a href="taste/">Find your matcha</a><a href="#teas">Every tea</a><a href="learn/">Learn</a><a href="#cupboard">Cupboard</a></nav>
</header>

<section class="hero">
  <div class="hero-in">
    <p class="kicker">A field guide to matcha</p>
    <h1>Matcha<em>Love</em> <span aria-hidden="true">🍵</span></h1>
    <p class="lede">Look at the tin. Know the tea. Which hillside it came off, which plant it was, and what the shops say about it, with every answer cited.</p>
    <ul class="stats">
      <li><b>{n}</b><span>matcha</span></li>
      <li><b>{len(summary["shops"])}</b><span>shops</span></li>
      <li><b>{n_cult}</b><span>cultivars</span></li>
      <li><b>{n_pref}</b><span>prefectures</span></li>
    </ul>
    <a class="btn learn-cta" href="learn/">New to matcha? Learn the science and the perfect bowl →</a>
  </div>
</section>
<figure class="hero-art">
  <img src="hero.jpg" srcset="hero-900.jpg 900w, hero.jpg 1672w" sizes="100vw" width="1672" height="771" alt="A bowl of whisked matcha, a bamboo whisk and scoop, and a stone tea mill on a wooden table, above shaded tea fields and misty hills at sunrise">
</figure>

<section id="map" class="map-sec">
  <div class="map-in">
    <div class="map-head">
      <h2>Japan's tea country</h2>
      <p>Every prefecture shaded by how many of these teas grew there. Tap one to see its teas.</p>
    </div>
    <div class="map-grid">
      <div class="map-wrap">
        {map_svg(geo, by_pref)}
        <div class="tip" id="tip" role="status" aria-live="polite" hidden></div>
        <div class="legend" aria-hidden="true">
          <span class="lg-t">Teas</span>
          <span class="sw b0"></span><span>none</span>
          <span class="sw b1"></span><span>1–4</span>
          <span class="sw b2"></span><span>5–19</span>
          <span class="sw b3"></span><span>20–49</span>
          <span class="sw b4"></span><span>50+</span>
        </div>
      </div>
      <div class="pref-table">
        <table>
          <caption>Teas by prefecture</caption>
          <tbody>{pref_table}</tbody>
        </table>
        <p class="small">{not_stated} more don't say where they grew. Prefectures come from the shop's own region tag first, then the title, then the description. A tea that names more than one prefecture is counted under each, so the column adds up to more than the number of teas.</p>
      </div>
    </div>
  </div>
</section>

<main>
<section id="cultivars" class="cultivars">
  <h2>The plants behind the powder</h2>
  <p class="intro">A cultivar is a named variety of the tea plant, like Citra is to hops. {summary["with_cultivar"]} of these teas say which one they're made from. Tap one to see its teas.</p>
  <div class="cult-grid">{cult_cards}</div>
  <p class="small">Also named: {rest}. A tea that names more than one cultivar is counted under each, so these add up to more than the number of teas.</p>
  <p><a class="btn" href="cultivars/">Meet the cultivars: where each came from and how it tastes →</a> <a class="btn" href="taste/">Find your matcha →</a></p>
</section>

<section id="teas" class="teas">
  <h2>Every tea</h2>
  <p class="intro">Tap a tea for its own page: how it tastes, the cultivar and the science behind it, teas like it, and every source, from the basics down to the raw data. Or <a href="taste/">dial in your taste</a> and let MatchaLove find yours. Prefer a plain list? <a href="tea/">All teas, shop by shop</a>.</p>
  <p class="intro"><button type="button" class="btn" id="on-amazon">Just show the ones on Amazon</button></p>
  <div class="controls">
    <label class="search"><span class="vh">Search</span><input type="search" id="q" placeholder="Search a tea, farm, cultivar or place…" autocomplete="off"></label>
    <div class="selects">
      <label><span>Prefecture</span><select id="f-pref"><option value="">All</option></select></label>
      <label><span>Cultivar</span><select id="f-cult"><option value="">All</option></select></label>
      <label><span>Grade</span><select id="f-grade"><option value="">All</option></select></label>
      <label><span>Shop</span><select id="f-shop"><option value="">All</option></select></label>
      <label><span>Sort</span><select id="sort"><option value="name">A–Z</option><option value="lo">Price: low</option><option value="hi">Price: high</option></select></label>
    </div>
    <p class="count" id="count" aria-live="polite"></p>
    <button type="button" id="clear" class="clear" hidden>Clear filters</button>
  </div>
  <ol class="list" id="list"></ol>
  <button type="button" id="more" class="more" hidden>Show more</button>
  {pages.disclosure()}
</section>

<section id="disagree" class="disagree">
  <h2>Where the labels disagree</h2>
  <p class="intro">Same rule as HopLove: when a shop's title says one thing and its own tags say another, both stay on the page and neither gets averaged away. The title leads, since it names the tea being sold.</p>
  <ul>{dis}</ul>
</section>

<section id="cupboard" class="cupboard">
  <h2>From the cupboard</h2>
  {cup}
</section>

<section id="about" class="about">
  <h2>How it works</h2>
  <p>Every Monday a robot reads the public catalogs of {shop_count} shops that sell matcha, most of it traced to a farm, a region or a cultivar: {shop_list}. It keeps the matcha, leaves out the whisks, gift sets and flavored blends, and records where each fact came from: the shop's tag, its title or its description. Last read {esc(fetched)}.</p>
  <p>Prices are per 30 g tin, in the shop's own currency (Yunomi sells in yen). Taste notes are the shop's words, not ours.</p>
  {pages.disclosure()}
  <p>Data is <a href="https://creativecommons.org/licenses/by/4.0/" rel="noopener">CC BY 4.0</a>, code is MIT, and it's all on <a href="https://github.com/bdgroves/matchalove" rel="noopener">GitHub</a>. Map: <a href="https://www.naturalearthdata.com/" rel="noopener">Natural Earth</a>. A sibling of <a href="https://brooksgroves.com/hoplove/">HopLove 🍺❤️</a>.</p>
  <p class="tip-jar"><a class="btn" href="{kofi}" rel="noopener">Buy Brooks a matcha 🍵</a></p>
</section>
</main>

<footer class="foot">
  <p>Made in the Pacific Northwest by <a href="https://brooksgroves.com/">Brooks Groves</a> · <a href="mailto:contact@brooksgroves.com?subject=MatchaLove">contact@brooksgroves.com</a></p>
</footer>

<script id="data" type="application/json">{data_js}</script>
<script src="matchalove.js" defer></script>
</body>
</html>
'''


def main():
    teas, summary, aff, mine, geo = load()
    pages.AFF = aff or {}
    DOCS.mkdir(exist_ok=True)
    (DOCS / 'cards').mkdir(exist_ok=True)
    for m in mine:
        src = ROOT / 'assets' / 'cards' / f"{m['slug']}.jpg"
        if src.exists():
            from PIL import Image, ImageOps
            im = ImageOps.exif_transpose(Image.open(src)).convert('RGB')
            im.thumbnail((600, 800))
            im.save(DOCS / 'cards' / src.name, quality=82)
    (DOCS / 'index.html').write_text(page(teas, summary, aff, mine, geo))
    for f in ('matchalove.css', 'matchalove.js'):
        (DOCS / f).write_text((ROOT / 'site' / f).read_text())
    for f in ('hero.jpg', 'hero-900.jpg'):
        (DOCS / f).write_bytes((ROOT / 'assets' / 'hero' / f).read_bytes())
    (DOCS / '.nojekyll').write_text('')
    (DOCS / 'learn').mkdir(exist_ok=True)
    (DOCS / 'learn' / 'index.html').write_text((ROOT / 'site' / 'learn.html').read_text())
    (DOCS / 'taste.js').write_text((ROOT / 'site' / 'taste.js').read_text())
    made = pages.build(teas, lambda url, shop: shop_link(url, shop, aff), clean_name, aff)
    print(f"cultivar pages: {made['cultivars']} · tea pages: {made['tea_pages']} · Find your matcha: {made['described']} of {made['teas']} teas placed")
    print(f"docs/index.html: {len(teas)} teas")
    print(f"sitemap.xml: {write_sitemap()} pages")


def write_sitemap():
    """List every page under docs/ so search engines find the tea and cultivar pages."""
    base = 'https://brooksgroves.com/matchalove/'
    urls = sorted(base + str(p.parent.relative_to(DOCS)).replace('\\', '/').strip('.') + '/'
                  for p in DOCS.rglob('index.html'))
    urls = [u.replace('matchalove//', 'matchalove/') for u in urls]
    body = ''.join(f'  <url><loc>{u}</loc></url>\n' for u in urls)
    (DOCS / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + body + '</urlset>\n')
    return len(urls)


if __name__ == '__main__':
    main()
