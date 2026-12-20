"""The learning pages: one page per cultivar, the cultivar index, and Find your matcha.

Called by site.py. Everything comes from data/: data/cultivars.yml for what growers,
researchers and sellers say about each plant, and the taste words in the shop
observations for how each shop describes each tea (scored by taste.profile()).
"""
import html, json, re
from collections import Counter
from pathlib import Path
import yaml
import taste as T

ROOT = Path(__file__).resolve().parent.parent
DATA, DOCS = ROOT / 'data', ROOT / 'docs'
SHOP_NAMES = {'yunomi': 'Yunomi', 'kettl': 'Kettl', 'nio': 'Nio Teas', 'ippodo': 'Ippodo'}
LEVEL_WORD = {None: 'not described', 0: 'said to be low', 1: 'a little', 2: 'some', 3: 'lots'}
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,400;0,600;0,900;1,400;1,600&family=Libre+Baskerville:ital,wght@0,400;0,700;1,400&family=DM+Mono:wght@300;400;500&display=swap" rel="stylesheet">')


def esc(s):
    return html.escape(str(s if s is not None else ''))


def clip(s, n):
    """Shorten at a word boundary, with an ellipsis."""
    s = str(s or '')
    return s if len(s) <= n else s[:n].rsplit(' ', 1)[0].rstrip(',;:') + '…'


def head(title, desc, path, up, body_class=''):
    url = 'https://brooksgroves.com/matchalove/' + path
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} — MatchaLove</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="article">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="https://brooksgroves.com/matchalove/og-2.jpg">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22><text y=%22.9em%22 font-size=%2290%22>🍵</text></svg>">
{FONTS}
<link rel="stylesheet" href="{up}matchalove.css">
</head>
<body class="learn {body_class}">
<header class="top">
  <a class="home" href="https://brooksgroves.com/">Brooks Groves</a>
  <nav><a href="{up}">MatchaLove</a><a href="{up}cultivars/">Cultivars</a><a href="{up}taste/">Find your matcha</a><a href="{up}#teas">Every tea</a><a href="{up}learn/">Learn</a></nav>
</header>
'''


def foot(up):
    return f'''<footer class="foot learn-foot">
  <p>MatchaLove is a <a href="https://brooksgroves.com/">Brooks Groves</a> project, HopLove&rsquo;s sibling. Data CC BY 4.0, code MIT,
  on <a href="https://github.com/bdgroves/matchalove">GitHub</a>. Taste profiles are read from the shops&rsquo; own descriptions: <a href="{up}taste/#how">how that works</a>.</p>
