"""Snapshot the matcha in each shop's public Shopify catalog.

Every Shopify store serves its catalog at /products.json. We page through it,
keep the products that are matcha (not whisks, bowls or sencha), trim each to
the fields we read, and write one file per shop under data/raw/. This script
only copies what the shop published. Turning it into observations is
scripts/build.py's job.
"""
import json, re, sys, time, urllib.request
from datetime import datetime, timezone
from pathlib import Path

SHOPS = {
    # key: (base URL, note)
    'yunomi': ('https://yunomi.life', 'Marketplace of family tea farms; tags carry cultivar, region and grade'),
    'kettl':  ('https://kettl.co', 'Brooklyn importer; producer, prefecture and cultivar on every tea'),
    'nio':    ('https://nioteas.com', 'Nio Teas; farm and cultivar in each description'),
    'ippodo': ('https://ippodotea.com', 'Ippodo Tea (USA & Canada), Kyoto tea house since 1717; ships from the US'),
    'mizuba': ('https://mizubatea.com', 'Mizuba Tea Co., US importer of Uji and Yame matcha; single-cultivar teas from named farmers'),
    'naoki':  ('https://naokimatcha.com', 'Naoki Matcha, US importer of matcha from several Japanese regions; ships from the US'),
    'jadeleaf': ('https://www.jadeleafmatcha.com', 'Jade Leaf Matcha, US brand of organic Japanese matcha; barista, teahouse and culinary grades'),
}
UA = 'MatchaLove/0.1 (+https://github.com/bdgroves/matchalove; open matcha database)'
OUT = Path(__file__).resolve().parent.parent / 'data' / 'raw'

NOT_MATCHA = re.compile(r'\b(whisk|chasen|bowl|chawan|scoop|chashaku|sifter|kettle|cup|set of|teapot|'
                        r'gift card|sencha|gyokuro|hojicha|genmaicha|kukicha|bancha|houjicha|tea ?bags?|'
                        r'cookie|chocolate|kit kat|candy|mochi|ice cream|soap|book)\b', re.I)

def is_matcha(p):
    text = ' '.join([p.get('title', ''), p.get('product_type', ''), ' '.join(p.get('tags', []) if isinstance(p.get('tags'), list) else [p.get('tags', '')])])
    if not re.search(r'matcha|tencha', text, re.I):
        return False
    return not NOT_MATCHA.search(p.get('title', ''))

def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/json'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def trim(p):
    tags = p.get('tags', [])
    if isinstance(tags, str):
        tags = [t.strip() for t in tags.split(',') if t.strip()]
    return {
        'handle': p.get('handle'),
        'title': p.get('title'),
        'vendor': p.get('vendor'),
        'product_type': p.get('product_type'),
        'tags': tags,
        'body_html': p.get('body_html') or '',
        'updated_at': p.get('updated_at'),
        'variants': [{'title': v.get('title'), 'price': v.get('price'), 'grams': v.get('grams'),
                      'available': v.get('available')} for v in p.get('variants', [])],
        'image': ((p.get('images') or [{}])[0] or {}).get('src'),
    }

def fetch(key, base):
    kept, page = [], 1
    while page <= 40:
        data = get(f'{base}/products.json?limit=250&page={page}')
        prods = data.get('products', [])
        if not prods:
            break
        kept += [trim(p) for p in prods if is_matcha(p)]
        page += 1
        time.sleep(1.5)          # be a polite guest
    return kept

def main(only=None):
    OUT.mkdir(parents=True, exist_ok=True)
    failed = 0
    for key, (base, note) in SHOPS.items():
        if only and key not in only:
            continue
        try:
            items = fetch(key, base)
        except Exception as e:
            print(f'FAIL {key}: {type(e).__name__}: {e}')
            failed += 1
            continue
        items.sort(key=lambda p: p['handle'] or '')
        (OUT / f'{key}.json').write_text(json.dumps({
            'shop': key, 'url': base, 'note': note,
            'fetched': datetime.now(timezone.utc).strftime('%Y-%m-%d'),
            'count': len(items), 'products': items}, indent=1, ensure_ascii=False) + '\n')
        print(f'OK   {key}: {len(items)} matcha')
    return 1 if failed == len(SHOPS) else 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:] or None))
