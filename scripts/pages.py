"""The learning pages: one page per cultivar, the cultivar index, and Find your matcha.

Called by site.py. Everything comes from data/: data/cultivars.yml for what growers,
researchers and sellers say about each plant, and the taste words in the shop
observations for how each shop describes each tea (scored by taste.profile()).
"""
import html, json, re, urllib.parse
from collections import Counter
from pathlib import Path
import yaml
import taste as T

ROOT = Path(__file__).resolve().parent.parent
DATA, DOCS = ROOT / 'data', ROOT / 'docs'
SHOP_NAMES = {'yunomi': 'Yunomi', 'kettl': 'Kettl', 'nio': 'Nio Teas', 'ippodo': 'Ippodo', 'mizuba': 'Mizuba', 'naoki': 'Naoki Matcha', 'jadeleaf': 'Jade Leaf'}
AFF = {}


def aff_active():
    return any(((v or {}).get('param') or (v or {}).get('tag') or ('awin' if (v or {}).get('awin') and v.get('joined') else '')).strip() for v in AFF.values() if isinstance(v, dict))


def amazon_tag():
    return ((AFF.get('amazon') or {}).get('tag') or '').strip()


AMAZON = yaml.safe_load((DATA / 'amazon.yml').read_text()) or {}


def amazon_url(tea_id):
    """The Amazon page for a tea Amazon really sells (data/amazon.yml), or None."""
    a = AMAZON.get(tea_id)
    if not a or not amazon_tag():
        return None
    tag = urllib.parse.quote(amazon_tag())
    if a.get('asin'):
        return f"https://www.amazon.com/dp/{a['asin']}?tag={tag}"
    return f"https://www.amazon.com/s?k={urllib.parse.quote_plus(a['search'])}&tag={tag}"


def amazon_teas(teas):
    """One tea per Amazon page, the shop size that matches it best, for "the closest one Amazon has"."""
    best = {}
    for t in teas:
        a = AMAZON.get(t['id'])
        if a:
            k = a.get('asin') or a['search']
            if k not in best or (best[k][0] and not a.get('size')):
                best[k] = (bool(a.get('size')), t)
    return [t for _, t in best.values()]


def shop_rel(shop):
    """Only links that pay us are marked sponsored."""
    a = AFF.get(shop) or {}
    return 'noopener sponsored' if (a.get('param') or '').strip() or (a.get('awin') and a.get('joined')) else 'noopener'


def disclosure():
    """One honest line, shown only once some link actually earns a commission."""
    if not aff_active():
        return ''
    shops = [SHOP_NAMES[s] for s in SHOP_NAMES if 'sponsored' in shop_rel(s)]
    who = ('Amazon links' if amazon_tag() else '') + ((' and links to ' if amazon_tag() else 'Links to ') + ', '.join(shops) if shops else '')
    return ('<p class="disclose">' + ('As an Amazon Associate I earn from qualifying purchases. ' if amazon_tag() else '')
            + f'{who} pay MatchaLove a small commission, at no extra cost to you. Links to the other tea shops pay nothing. '
            + 'None of it changes what a page says about a tea.</p>')
LEVEL_WORD = {None: 'not described', 0: 'said to be low', 1: 'a little', 2: 'some', 3: 'lots'}
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,400;0,600;0,900;1,400;1,600&family=Libre+Baskerville:ital,wght@0,400;0,700;1,400&family=DM+Mono:wght@300;400;500&display=swap" rel="stylesheet">')


def esc(s):
    return html.escape(str(s if s is not None else ''))


def clip(s, n):
    """Shorten at a word boundary, with an ellipsis."""
    s = str(s or '')
    return s if len(s) <= n else s[:n].rsplit(' ', 1)[0].rstrip(',;:') + '…'