</footer>
</body>
</html>
'''


# ── the numbers ────────────────────────────────────────────────────────────

def tea_profiles(teas):
    """id -> taste.profile() for every tea."""
    return {t['id']: T.profile(t.get('taste_words')) for t in teas}


def cultivar_stats(name, teas, profs):
    """How the shops describe this cultivar's teas, axis by axis."""
    mine = [t for t in teas if name in (t.get('cultivar_best') or [])]
    described = [t for t in mine if any(v is not None for v in profs[t['id']]['levels'].values())]
    axes = {}
    for a in T.AXIS_KEYS:
        lv = [profs[t['id']]['levels'][a] for t in described]
        said = [x for x in lv if x is not None]
        axes[a] = {
            'yes': sum(1 for x in said if x >= 1),          # teas whose description mentions it
            'low': sum(1 for x in said if x == 0),          # teas said to be low in it
            'mean': (sum(said) / len(said)) if said else None,
        }
    words = Counter()
    for t in described:
        for w in t.get('taste_words') or []:
            if w['kind'] == 'axis' and w['mod'] != 'not':
                words[w['w']] += 1
    return {'teas': mine, 'described': described, 'axes': axes, 'words': words}


def cultivar_level(stats):
    """A cultivar's profile, for teas with no notes of their own: the rounded mean
    level its described teas get on each axis (None where no tea says)."""
    out = []
    for a in T.AXIS_KEYS:
        m = stats['axes'][a]['mean']
        out.append(None if m is None or len(stats['described']) < 2 else round(m))
    return out


# ── pieces of page ─────────────────────────────────────────────────────────

def cite(refs, src, idx):
    """Superscript source numbers, numbered in order of first use on the page."""
    out = []
    for r in refs:
        if r not in idx:
            idx[r] = len(idx) + 1
        out.append(f'<a href="#src-{idx[r]}" class="ref">{idx[r]}</a>')
    return '<sup>' + ','.join(out) + '</sup>'


def source_list(idx, src):
    items = ''
    for r, n in sorted(idx.items(), key=lambda x: x[1]):
        s = src[r]
        items += (f'<li id="src-{n}"><a href="{esc(s.get("url", ""))}" rel="noopener">{esc(s["title"])}</a>'
                  f' <span class="small">· {esc(s["publisher"])} · {esc(s.get("tier", ""))}</span></li>')
    return f'<ol class="srcs">{items}</ol>'


def mini(levels, title=''):
    """Six tiny dot-rows for a tea: S U A C V N, 0–3 dots; a dash where not described."""
    cells = ''
    for (a, label, _), v in zip(T.AXES, levels):
        if v is None:
            dots = '<span class="md-na">–</span>'
        else:
            dots = ''.join(f'<i class="{"on" if i < v else ""}"></i>' for i in range(3)) if v else '<span class="md-low">low</span>'
        cells += f'<span class="md" title="{label}: {LEVEL_WORD[v]}"><b>{label[0]}</b>{dots}</span>'
    return f'<span class="mini" role="img" aria-label="{esc(title)} taste: ' + \
           esc('; '.join(f'{l} {LEVEL_WORD[v]}' for (_, l, _), v in zip(T.AXES, levels))) + f'">{cells}</span>'


def share_bars(stats, overall):
    """For each taste: the share of this cultivar's described teas that mention it,
    with a tick at the share across every described matcha."""
    n = len(stats['described'])
    rows = ''
    for a, label, blurb in T.AXES:
        ax = stats['axes'][a]
        pct = 100 * ax['yes'] / n if n else 0
        low = 100 * ax['low'] / n if n else 0
        o = overall[a]
        rows += f'''<div class="sb">
  <span class="sb-l" title="{esc(blurb)}">{label}</span>
  <span class="sb-track" role="img" aria-label="{label}: mentioned for {ax['yes']} of {n} teas ({pct:.0f}%); across all matcha {o:.0f}%">
    <span class="sb-low" style="width:{low:.0f}%" title="said to be low: {ax['low']}"></span>
    <span class="sb-fill" style="width:{pct:.0f}%"></span><span class="sb-tick" style="left:{o:.0f}%"></span>
  </span>
  <span class="sb-v">{ax['yes']}<span class="small"> of {n}</span>{f' <span class="small">· {ax["low"]} low</span>' if ax['low'] else ''}</span>
