"""Turn the shop snapshots in data/raw/ into tea observations.

One record per tea per shop, in data/observations/<shop>.json. Each field keeps
where it came from (a tag, the title, the description), and nothing is merged
across shops or across fields: when a title says Gokou and a tag says
Okumidori, both are kept. Then data/summary.json counts teas by cultivar,
prefecture and grade for the site.
"""
import html, json, re
from collections import Counter, defaultdict
from pathlib import Path
import taste as T

ROOT = Path(__file__).resolve().parent.parent
RAW, OUT = ROOT / 'data' / 'raw', ROOT / 'data' / 'observations'

# Not a single matcha: classes, sets, samplers, gifts, leaf teas with a dusting of matcha.
SKIP = re.compile(r'\b(class|set|sets|sampler|samplers|journey|bundle|gift|assortment|comparison|'
                  r'shincha|subscription|variety pack|collection|tasting flight|advent|calendar|masterclass|guide|course|genmai\w*|\d+\s*types)\b', re.I)
# Matcha in something else, or matcha with something added: not the tea itself.
NOT_PLAIN = re.compile(r'\b(sweet|sweetened|unsweetened|flavou?red|yuzu|sakura|apple|mango|strawberry|peach|'
                       r'lemon|ginger|mint|vanilla|yokan|soba|chasoba|noodles?|salt|kuromame|jelly|'
                       r'chocolate|cookies?|candy|sugar|milk|sieve|strainer|kaishi|paper|whisk|chasen|'
                       r'bowl|chawan|scoop|chashaku|caddy|canister|tin only|cloth|fukusa|natsume|container|'
                       r'gusset|foil|mugs?|essay|tableware|fukamushicha|stem tea|shiraore|kombu|konbu|kelp|'
                       r'ume|soup|decaf\w*|candle|butter|chapstick|lip balm|sticker|tote)\b', re.I)

def is_tea(shop, p):
    """Yunomi's catalog also sells packaging, teaware, books and snacks: keep its
    green-tea types, and outside the plain Matcha type only what says matcha or tencha."""
    if shop in ('mizuba', 'naoki'):
        # their catalogs also carry wholesale bags, multipacks and pre-order listings of teas sold singly
        return not re.search(r'\b(wholesale|trio|multipack|\d+\s*-?\s*pack|early access|kilogram|1\s*kg)\b', p['title'], re.I)
    if shop == 'jadeleaf':
        # also sells latte concentrates, drink mixes, tools and a 1 lb bag for commercial kitchens
        return not re.search(r'\b(concentrate|mix|spoon|ingredient|shopmy)\b', p['title'], re.I)
    if shop != 'yunomi':
        return True
    pt = p.get('product_type') or ''
    if pt == 'Green Tea - Matcha':
        return True
    return pt in ('Green Tea', 'Green Tea - Powder') and bool(re.search(r'matcha|tencha', p['title'], re.I))
CURRENCY = {'yunomi': 'JPY', 'ippodo': 'USD', 'kettl': 'USD', 'nio': 'USD', 'mizuba': 'USD', 'naoki': 'USD', 'jadeleaf': 'USD'}
# When the same field is named in several places, the best one wins for the
# headline value. All of them stay in the record.
# For cultivar the title wins over the tag: a shop's title names the tea it
# sells, while its tags are sometimes copied from a sister product (Yunomi
# #0116 is "Gokou" in the title and tagged Okumidori).
RANK = ('tag', 'title', 'description')
CULTIVAR_RANK = ('title', 'tag', 'description')

def best(field, rank=RANK):
    for k in rank:
        if field.get(k):
            return field[k]
    return []

