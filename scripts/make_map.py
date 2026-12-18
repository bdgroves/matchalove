"""Japan's prefectures as SVG paths, from Natural Earth (public domain).

Run once (or when the map changes): python3 scripts/make_map.py <ne_10m_admin_1.geojson>
Writes site/japan.json: {viewBox, prefectures: {Kyoto: "M…Z", …}}.
Okinawa and the far-south islands are left off: no matcha comes from there yet.
"""
import json, math, sys, unicodedata
from pathlib import Path
from shapely.geometry import shape, MultiPolygon, Polygon
from shapely.ops import transform

src = json.load(open(sys.argv[1]))
LAT0 = 36.0
K = 100
def proj(x, y, z=None):
    return ((x - 128.5) * math.cos(math.radians(LAT0)) * K, (45.7 - y) * K)

def ascii_name(s):
    return unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()

out = {}
minx = miny = 1e9; maxx = maxy = -1e9
for f in src['features']:
    p = f['properties']
    if p.get('adm0_a3') != 'JPN':
        continue
    name = ascii_name(p['name'])
    if name == 'Okinawa':
        continue
    g = shape(f['geometry'])
    polys = list(g.geoms) if isinstance(g, MultiPolygon) else [g]
    keep = [q for q in polys if q.centroid.y > 30.0 and q.area > 0.0012]   # drop specks and far islands
    if not keep:
        continue
    g = transform(proj, MultiPolygon(keep)).simplify(0.9, preserve_topology=True)
    polys = list(g.geoms) if isinstance(g, MultiPolygon) else [g]
    d = ''
    for q in polys:
        if q.is_empty:
            continue
        pts = list(q.exterior.coords)
        d += 'M' + 'L'.join(f'{x:.1f},{y:.1f}' for x, y in pts[:-1]) + 'Z'
        bx = q.bounds
        minx, miny, maxx, maxy = min(minx, bx[0]), min(miny, bx[1]), max(maxx, bx[2]), max(maxy, bx[3])
    out[name] = d

pad = 10
vb = [round(minx - pad), round(miny - pad), round(maxx - minx + 2 * pad), round(maxy - miny + 2 * pad)]
def P(lon, lat):
    x, y = proj(lon, lat); return [round(x, 1), round(y, 1)]
json.dump({'source': 'Natural Earth 1:10m admin-1 (public domain)', 'viewBox': vb,
           'lat0': LAT0, 'k': K, 'prefectures': out},
          open(Path(__file__).resolve().parent.parent / 'site' / 'japan.json', 'w'), separators=(',', ':'))
print(len(out), vb, sum(len(v) for v in out.values()))