</div>'''
    return rows


def overall_shares(teas, profs):
    described = [t for t in teas if any(v is not None for v in profs[t['id']]['levels'].values())]
    n = len(described) or 1
    return {a: 100 * sum(1 for t in described if (profs[t['id']]['levels'][a] or 0) >= 1) / n for a in T.AXIS_KEYS}, len(described)


# ── pages ──────────────────────────────────────────────────────────────────

def cultivar_page(c, stats, overall, n_all, src, shop_link, clean_name):
    idx = {}
    up = '../../'
    if c.get('meaning'):
        for r in c['meaning']['refs']:
            idx.setdefault(r, len(idx) + 1)
    facts = ''.join(f'<div><dt>{esc(f["k"])}</dt><dd>{esc(f["v"])}{cite(f["refs"], src, idx)}</dd></div>' for f in c.get('facts', []))
    meaning = c.get('meaning')
    meaning_html = f'<p class="lede-sm">{esc(meaning["text"])}{cite(meaning["refs"], src, idx)}</p>' if meaning else ''
    lit = ''.join(f'<li>{esc(x["text"])}{cite(x["refs"], src, idx)}</li>' for x in c.get('taste', []))
    sci = ''.join(f'<li>{esc(x["text"])}{cite(x["refs"], src, idx)}</li>' for x in c.get('science', []))
    gtk = c.get('good_to_know')
    gtk_html = (f'<p class="callout">{esc(gtk["text"])}{cite(gtk["refs"], src, idx)}</p>' if isinstance(gtk, dict) else '')
    n, nd = len(stats['teas']), len(stats['described'])
    top_words = ', '.join(f'{esc(w)} <span class="small">×{k}</span>' for w, k in stats['words'].most_common(12))
    shops = Counter(t['shop'] for t in stats['teas'])
    shop_line = ', '.join(f'{SHOP_NAMES[s]} {k}' for s, k in shops.most_common())

    if nd >= 2:
        shop_sec = f'''<p>{nd} of the {n} {esc(c["name"])} teas in MatchaLove have tasting notes. Each bar is the share of those
  that mention the taste; the thin line is the share across all {n_all} described matcha, so a bar past its line means the shops
  bring that taste up for {esc(c["name"])} more than usual. Pale ends are teas the shop says are <em>low</em> in it ("no bitterness", "smooth").</p>
  <div class="share-bars">{share_bars(stats, overall)}</div>
  <p class="small">Words the shops use most: {top_words or "–"}</p>'''
    elif n:
        shop_sec = f'<p>Only {nd} of the {n} {esc(c["name"])} teas here has tasting notes, too few to say how the shops describe it. The teas are listed below.</p>'
    else:
        shop_sec = '<p>No tea in the shop catalogs names this cultivar yet.</p>'

    rows = ''
    for t in sorted(stats['teas'], key=lambda t: (t.get('_lv') is None, clean_name(t['name']).lower())):
        lv = t['_lv']
        has = any(v is not None for v in lv)
        note = (t.get('taste') or {}).get('value')
        rows += (f'<li class="ct"><a href="{esc(shop_link(t["url"], t["shop"]))}" rel="noopener">{esc(clean_name(t["name"])[:90])}</a>'
                 f'<span class="ct-m">{SHOP_NAMES[t["shop"]]}{" · " + esc(", ".join(t.get("prefecture") or [])) if t.get("prefecture") else ""}</span>'
                 + (mini(lv, clean_name(t['name'])) if has else '<span class="small">no tasting notes from the shop</span>')
                 + (f'<span class="ct-note">“{esc(note[:140])}”</span>' if note else '') + '</li>')

    desc = (f'{c["name"]} ({c.get("jp", "")}): where it comes from, how it is grown, what growers and researchers say it tastes like, '
            f'and how {n} shop listings describe it.')
    return head(f'{c["name"]}: a matcha cultivar', desc, f'cultivars/{c["slug"]}/', up) + f'''
<section class="hero hero-learn hero-cult">
  <div class="hero-in">
    <p class="kicker"><a href="../">Cultivars</a> · {esc(c.get("family", ""))}</p>
    <h1>{esc(c["name"])} <span class="jp">{esc(c.get("jp", ""))}</span></h1>
    {meaning_html}
    <p class="small cult-count">{n} teas in MatchaLove{": " + shop_line if n else ""}</p>
  </div>
</section>
<main class="learn-main lesson-wrap">
<section class="lesson"><h2>The plant</h2><dl class="facts cult-facts">{facts}</dl>{gtk_html}</section>
<section class="lesson"><h2>What it tastes like</h2>
  <h3 class="sub">What growers, researchers and sellers say</h3><ul class="lit">{lit or "<li>Nothing published that we can cite yet.</li>"}</ul>
  <h3 class="sub">What the shops say about its teas</h3>{shop_sec}
</section>
{f'<section class="lesson"><h2>The science</h2><ul class="lit">{sci}</ul></section>' if sci else ''}
<section class="lesson"><h2>{esc(c["name"])} matcha in MatchaLove</h2>
  <p class="small">Dots: <b>S</b>weet · <b>U</b>mami · <b>A</b>stringent · <b>C</b>reamy · <b>V</b>egetal · <b>N</b>utty, from none to three, read from each shop&rsquo;s description; &ldquo;low&rdquo; means the shop says so; a dash means it doesn&rsquo;t say.
  <a href="{up}taste/?like={esc(c["slug"])}">Find matcha that taste like {esc(c["name"])} →</a></p>
  <ul class="ct-list">{rows or "<li>None yet.</li>"}</ul>