# Cultivars (canonical name: spellings seen on labels)
CULTIVARS = {
    'Asahi': ['asahi'], 'Samidori': ['samidori'], 'Okumidori': ['okumidori', 'oku midori'],
    'Gokou': ['gokou', 'goko', 'gokō'], 'Ujihikari': ['ujihikari', 'uji hikari'],
    'Yabukita': ['yabukita'], 'Saemidori': ['saemidori', 'sae midori'],
    'Tsuyuhikari': ['tsuyuhikari'], 'Komakage': ['komakage'], 'Uji Midori': ['uji midori', 'ujimidori'],
    'Kanayamidori': ['kanayamidori', 'kanaya midori'], 'Sayamakaori': ['sayamakaori', 'sayama kaori'],
    'Yamakai': ['yamakai'], 'Asanoka': ['asanoka'], 'Seimei': ['seimei'], 'Hokumei': ['hokumei'],
    'Kirari 31': ['kirari 31', 'kirari31'], 'Tenmyo': ['tenmyo'], 'Hoshun': ['hoshun'],
    'Okuyutaka': ['okuyutaka', 'oku yutaka'], 'Yutakamidori': ['yutakamidori', 'yutaka midori'],
    'Harumoegi': ['harumoegi'], 'Benifuki': ['benifuki'], 'Sakimidori': ['sakimidori'],
    'Saeakari': ['saeakari', 'sae akari'], 'Kurasawa': ['kurasawa'], 'Yamanami': ['yamanami'],
    'Houryoku': ['houryoku', 'horyoku'], 'Narino': ['narino'], 'Fujikaori': ['fujikaori'],
    'Asatsuyu': ['asatsuyu', 'asa tsuyu'],
    'Zairai': ['zairai'],
}
# Places → prefecture
PLACES = {
    'Uji': 'Kyoto', 'Wazuka': 'Kyoto', 'Ujitawara': 'Kyoto', 'Kyotanabe': 'Kyoto', 'Kyoto': 'Kyoto',
    'Minamiyamashiro': 'Kyoto', 'Joyo': 'Kyoto', 'Kizugawa': 'Kyoto',
    'Nishio': 'Aichi', 'Aichi': 'Aichi', 'Toyota': 'Aichi',
    'Shizuoka': 'Shizuoka', 'Okabe': 'Shizuoka', 'Makinohara': 'Shizuoka', 'Isagawa': 'Shizuoka',
    'Kakegawa': 'Shizuoka', 'Fujieda': 'Shizuoka', 'Kawane': 'Shizuoka', 'Honyama': 'Shizuoka',
    'Kagoshima': 'Kagoshima', 'Chiran': 'Kagoshima', 'Kirishima': 'Kagoshima', 'Satsuma': 'Kagoshima',
    'Yame': 'Fukuoka', 'Hoshino': 'Fukuoka', 'Fukuoka': 'Fukuoka',
    'Mie': 'Mie', 'Ise': 'Mie', 'Nara': 'Nara', 'Tsukigase': 'Nara', 'Shiga': 'Shiga',
    'Tsuchiyama': 'Shiga', 'Asamiya': 'Shiga', 'Saitama': 'Saitama', 'Sayama': 'Saitama',
    'Miyazaki': 'Miyazaki', 'Gokase': 'Miyazaki', 'Kumamoto': 'Kumamoto', 'Saga': 'Saga',
    'Ureshino': 'Saga', 'Kochi': 'Kochi', 'Gifu': 'Gifu', 'Ibi': 'Gifu',
}
GRADES = [('competition', r'competition'), ('ceremonial', r'ceremonial|koicha|usucha'),
          ('premium', r'premium'), ('latte', r'latte|barista|cafe grade'),
          ('culinary', r'culinary|cooking|baking|ingredient')]

def text(h):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h or ''))).strip()

def find_cultivars(s):
    hits = []
    for name, spells in CULTIVARS.items():
        if any(re.search(r'(?<![a-z])' + re.escape(sp) + r'(?![a-z])', s, re.I) for sp in spells):
            hits.append(name)
    # "Uji Midori" also contains Uji; "Saemidori" never matches "Samidori" (word-bounded)
    return hits

def find_places(s):
    return [p for p in PLACES if re.search(r'\b' + p + r'\b', s)]