def crumbs_ld(path, title):
    """Breadcrumbs for search results: MatchaLove > section > this page."""
    base = 'https://brooksgroves.com/matchalove/'
    trail = [('MatchaLove', base)]
    parts = path.strip('/').split('/') if path.strip('/') else []
    if parts and parts[0] == 'cultivars':
        trail.append(('Cultivars', base + 'cultivars/'))
    elif parts and parts[0] == 'tea':
        trail.append(('All teas', base + 'tea/'))
    elif parts and parts[0] == 'taste':
        trail.append(('Find your matcha', base + 'taste/'))
    if len(parts) > 1:
        trail.append((title, base + path))
    if len(trail) < 2:
        return ''
    ld = {'@context': 'https://schema.org', '@type': 'BreadcrumbList',
          'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': u} for i, (n, u) in enumerate(trail)]}
    return '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace('<', '\\u003c') + '</script>\n'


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
{crumbs_ld(path, title)}</head>
<body class="learn {body_class}">
<header class="top">
  <a class="home" href="https://brooksgroves.com/">Brooks Groves</a>
  <nav><a href="{up}">MatchaLove</a><a href="{up}cultivars/">Cultivars</a><a href="{up}taste/">Find your matcha</a><a href="{up}tea/">Every tea</a><a href="{up}learn/">Learn</a></nav>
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
        rows += (f'<li class="ct"><a href="{up}{tea_path(t)}">{esc(clean_name(t["name"])[:90])}</a>'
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
    shop_opts = ''.join(f'<option value="{k}">{esc(v)}</option>' for k, v in sorted(SHOP_NAMES.items(), key=lambda kv: kv[1]))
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
    <label>Shop <select id="opt-shop"><option value="">Any</option>{shop_opts}</select></label></div>
  <p id="match-count" class="count" aria-live="polite"></p>
  <ol id="matches" class="matches"></ol>
  {disclosure()}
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


def build(teas, shop_link_fn, clean_name, aff=None):
    global AFF
    AFF = aff or {}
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
        rows.append({'id': t['id'], 'n': clean_name(t['name']), 's': t['shop'], 'u': shop_link_fn(t['url'], t['shop']), 'pg': tea_path(t),
                     'c': t.get('cultivar_best') or [], 'cs': slug_of.get(cv), 'f': t.get('prefecture') or [],
                     'lv': lv, 'cl': cult_lv.get(cv) if cv else None, 'w': why,
                     'a': amazon_url(t['id']),
                     'x': round(t['price_per_g'] * 30, 2) if t.get('price_per_g') else None, 'cur': t.get('currency')})
    rows.sort(key=lambda r: r['n'].lower())
    n_desc = sum(1 for r in rows if sum(v is not None for v in r['lv']) >= 2)
    payload = {'axes': [{'k': a, 'l': l} for a, l, _ in T.AXES], 'teas': rows,
               'cultivars': {c['slug']: {'name': c['name'], 'lv': cult_lv[c['name']]} for c in cults}, 'shops': SHOP_NAMES}
    (DOCS / 'taste-data.js').write_text('window.TASTE=' + json.dumps(payload, ensure_ascii=False, separators=(',', ':')) + ';\n')
    (DOCS / 'taste').mkdir(exist_ok=True)
    (DOCS / 'taste' / 'index.html').write_text(taste_page(len(rows), n_desc).replace(
        '<script src="../taste.js" defer></script>', '<script src="../taste-data.js" defer></script><script src="../taste.js" defer></script>'))
    n_pages = build_teas(teas, shop_link_fn, clean_name, cult_lv)
    (DOCS / 'tea' / 'index.html').write_text(all_teas_page(teas, clean_name))
    return {'cultivars': len(cults), 'described': n_desc, 'teas': len(rows), 'tea_pages': n_pages}


# ── one page per tea ───────────────────────────────────────────────────────

def tea_path(t):
    """tea/<shop>/<handle>/ : stable, from the shop's own product handle."""
    shop, handle = t['id'].split('/', 1)
    h = re.sub(r'-+', '-', re.sub(r'[^a-z0-9-]', '-', handle.lower())).strip('-')[:90] or 'tea'
    return f'tea/{shop}/{h}/'


AXIS_PLAIN = {'sweet': 'sweet', 'umami': 'savoury (umami)', 'astringent': 'astringent', 'creamy': 'creamy',
              'vegetal': 'green and vegetal', 'nutty': 'nutty'}


def plain_summary(lv):
    """One plain sentence from the levels."""
    hi = [AXIS_PLAIN[a] for a, v in zip(T.AXIS_KEYS, lv) if v and v >= 2]
    mid = [AXIS_PLAIN[a] for a, v in zip(T.AXIS_KEYS, lv) if v == 1]
    low = [AXIS_PLAIN[a] for a, v in zip(T.AXIS_KEYS, lv) if v == 0]
    def join(x):
        return x[0] if len(x) == 1 else ', '.join(x[:-1]) + ' and ' + x[-1]
    bits = []
    if hi:
        bits.append('mostly ' + join(hi))
    if mid:
        bits.append(('with a little ' if hi else 'a little ') + join(mid).replace('savoury (umami)', 'umami'))
    s = 'The shop describes it as ' + ', '.join(bits) if bits else ''
    if low:
        s += ('; ' if s else 'The shop says it is ') + ('low in ' if s else 'low in ') + join(low).replace('astringent', 'astringency').replace('sweet', 'sweetness')
    return (s + '.') if s else 'The shop gives no tasting notes for this tea.'


def why_lines(lv):
    """Short, plain links from the profile to the science on the Learn page."""
    out = []
    lvd = dict(zip(T.AXIS_KEYS, lv))
    if (lvd['umami'] or 0) >= 1 or (lvd['sweet'] or 0) >= 1:
        out.append(('Sweet and savoury come from shade.', 'Weeks under cover push the leaf toward theanine, the savoury amino acid, and away from bitter catechins.', 'shade'))
    if lvd['astringent'] is not None and lvd['astringent'] >= 2:
        out.append(('The astringency is catechins.', 'They are the compounds mostly behind tea\'s bitter, puckery edge, and a leaf that gets more sun makes more of them.', 'shade'))
    if lvd['astringent'] == 0:
        out.append(('Smooth means few catechins.', 'A well-shaded leaf makes fewer of the compounds that turn tea bitter and dry.', 'shade'))
    if (lvd['vegetal'] or 0) >= 1:
        out.append(('That green taste comes with a green colour.', 'Shaded leaves build extra chlorophyll, which light and heat break down: keep the tin cold and dark.', 'green'))
    out.append(('The grade on the tin is the shop\'s own call.', 'No official standard defines "ceremonial"; colour, aroma, taste and freshness tell you more.', 'grades'))
    return out


def nearest(t, teas, k=5, lv=None):
    lv = lv or t['_lv']
    if sum(v is not None for v in lv) < 2:
        return []
    def d(o):
        s = n = 0
        for a, b in zip(lv, o['_lv']):
            if a is None and b is None:
                continue
            s += 0.9 if (a is None or b is None) else abs(a - b); n += 1
        return s / n if n else 9
    cands = [o for o in teas if o['id'] != t['id'] and sum(v is not None for v in o['_lv']) >= 3]
    return sorted(cands, key=lambda o: (d(o), o['name']))[:k]


def tea_page(t, teas, cults_by_name, src, shop_link_fn, clean_name, cult_lv=None):
    up = '../../../'
    idx = {}
    name = clean_name(t['name'])
    lv = t['_lv']
    prof = T.profile(t.get('taste_words'))
    cvs = t.get('cultivar_best') or []
    grade = next((g for k in ('tag', 'title', 'tags') for g in (t['grade'].get(k) or [])), None)
    price = (f'{"¥" + format(round(t["price_per_g"] * 30), ",") if t.get("currency") == "JPY" else "$" + format(t["price_per_g"] * 30, ".2f")} per 30 g'
             if t.get('price_per_g') else None)
    buy = shop_link_fn(t['url'], t['shop'])
    note = (t.get('taste') or {}).get('value')

    # at a glance: one bar per taste. With no notes of its own, show its cultivar's typical profile, labelled.
    own = sum(v is not None for v in lv) >= 1
    borrowed = None
    if not own and len(cvs) == 1 and cult_lv and cult_lv.get(cvs[0]) and sum(v is not None for v in cult_lv[cvs[0]]) >= 2:
        borrowed = cult_lv[cvs[0]]
    show = lv if own else (borrowed or lv)
    bars = ''
    for (a, label, blurb), v in zip(T.AXES, show):
        words = sorted({('no ' + o['w'] if o['mod'] == 'not' and not re.fullmatch(T.SOFTENERS, o['w']) else o['w']) for o in prof['evidence'][a]})[:4]
        w = '' if v is None else ' '.join('<i class="on"></i>' if i < v else '<i></i>' for i in range(3)) if v else '<span class="md-low">low</span>'
        bars += (f'<div class="tg"><span class="tg-l" title="{esc(blurb)}">{label}</span><span class="tg-d">{w or "<span class=md-na>not described</span>"}</span>'
                 f'<span class="tg-w">{esc(", ".join(words))}</span></div>')
    tags = ', '.join(t_ for t_ in prof['tags'] if t_ in ('floral', 'fruity', 'bright', 'bold', 'delicate'))

    # cultivar blocks
    cult_html = ''
    for cv in cvs:
        c = cults_by_name.get(cv)
        if not c:
            cult_html += f'<div class="cv"><h3>{esc(cv)}</h3><p>No cultivar page yet.</p></div>'
            continue
        facts = ''.join(f'<li><b>{esc(f["k"])}:</b> {esc(f["v"])}{cite(f["refs"], src, idx)}</li>' for f in c.get('facts', [])[:3])
        lit = ''.join(f'<li>{esc(x["text"])}{cite(x["refs"], src, idx)}</li>' for x in c.get('taste', [])[:2])
        sci = ''.join(f'<li>{esc(x["text"])}{cite(x["refs"], src, idx)}</li>' for x in c.get('science', []))
        cult_html += f'''<div class="cv"><h3><a href="{up}cultivars/{c["slug"]}/">{esc(c["name"])}</a> <span class="jp">{esc(c.get("jp", ""))}</span></h3>
  <p class="small">{esc(c.get("family", ""))}</p><ul class="lit">{facts}</ul>
  <p class="sub-k">What it tastes like, by reputation</p><ul class="lit">{lit}</ul>
  {f'<p class="sub-k">The chemistry</p><ul class="lit">{sci}</ul>' if sci else ''}
  <p><a href="{up}cultivars/{c["slug"]}/">All about {esc(c["name"])} →</a></p></div>'''
    if len(cvs) > 1:
        cult_html = f'<p>A blend of {len(cvs)} cultivars, each bringing its own character:</p>' + cult_html
    if not cvs:
        cult_html = '<p>The shop doesn&rsquo;t say which cultivar this is. <a href="' + up + 'cultivars/">Meet the cultivars</a> to see what&rsquo;s out there.</p>'

    why = ''.join(f'<li><b>{esc(h)}</b> {esc(b)} <a href="{up}learn/#{sec}">The science, with sources →</a></li>' for h, b, sec in why_lines(lv))

    # similar
    sims = nearest(t, teas, lv=None if own else borrowed)
    sim_html = ''.join(f'<li class="ct"><a href="{up}{tea_path(o)}">{esc(clean_name(o["name"])[:80])}</a> <span class="ct-m">{SHOP_NAMES[o["shop"]]}{" · " + esc(", ".join(o.get("cultivar_best") or [])) if o.get("cultivar_best") else ""}</span>{mini(o["_lv"], clean_name(o["name"]))}</li>' for o in sims)
    same = [o for o in teas if o['id'] != t['id'] and cvs and set(cvs) & set(o.get('cultivar_best') or [])][:6]
    same_html = ''.join(f'<li class="ct"><a href="{up}{tea_path(o)}">{esc(clean_name(o["name"])[:80])}</a> <span class="ct-m">{SHOP_NAMES[o["shop"]]}</span></li>' for o in same)

    # deep dive
    ev_rows = ''.join(f'<tr><td>{esc(o["w"])}</td><td>{esc(o["taste"])}</td><td>{ {"": "counts 1", "hint": "hedged: ½", "not": "says low"}[o["mod"]] }</td><td>{esc(o.get("src", ""))}</td><td class="q">{esc(o["q"])}</td></tr>'
                      for o in (t.get('taste_words') or []))
    scoring = ''
    for a, label, _ in T.AXES:
        e = prof['evidence'][a]
        pos = sum(0.5 if o['mod'] == 'hint' else 1 for o in e if o['mod'] != 'not')
        neg = sum(1 for o in e if o['mod'] == 'not')
        scoring += f'<tr><td>{label}</td><td>{pos:g}</td><td>{neg}</td><td>{LEVEL_WORD[prof["levels"][a]]}</td></tr>'
    def where(field):
        f = t.get(field) or {}
        if isinstance(f, dict) and 'value' in f:
            return f'{esc(f["value"])} <span class="small">(from the {esc(f["from"])})</span>'
        if isinstance(f, dict):
            return '; '.join(f'{esc(", ".join(v))} <span class="small">(from the {esc(k)})</span>' for k, v in f.items()) or '–'
        return esc(f)
    record = ''.join(f'<tr><th>{k}</th><td>{v}</td></tr>' for k, v in (
        ('Shop', SHOP_NAMES[t['shop']]), ('Producer', where('producer')), ('Cultivar', where('cultivar')),
        ('Single cultivar', {True: 'yes', False: 'no (a blend)', None: 'not stated'}[t.get('single_cultivar')]),
        ('Place', where('place')), ('Prefecture', esc(', '.join(t.get('prefecture') or [])) or '–'),
        ('Grade', where('grade')), ('Organic', 'yes' if t.get('organic') else 'not stated'),
        ('Price', esc(price or '–')), ('Disagreements', esc('; '.join(t.get('disagrees') or [])) or 'none')))
    raw = json.dumps({k: v for k, v in t.items() if not k.startswith('_')}, ensure_ascii=False, indent=1)
    amz, amz_line = amazon_url(t['id']), ''
    if amz:
        size = AMAZON[t['id']].get('size')
        amz_line = f'Amazon&rsquo;s page is for the {esc(size)}. ' if size else ''
        amz_line = f'<p class="paid">{amz_line}The Amazon button is a paid link.</p>'
    elif own and amazon_tag():
        near = nearest(t, amazon_teas(teas), k=1)
        o = near[0] if near else None
        both = [(a, b) for a, b in zip(lv, o['_lv']) if a is not None and b is not None] if o else []
        if len(both) >= 3 and max(abs(a - b) for a, b in both) <= 1:   # alike on three tastes or more, or say nothing
            amz_line = (f'<p class="paid">Amazon doesn&rsquo;t seem to carry this one. The closest by taste that it does: <a href="{up}{tea_path(o)}">{esc(re.sub(r" *[(][^)]*[)]$", "", clean_name(o["name"])))}</a> '
                        f'from {SHOP_NAMES[o["shop"]]}. <a href="{esc(amazon_url(o["id"]))}" rel="noopener sponsored">See it on Amazon ↗</a> (paid link)</p>')

    meta = ' · '.join(x for x in [SHOP_NAMES[t['shop']], esc((t.get('producer') or {}).get('value', '')), esc(', '.join(t.get('prefecture') or [])), esc(grade or ''), 'organic' if t.get('organic') else ''] if x)
    chips = ''.join(f'<a class="chip" href="{up}cultivars/{cults_by_name[c]["slug"]}/">{esc(c)}</a>' if c in cults_by_name else f'<span class="chip">{esc(c)}</span>' for c in cvs)
    desc = f'{name}: how it tastes, the cultivar and the science behind it, teas like it, and every source.'
    return head(name, desc, tea_path(t), up, 'teapage') + f'''
<section class="hero hero-learn hero-tea">
  <div class="hero-in">
    <p class="kicker"><a href="{up}tea/">Every tea</a> · {meta}</p>
    <h1 class="tea-h1">{esc(name)}</h1>
    <p class="chips">{chips}</p>
    <p class="tea-buy">{f'<span class="tea-price">{esc(price)}</span>' if price else ''}<a class="btn btn-buy" href="{esc(buy)}" rel="{shop_rel(t["shop"])}">Buy at {SHOP_NAMES[t["shop"]]} ↗</a>
      {f'<a class="btn btn-amz" href="{esc(amz)}" rel="noopener sponsored">Buy on Amazon ↗</a>' if amz else ''}
      <a class="btn btn-ghost" href="{up}taste/?tea={esc(t["id"])}">Find teas like this →</a></p>
    {amz_line}
  </div>
</section>
<main class="learn-main lesson-wrap">
<nav class="toc toc-paper" aria-label="On this page"><a href="#glance">At a glance</a><a href="#why">Why it tastes this way</a><a href="#like">Teas like this</a><a href="#deep">Deep dive</a></nav>
<section class="lesson" id="glance"><p class="layer">Level 1 · The basics</p><h2>At a glance</h2>
  <p class="plain">{esc(plain_summary(lv)) if own else ("The shop gives no tasting notes for this tea." + (f" Here is how the shops describe {esc(cvs[0])} teas in general, as a starting point:" if borrowed else ""))}{(" Also called " + esc(tags) + ".") if tags else ""}</p>
  {f'<blockquote class="shopnote">“{esc(note)}”<cite>{SHOP_NAMES[t["shop"]]}</cite></blockquote>' if note else ''}
  {f'<div class="tgrid{" borrowed" if borrowed else ""}" role="table" aria-label="Taste, read from the shop&rsquo;s description">{bars}</div>' if (own or borrowed) else ''}
  {f'<p class="small">Typical of {esc(cvs[0])}: the rounded average across its teas with tasting notes. This tea may differ. <a href="{up}cultivars/{cults_by_name[cvs[0]]["slug"]}/">See {esc(cvs[0])}</a></p>' if borrowed else ''}
  <p class="small">Read from the shop&rsquo;s own words, not measured in a lab. <a href="{up}taste/#how">How</a></p>
  {disclosure()}
</section>
<section class="lesson" id="why"><p class="layer">Level 2 · Go deeper</p><h2>Why it tastes this way</h2>
  <h3 class="sub">The plant</h3>{cult_html}
  <h3 class="sub">The growing</h3><ul class="lit why">{why}</ul>
</section>
<section class="lesson" id="like"><h2>Teas like this</h2>
  {f'<p class="small">Closest by taste{" to a typical " + esc(cvs[0]) if borrowed else ""}, across every shop:</p><ul class="ct-list sim">{sim_html}</ul>' if sim_html else '<p>Not enough tasting notes to match this one by taste.</p>'}
  {f'<h3 class="sub">Also {esc(" and ".join(cvs))}</h3><ul class="ct-list same">{same_html}</ul>' if same_html else ''}
</section>
<section class="lesson" id="deep"><p class="layer">Level 3 · The deep dive</p><h2>For the nerds</h2>
  <p>Everything behind this page, so you can check the work.</p>
  <details open><summary>The record, field by field, and where each came from</summary><table class="rec">{record}</table></details>
  <details><summary>Every taste word the shop used ({len(t.get("taste_words") or [])})</summary>
    {f'<div class="tblwrap"><table class="ev"><thead><tr><th>Word</th><th>Taste</th><th>Counts as</th><th>From</th><th>Sentence</th></tr></thead><tbody>{ev_rows}</tbody></table></div>' if ev_rows else '<p>None.</p>'}</details>
  <details><summary>How the levels were worked out</summary>
    <p>Each mention counts 1, a hedged one (&ldquo;a hint of&rdquo;) &frac12;. A taste with no mentions but a denial (&ldquo;no bitterness&rdquo;; for astringency also &ldquo;smooth&rdquo;, &ldquo;mellow&rdquo;) is <em>low</em>; so is astringency when denials outnumber mentions. Otherwise under 1.5 is a little, under 3 some, 3 or more lots.</p>
    <table class="rec"><thead><tr><th>Taste</th><th>Mentions</th><th>Denials</th><th>Level</th></tr></thead><tbody>{scoring}</tbody></table>
    <p class="small">Code: <a href="https://github.com/bdgroves/matchalove/blob/main/scripts/taste.py">scripts/taste.py</a>.</p></details>
  <details><summary>The raw observation (JSON)</summary><pre class="raw">{esc(raw)}</pre>
    <p class="small">From <a href="https://github.com/bdgroves/matchalove/blob/main/data/observations/{t["shop"]}.json">data/observations/{t["shop"]}.json</a>, rebuilt every Monday from the shop&rsquo;s catalog. Data CC BY 4.0.</p></details>
</section>
{f'<section class="lesson sources"><h2>Sources</h2>{source_list(idx, src)}<p class="small">The growing notes link to the Learn page, which cites its own sources.</p></section>' if idx else ''}
</main>
''' + foot(up)


def all_teas_page(teas, clean_name):
    """One plain page linking every tea page, grouped by shop, so every page has a link a search engine can follow."""
    up = '../'
    by_shop = {}
    for t in teas:
        by_shop.setdefault(t['shop'], []).append(t)
    groups = ''
    for shop in sorted(by_shop, key=lambda s: SHOP_NAMES[s]):
        items = sorted(by_shop[shop], key=lambda t: clean_name(t['name']).lower())
        lis = ''.join(f'<li class="ct"><a href="{up}{tea_path(t)}">{esc(clean_name(t["name"])[:90])}</a>'
                      f'{" <span class=ct-m>" + esc(", ".join(t.get("cultivar_best") or [])) + "</span>" if t.get("cultivar_best") else ""}</li>'
                      for t in items)
        groups += f'<h2 id="{esc(shop)}">{SHOP_NAMES[shop]} <span class="ct-m">· {len(items)} teas</span></h2>\n<ul class="ct-list">{lis}</ul>\n'
    desc = (f'All {len(teas)} matcha on MatchaLove, from {len(by_shop)} shops: each links to its own page with tasting notes, '
            'the cultivar behind it and teas like it.')
    jump = ' · '.join(f'<a href="#{esc(s)}">{SHOP_NAMES[s]}</a>' for s in sorted(by_shop, key=lambda s: SHOP_NAMES[s]))
    return head(f'All {len(teas)} matcha, shop by shop', desc, 'tea/', up) + f'''
<section class="hero hero-learn">
  <div class="hero-in">
    <p class="kicker">MatchaLove · All teas</p>
    <h1>Every matcha, <em>shop by shop</em></h1>
    <p class="lede">All {len(teas)} teas MatchaLove follows. Each one has its own page: how it tastes, the cultivar behind it, teas like it, and where to buy it.</p>
    <p>{jump}</p>
    <p><a class="btn" href="../#teas">Filter and sort them on the homepage →</a></p>
  </div>
</section>
<main class="learn-main lesson-wrap">
<section class="lesson">
{groups}</section>
</main>
''' + foot(up)


def build_teas(teas, shop_link_fn, clean_name, cult_lv=None):
    src = yaml.safe_load((DATA / 'sources.yml').read_text())
    cults = yaml.safe_load((DATA / 'cultivars.yml').read_text())
    by_name = {c['name']: c for c in cults}
    seen = set()
    for t in teas:
        p = tea_path(t)
        assert p not in seen, p
        seen.add(p)
        d = DOCS / p
        d.mkdir(parents=True, exist_ok=True)
        (d / 'index.html').write_text(tea_page(t, teas, by_name, src, shop_link_fn, clean_name, cult_lv))
    return len(seen)
