"""Turn 10 m detections into lon/lat, zone and tanker class (by hull length)."""
import json
SRC = {'fuj10': ([56.41, 25.10, 56.70, 25.45], (2919, 3883)),
       'fujS10': ([56.42, 24.70, 56.70, 25.00], (2828, 3329)),
       'ba10': ([56.22, 26.94, 56.50, 27.13], (2777, 2108))}
# length range (m), class, approximate cargo capacity (M bbl)
CL = [(120, 200, 'PRODUCT', 0.3), (200, 250, 'AFRAMAX', 0.7), (250, 300, 'SUEZMAX', 1.0), (300, 420, 'VLCC', 2.0)]
out = []
for k, (R, (W, H)) in SRC.items():
    for s in json.load(open(k + '_ships.json')):
        L = s['len_m'] - 10          # one pixel of blur at 10 m
        cls, cap = None, 0
        for lo, hi, n, c in CL:
            if lo <= L < hi: cls, cap = n, c
        out.append(dict(zone='strait' if k == 'ba10' else 'fujairah',
                        lon=R[0] + s['x'] / W * (R[2] - R[0]), lat=R[3] - s['y'] / H * (R[3] - R[1]),
                        len=L, wid=s['wid_m'] - 10, cls=cls, cap=cap, src=k, px=s['x'], py=s['y']))
json.dump(out, open('ships_all.json', 'w'))
for z in ('strait', 'fujairah'):
    S = [o for o in out if o['zone'] == z]
    print(z, len(S), {c: sum(1 for o in S if o['cls'] == c) for c in ('VLCC', 'SUEZMAX', 'AFRAMAX', 'PRODUCT', None)})
print('capacity M bbl', round(sum(o['cap'] for o in out), 1))