def grams_in(s):
    m = re.search(r'(\d+(?:\.\d+)?)\s*(g|gram|grams|kg|oz|ounces?)\b', s or '', re.I)
    if not m:
        return None
    n, u = float(m.group(1)), m.group(2).lower()
    return n * 1000 if u == 'kg' else n * 28.35 if u.startswith('o') else n

def price_per_g(p):
    best = None
    for v in p['variants']:
        try:
            price = float(v['price'])
        except (TypeError, ValueError):
            continue
        g = grams_in(v.get('title')) or grams_in(p['title']) or None
        if not g or g < 5 or price <= 0:
            continue
        per = price / g
        best = per if best is None else min(best, per)
    return round(best, 3) if best else None

def obs(shop, url, p, skip=frozenset()):
    title, body, tags = p['title'], text(p['body_html']), p['tags']
    tagmap = defaultdict(list)
    for t in tags:
        if '_' in t:
            k, v = t.split('_', 1)
            tagmap[k.strip().lower()].append(v.strip())
    o = {'shop': shop, 'id': f"{shop}/{p['handle']}", 'name': title,
         'url': f"{url}/products/{p['handle']}", 'image': p.get('image'),
         'seller': shop, 'producer': None, 'cultivar': {}, 'place': {}, 'grade': {},
         'organic': None, 'taste': None,
         'price_per_g': price_per_g(p), 'currency': CURRENCY.get(shop)}
    # producer
    if shop == 'yunomi' and p.get('vendor') and p['vendor'] not in ('Yunomi.Tea', 'Yunomi'):
        o['producer'] = {'value': p['vendor'], 'from': 'vendor'}
    else:
        m = (re.search(r'\b(?:the\s+)?([A-Z][a-z]+)\s+family\b', body) or
             re.search(r'\bMr\.?\s+([A-Z][a-z]+)', body) or
             re.search(r'\b([A-Z][a-z]+)\s+(?:san|-san)\b', body))
        if m and m.group(1) not in ('The', 'This', 'Our', 'Their', 'Japanese', 'Kyoto', 'Uji'):
            o['producer'] = {'value': m.group(1), 'from': 'description'}
        if shop == 'ippodo':
            o['producer'] = {'value': 'Ippodo', 'from': 'seller'}
    # cultivar: each place it is named, kept apart
    # Nio names cultivars as plain tags ("Okumidori", "Asatsuyu"), not Cultivar_ tags
    plain = [t for t in tags if '_' not in t] if shop == 'nio' else []
    for frm, s in (('tag', ' '.join(tagmap.get('cultivar', []) + [t for t in plain if find_cultivars(t) and len(t) < 20])),
                   ('title', title),
                   ('description', body[:1500])):
        c = find_cultivars(s)
        if c:
            o['cultivar'][frm] = c
    if 'single cultivar' in ' '.join(tags + [title, body]).lower():
        o['single_cultivar'] = True
    elif re.search(r'\bblend', title + ' ' + body[:600], re.I):
        o['single_cultivar'] = False
    # place
    sub = tagmap.get('subregion', []) + tagmap.get('region', [])
    if sub:
        o['place']['tag'] = sorted(set(sub))
    for frm, s in (('title', title), ('description', body[:1500])):
        pl = find_places(s)
        if pl:
            o['place'][frm] = pl
    prefs = set()
    for v in [best(o['place'])]:
        for x in v:
            for part in re.split(r'\s*>\s*', x):
                part = part.replace(' Prefecture', '').strip()
                if part in PLACES:
                    prefs.add(PLACES[part])
    o['prefecture'] = sorted(prefs) or None
    # grade
    g_tag = tagmap.get('matcha grade', []) + tagmap.get('grade', [])
    if g_tag:
        o['grade']['tag'] = g_tag
    for frm, s in (('title', title), ('tags', ' '.join(tags))):
        hit = [g for g, rx in GRADES if re.search(rx, s, re.I)]
        if hit:
            o['grade'][frm] = hit[:1]
    o['organic'] = bool(re.search(r'organic|JAS', ' '.join(tags) + ' ' + title, re.I)) or None
    # taste, in the shop's words (short)
    m = (re.search(r'How does it taste\?\s*(.+?)(?:How/when|$)', body) or
         re.search(r'What does the [\w\s]+? Taste Like\s*(.+?)(?:How Much|Meet the|$)', body, re.I) or
         (re.search(r'\bNotes?\s*[:\-]?\s*([A-Z][^.]{3,80})', body) if shop == 'kettl' else None))
    flav = tagmap.get('flavors', [])
    if m:
        v = re.sub(r'\s*🍵\s*', ', ', m.group(1)).strip(' ,')      # Nio lists notes as 🍵 bullets
        o['taste'] = {'value': v[:240], 'from': 'description'}
    elif flav:
        o['taste'] = {'value': ', '.join(flav), 'from': 'tag'}
    # every taste word in the description (and flavour tags), kept as observations; site.py scores them
    tw = [dict(w, src='description') for w in T.words(p['body_html'] and re.sub(r'<[^>]+>', ' | ', html.unescape(p['body_html'])), skip)]
    if flav:
        tw += [dict(w, src='tag') for w in T.words(' | '.join(flav))]
    o['taste_words'] = tw
    o['cultivar_best'] = best(o['cultivar'], CULTIVAR_RANK) or None
    # disagreements worth showing
    vals = {k: set(v) for k, v in o['cultivar'].items()}
    if 'tag' in vals and 'title' in vals and not (vals['tag'] & vals['title']):
        o['disagrees'] = [f"cultivar: title says {', '.join(sorted(vals['title']))}; "
                          f"tag says {', '.join(sorted(vals['tag']))}"]
    return o

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    allobs = []
    for f in sorted(RAW.glob('*.json')):
        d = json.loads(f.read_text())
        skip = T.boilerplate([re.sub(r'<[^>]+>', ' | ', html.unescape(p['body_html'] or '')) for p in d['products']])
        keep = [p for p in d['products']
                if is_tea(d['shop'], p) and not SKIP.search(p['title']) and not NOT_PLAIN.search(p['title'])]
        rows = [obs(d['shop'], d['url'], p, skip) for p in keep]
        # Say what was left out, by name, so nobody has to guess why a listing is missing.
        left_out = sorted(p['title'] for p in d['products'] if p not in keep)
        (OUT / f.name).write_text(json.dumps({'shop': d['shop'], 'fetched': d['fetched'],
                                              'count': len(rows), 'left_out': left_out, 'teas': rows},
                                             indent=1, ensure_ascii=False) + '\n')
        allobs += rows
        print(f"{d['shop']}: {len(rows)} teas ({d['count'] - len(rows)} sets/classes/etc left out)")
    cult, pref, grade = Counter(), Counter(), Counter()
    for o in allobs:
        named = set(best(o['cultivar'], CULTIVAR_RANK))
        for c in named:
            cult[c] += 1
        for p in (o['prefecture'] or ['(not stated)']):
            pref[p] += 1
        gs = set(x for v in o['grade'].values() for x in v if x in dict(GRADES))
        for g in (gs or {'(not stated)'}):
            grade[g] += 1
    summary = {
        'teas': len(allobs),
        'shops': sorted(set(o['shop'] for o in allobs)),
        'with_cultivar': sum(1 for o in allobs if o['cultivar']),
        'with_prefecture': sum(1 for o in allobs if o['prefecture']),
        'disagreements': [{'id': o['id'], 'name': o['name'], 'notes': o['disagrees']}
                          for o in allobs if o.get('disagrees')],
        'by_cultivar': dict(cult.most_common()),
        'by_prefecture': dict(pref.most_common()),
        'by_grade': dict(grade.most_common()),
        'with_taste_words': sum(1 for o in allobs if any(w['kind'] == 'axis' for w in o['taste_words'])),
    }
    (ROOT / 'data' / 'summary.json').write_text(json.dumps(summary, indent=1, ensure_ascii=False) + '\n')
    print(json.dumps({k: v for k, v in summary.items() if k != 'disagreements'}, indent=1))
    print(f"disagreements: {len(summary['disagreements'])}")

if __name__ == '__main__':
    main()