</section>
<section class="lesson sources"><h2>Sources</h2>{source_list(idx, src)}</section>
</main>
''' + foot(up)


def index_page(cults, stats_by, overall, n_all):
    up = '../'
    cards = ''
    for c in cults:
        st = stats_by[c['slug']]
        n, nd = len(st['teas']), len(st['described'])
        harvest = next((f['v'] for f in c.get('facts', []) if f['k'] == 'Harvest'), '')
        parents = next((f['v'] for f in c.get('facts', []) if f['k'] in ('Parents', 'Selected')), '')
        lit = (c.get('taste') or [{}])[0].get('text', '')
        lean = ''
        if nd >= 3:
            ups = sorted(((100 * st['axes'][a]['yes'] / nd - overall[a], label) for a, label, _ in T.AXES), reverse=True)
            lean = ' · '.join(label for d, label in ups[:2] if d > 5)
        cards += f'''<a class="cc" href="{esc(c["slug"])}/">
  <span class="cc-top"><span class="cc-name">{esc(c["name"])}</span><span class="cc-jp">{esc(c.get("jp", ""))}</span></span>
  <span class="cc-fam">{esc(c.get("family", ""))}{" · " + str(n) + " teas" if n else ""}</span>
  <span class="cc-lit">{esc(clip(lit, 150))}</span>
  <span class="cc-meta">{("<b>Shops lean:</b> " + esc(lean) + "<br>") if lean else ""}{("<b>Parents:</b> " + esc(clip(parents, 80)) + "<br>") if parents else ""}{("<b>Harvest:</b> " + esc(clip(harvest, 80))) if harvest else ""}</span>
</a>'''
    desc = (f'{len(cults)} matcha cultivars, from Okumidori and Yabukita to the old Uji selections Samidori, Asahi and Gokou: where each came from, '
            'how it tastes, and the teas made from it.')
    return head('Matcha cultivars: the plants behind the powder', desc, 'cultivars/', up) + f'''
<section class="hero hero-learn">
  <div class="hero-in">
    <p class="kicker">MatchaLove · Cultivars</p>
    <h1>The plants behind <em>the powder</em></h1>
    <p class="lede">A cultivar is a named tea plant, kept true by cuttings, like a hop variety or a wine grape. It sets the starting point for the bowl:
    how sweet, how brothy, how green. Here are the {len(cults)} that show up in the shops, with where each came from and how it tastes.</p>
    <p><a class="btn" href="../taste/">Dial in your taste and find your matcha →</a></p>
  </div>
</section>
<main class="learn-main lesson-wrap">
<section class="lesson">
  <h2>Three families</h2>
  <p><b>The Uji selections</b> (Samidori, Asahi, Gokou, Ujihikari) were picked from Kyoto&rsquo;s own seed-grown tea plants for shaded tea; Samidori, Asahi and Gokou date from the 1930s to the 1950s and were never put on the national register. Tenmyo is a newer Uji cultivar grown from Samidori seed.
  <b>The bred crosses</b> (Okumidori, Saemidori, Kanayamidori, Tsuyuhikari, Seimei, Kirari 31) came from Japan&rsquo;s national and prefectural tea research stations, and every one has Yabukita somewhere in its family tree.
  And <b>Yabukita</b> itself, found by a Shizuoka farmer in 1908, still covers about three-quarters of Japan&rsquo;s tea fields. Two more round out the list: Sayamakaori, a Yabukita seedling from Saitama, and Sakimidori, a national cross. Each page cites its sources.</p>
  <div class="cc-grid">{cards}</div>
</section>
</main>
''' + foot(up)


def taste_page(n_rows, n_desc):
    up = '../'
    dials = ''
    for a, label, blurb in T.AXES:
        opts = ''.join(f'<label><input type="radio" name="d-{a}" value="{v}"{" checked" if v == "" else ""}><span>{t}</span></label>'
                       for v, t in (('', 'Any'), ('0', 'None'), ('1', 'A little'), ('2', 'Some'), ('3', 'Lots')))
        dials += f'''<fieldset class="dial" data-axis="{a}"><legend><b>{label}</b> <span class="small">{esc(blurb)}</span></legend><div class="seg">{opts}</div></fieldset>'''
    return head('Find your matcha: dial in the taste', 'Set how sweet, brothy, bitter, creamy, green and nutty you like it, tell it which matcha you loved or didn\'t, and MatchaLove ranks every tea it knows by how close it comes.', 'taste/', up, 'tastepage') + f'''
