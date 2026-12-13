"""Build VURS snow packs: one small JSON per 0.25° map square from OpenSkiData.
Usage: python3 -I build_packs.py <runs.geojson> <lifts.geojson> <out_dir>
Each pack: {"v":1,"areas":{id:name},"runs":[...],"lifts":[...]}
  run:  {"n":name,"r":ref,"d":difficulty,"c":convention,"a":areaId,"p":[dlat,dlon,...],"poly":1?}
  lift: {"n":name,"t":liftType,"a":areaId,"p":[...]}
Points are 1e-5 degree integers, delta-encoded, simplified to ~10 m."""
import json, math, os, sys, gzip
SQ = 0.25
TOL = 10.0

def simplify(g):
    if len(g) < 3: return g
    k = 111320 * math.cos(math.radians(g[0][1]))
    def d(p, a, b):
        px, py, ax, ay, bx, by = p[0]*k, p[1]*110540, a[0]*k, a[1]*110540, b[0]*k, b[1]*110540
        dx, dy = bx-ax, by-ay; L = dx*dx + dy*dy
        t = 0 if L == 0 else max(0, min(1, ((px-ax)*dx + (py-ay)*dy) / L))
        return math.hypot(px-ax-t*dx, py-ay-t*dy)
    # iterative Douglas-Peucker
    keep = [False]*len(g); keep[0] = keep[-1] = True
    stack = [(0, len(g)-1)]
    while stack:
        i, j = stack.pop()
        if j <= i+1: continue
        m, idx = -1, -1
        for t in range(i+1, j):
            dd = d(g[t], g[i], g[j])
            if dd > m: m, idx = dd, t
        if m > TOL:
            keep[idx] = True; stack += [(i, idx), (idx, j)]
    return [p for p, k2 in zip(g, keep) if k2]

def encode(line):
    out, la, lo = [], 0, 0
    for pt in simplify(line):
        lon, lat = pt[0], pt[1]
        a, b = round(lat*1e5), round(lon*1e5)
        out += [a-la, b-lo]; la, lo = a, b
    return out

def lines(geom):
    t, c = geom['type'], geom['coordinates']
    if t == 'LineString': return [c], False
    if t == 'MultiLineString': return c, False
    if t == 'Polygon': return [c[0]], True
    if t == 'MultiPolygon': return [p[0] for p in c], True
    return [], False

def squares(line):
    return {(math.floor(p[1]/SQ), math.floor(p[0]/SQ)) for p in line}

def features(path):
    with open(path) as f:
        for l in f:
            l = l.strip().rstrip(',')
            if l.startswith('{"geometry"') or l.startswith('{"type": "Feature"') or l.startswith('{"properties"'):
                try: yield json.loads(l)
                except json.JSONDecodeError: pass

packs = {}
def pack(sq):
    return packs.setdefault(sq, {"v": 1, "areas": {}, "runs": [], "lifts": []})

def area_of(p):
    for a in p.get('skiAreas') or []:
        ap = a['properties']
        return ap.get('id'), ap.get('name')
    return None, None

runs_path, lifts_path, out = sys.argv[1:4]
n = 0
for f in features(runs_path):
    p = f['properties']
    if 'downhill' not in (p.get('uses') or []): continue
    ls, poly = lines(f['geometry'])
    aid, aname = area_of(p)
    for line in ls:
        if len(line) < 2: continue
        item = {"n": p.get('name'), "r": p.get('ref'), "d": p.get('difficulty'),
                "c": p.get('difficultyConvention'), "a": aid, "p": encode(line)}
        if poly: item["poly"] = 1
        item = {k: v for k, v in item.items() if v is not None}
        for sq in squares(line):
            pk = pack(sq); pk["runs"].append(item)
            if aid and aname: pk["areas"][aid] = aname
    n += 1
for f in features(lifts_path):
    p = f['properties']
    ls, _ = lines(f['geometry'])
    aid, aname = area_of(p)
    for line in ls:
        if len(line) < 2: continue
        item = {k: v for k, v in {"n": p.get('name'), "t": p.get('liftType'), "a": aid, "p": encode(line)}.items() if v is not None}
        for sq in squares(line):
            pk = pack(sq); pk["lifts"].append(item)
            if aid and aname: pk["areas"][aid] = aname

os.makedirs(out, exist_ok=True)
sizes = []
for (y, x), pk in packs.items():
    name = f"{y*SQ:.2f}_{x*SQ:.2f}.json"
    raw = json.dumps(pk, separators=(',', ':'), ensure_ascii=False).encode()
    open(os.path.join(out, name), 'wb').write(raw)
    sizes.append((len(gzip.compress(raw, 6)), len(raw), name))
sizes.sort()
tot = sum(s[0] for s in sizes)
print(f"{n} downhill runs -> {len(sizes)} packs; gzipped total {tot/1e6:.1f} MB, raw total {sum(s[1] for s in sizes)/1e6:.1f} MB")
print("median gz %.1f KB, 90th %.1f KB, max %.1f KB (%s)" % (sizes[len(sizes)//2][0]/1024, sizes[int(len(sizes)*.9)][0]/1024, sizes[-1][0]/1024, sizes[-1][2]))