<section class="hero hero-learn">
  <div class="hero-in">
    <p class="kicker">MatchaLove · Find your matcha</p>
    <h1>Dial in <em>your</em> taste</h1>
    <p class="lede">Set the six dials to how you like it. Tell it which matcha you&rsquo;ve tried and whether you loved it. Every tea with tasting notes moves up or down to match.</p>
  </div>
</section>
<main class="learn-main lesson-wrap finder">
<section class="lesson">
  <h2>How do you like it?</h2>
  <form id="dials" class="dials">{dials}
    <div class="presets"><span class="small">Or start from:</span>
      <button type="button" data-preset="sweet:2,umami:3,astringent:0,creamy:2">Smooth &amp; brothy</button>
      <button type="button" data-preset="sweet:3,astringent:0,creamy:3">Sweet &amp; creamy</button>
      <button type="button" data-preset="astringent:2,vegetal:3,sweet:1">Bright &amp; grassy</button>
      <button type="button" data-preset="nutty:3,astringent:1">Nutty &amp; toasty</button>
      <button type="button" data-preset="">Reset</button></div>
  </form>
</section>
<section class="lesson">
  <h2>Matcha you&rsquo;ve tried</h2>
  <p>Type a tea and give it a 👍 or a 👎. Teas like your 👍 move up; teas like your 👎 move down. Kept in this browser only.</p>
  <div class="tried-add"><input id="tried-q" type="search" placeholder="e.g. Uji Okumidori Miyako" autocomplete="off" aria-label="Find a matcha you've tried"><ul id="tried-sug" class="sug" role="listbox"></ul></div>
  <ul id="tried" class="tried"></ul>
</section>
<section class="lesson">
  <h2>Your matches</h2>
  <div class="finder-opts"><label><input type="checkbox" id="opt-cult"> Include teas without tasting notes, using their cultivar&rsquo;s profile</label>
    <label>Shop <select id="opt-shop"><option value="">Any</option><option value="yunomi">Yunomi</option><option value="kettl">Kettl</option><option value="nio">Nio Teas</option><option value="ippodo">Ippodo</option></select></label></div>
  <p id="match-count" class="count" aria-live="polite"></p>
  <ol id="matches" class="matches"></ol>
</section>
<section class="lesson" id="how">
  <h2>How the profiles are made</h2>
  <p>No lab has measured these teas, and most shops don&rsquo;t draw taste charts. What they do have is their own descriptions. MatchaLove reads every description for taste words, and keeps each one alongside the sentence it came from:</p>
  <ul class="lit">
    <li><b>Sweet</b>: sweet, honeyed, caramel. <b>Umami</b>: umami, savoury, brothy, dashi, seaweed. <b>Astringent</b>: astringent, bitter, tannic, dry finish. <b>Creamy</b>: creamy, milky, thick, full-bodied, velvety, buttery. <b>Vegetal</b>: vegetal, grassy, spinach, edamame. <b>Nutty</b>: nutty, chestnut, almond, cocoa, roasted, toasty.</li>
    <li>&ldquo;A hint of&rdquo;, &ldquo;light&rdquo; or &ldquo;subtle&rdquo; counts half. A denied taste (&ldquo;no bitterness&rdquo;, &ldquo;less astringency&rdquo;) counts as <em>low</em>, and &ldquo;smooth&rdquo;, &ldquo;mellow&rdquo;, &ldquo;soft&rdquo; and &ldquo;gentle&rdquo; count as low astringency. A word repeated in one sentence counts once.</li>
    <li>Sentences a shop pastes onto many teas (grade scales, shipping notes) are skipped: they say nothing about this tea.</li>
    <li>From those words each taste gets a level: not described, low, a little, some, or lots (lots means three or more mentions).</li>
  </ul>
  <p>So a profile shows how a shop <em>describes</em> a tea, not a measurement, and every shop writes in its own way: some describe taste in detail, others only briefly.
  {n_desc} of {n_rows} teas have enough words to place. The one tea with a printed taste chart (the Nio card in <a href="../#cupboard">the cupboard</a>) is a different scale and isn&rsquo;t mixed in.</p>
  <p>Ranking: for each dial you set, the gap between your setting and the tea&rsquo;s level (a taste the shop never mentions counts as a small gap, not zero and not a big one).
  Your 👍 teas pull their neighbours up, your 👎 teas push theirs down. Scores are out of 100: 100 means every dial you set matches (and, if you liked a tea, this one sits right on it). Teas close to a 👎 lose points.</p>
</section>
</main>
<script src="../taste.js" defer></script>
''' + foot(up)


def build(teas, shop_link_fn, clean_name):
    """Write docs/cultivars/**, docs/taste/ and docs/taste-data.js."""
    src = yaml.safe_load((DATA / 'sources.yml').read_text())
    cults = yaml.safe_load((DATA / 'cultivars.yml').read_text())
    profs = tea_profiles(teas)
    overall, n_all = overall_shares(teas, profs)
    for t in teas:
        lv = profs[t['id']]['levels']
        t['_lv'] = [lv[a] for a in T.AXIS_KEYS]
    stats_by = {c['slug']: cultivar_stats(c['name'], teas, profs) for c in cults}
    # order the index: most teas first, then the rest by name
    cults.sort(key=lambda c: (-len(stats_by[c['slug']]['teas']), c['name']))
    (DOCS / 'cultivars').mkdir(exist_ok=True)
    (DOCS / 'cultivars' / 'index.html').write_text(index_page(cults, stats_by, overall, n_all))
    for c in cults:
        d = DOCS / 'cultivars' / c['slug']
        d.mkdir(exist_ok=True)
        (d / 'index.html').write_text(cultivar_page(c, stats_by[c['slug']], overall, n_all, src, shop_link_fn, clean_name))

    # Find your matcha: compact rows for the browser
    cult_lv = {c['name']: cultivar_level(stats_by[c['slug']]) for c in cults}
    slug_of = {c['name']: c['slug'] for c in cults}
    rows = []
    for t in teas:
        lv = t['_lv']
        ev = profs[t['id']]['evidence']
        def say(o):   # how to quote a word back: "smooth" stays smooth; a denied word reads "no bitterness"
            if o['mod'] != 'not' or re.fullmatch(T.SOFTENERS, o['w']):
                return o['w']
            return 'no ' + o['w']
        why = {a: sorted({say(o) for o in ev[a]})[:4] for a in T.AXIS_KEYS if ev[a]}
        cv = (t.get('cultivar_best') or [None])[0]
        rows.append({'id': t['id'], 'n': clean_name(t['name']), 's': t['shop'], 'u': shop_link_fn(t['url'], t['shop']),
                     'c': t.get('cultivar_best') or [], 'cs': slug_of.get(cv), 'f': t.get('prefecture') or [],
                     'lv': lv, 'cl': cult_lv.get(cv) if cv else None, 'w': why,
                     'x': round(t['price_per_g'] * 30, 2) if t.get('price_per_g') else None, 'cur': t.get('currency')})
    rows.sort(key=lambda r: r['n'].lower())
    n_desc = sum(1 for r in rows if sum(v is not None for v in r['lv']) >= 2)
    payload = {'axes': [{'k': a, 'l': l} for a, l, _ in T.AXES], 'teas': rows,
               'cultivars': {c['slug']: {'name': c['name'], 'lv': cult_lv[c['name']]} for c in cults}, 'shops': SHOP_NAMES}
    (DOCS / 'taste-data.js').write_text('window.TASTE=' + json.dumps(payload, ensure_ascii=False, separators=(',', ':')) + ';\n')
    (DOCS / 'taste').mkdir(exist_ok=True)
    (DOCS / 'taste' / 'index.html').write_text(taste_page(len(rows), n_desc).replace(
        '<script src="../taste.js" defer></script>', '<script src="../taste-data.js" defer></script><script src="../taste.js" defer></script>'))
    return {'cultivars': len(cults), 'described': n_desc, 'teas': len(rows)}
