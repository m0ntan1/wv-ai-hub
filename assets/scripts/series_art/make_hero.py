"""Hero art for /series (assets/series-hero-v1.webp): WV counties the Road So Far episodes tag (data/series.json "counties"), lit and joined by one drawn road.
Usage: see shot.js in this folder."""
import json, math, sys
from pathlib import Path
REPO = Path(sys.argv[1]); OUT = Path(sys.argv[2])
geo = json.load(open(REPO/'data/geo.json')); ser = json.load(open(REPO/'data/series.json'))
W, H = 1800, 720
order = []
for e in ser['episodes']:
    for c in e.get('counties') or []:
        if c not in order: order.append(c)
lit = set(order)
# projection: equirectangular scaled by cos(lat), fitted to a box on the right
k = math.cos(math.radians(38.9))
pts = [p for c in geo['counties'] for r in c['rings'] for p in r]
x0 = min(p[0] for p in pts); x1 = max(p[0] for p in pts); y0 = min(p[1] for p in pts); y1 = max(p[1] for p in pts)
bx, by, bw, bh = 820, 40, 920, 640
s = min(bw/((x1-x0)*k), bh/(y1-y0))
ox = bx + (bw-(x1-x0)*k*s)/2; oy = by + (bh-(y1-y0)*s)/2
P = lambda lon, lat: (ox+(lon-x0)*k*s, oy+(y1-lat)*s)
def path(rings): return ''.join('M'+'L'.join('%.1f,%.1f' % P(*p) for p in r)+'Z' for r in rings)
cs = []
for c in geo['counties']:
    cls = 'lit' if c['name'] in lit else 'cty'
    cs.append(f'<path class="{cls}" d="{path(c["rings"])}"/>')
lab = {c['name']: P(*c['label']) for c in geo['counties']}
# The line is a drawn road through the counties the series tags, in a hand-set geographic order
# (north panhandle, down the Ohio, across the south, up the middle, out the eastern panhandle). Not episode order.
ROUTE = ['Ohio','Tyler','Pleasants','Mason','Putnam','Lincoln','Mingo','Logan','Boone','Raleigh','Monroe',
         'Doddridge','Harrison','Marion','Monongalia','Preston','Tucker','Grant','Mineral','Hampshire','Morgan','Berkeley','Jefferson']
assert set(ROUTE) == lit, (set(ROUTE) ^ lit)
road = [lab[n] for n in ROUTE]
# Catmull-Rom to cubic Bezier
d = 'M%.1f,%.1f' % road[0]
for i in range(len(road)-1):
    p0 = road[max(i-1,0)]; p1 = road[i]; p2 = road[i+1]; p3 = road[min(i+2,len(road)-1)]
    c1 = (p1[0]+(p2[0]-p0[0])/6, p1[1]+(p2[1]-p0[1])/6); c2 = (p2[0]-(p3[0]-p1[0])/6, p2[1]-(p3[1]-p1[1])/6)
    d += ' C%.1f,%.1f %.1f,%.1f %.1f,%.1f' % (*c1, *c2, *p2)
stops = ''.join(f'<circle class="stop{" end" if i==len(road)-1 else ""}" cx="{x:.1f}" cy="{y:.1f}" r="{9 if i==len(road)-1 else 6}"/>' for i,(x,y) in enumerate(road))
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs><filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="6"/></filter>
<linearGradient id="rd" x1="0" x2="1"><stop offset="0" stop-color="#8CC4FF" stop-opacity=".55"/><stop offset="1" stop-color="#8CC4FF"/></linearGradient></defs>
<g>{''.join(cs)}</g>
<path d="{d}" class="roadglow" filter="url(#glow)"/><path d="{d}" class="road"/>{stops}</svg>'''
F = REPO/'assets/scripts/fonts'
html = f'''<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{{font-family:IS;src:url(file://{F}/InstrumentSerif-Regular.ttf)}}
@font-face{{font-family:ISI;src:url(file://{F}/InstrumentSerif-Italic.ttf)}}
@font-face{{font-family:DMS;src:url(file://{F}/DMSans-Medium.ttf)}}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:{W}px;height:{H}px;overflow:hidden;background:#0A0A0A;position:relative;color:#F5F5F5}}
.bg{{position:absolute;inset:0;background:radial-gradient(ellipse at 72% 50%,rgba(140,196,255,.10),transparent 60%)}}
.grid{{position:absolute;inset:0;opacity:.05;background-image:linear-gradient(#8cc4ff 1px,transparent 1px),linear-gradient(90deg,#8cc4ff 1px,transparent 1px);background-size:45px 45px}}
svg{{position:absolute;inset:0}}
.cty{{fill:#141414;stroke:#2E2E2E;stroke-width:1.2}}
.lit{{fill:rgba(140,196,255,.13);stroke:rgba(140,196,255,.45);stroke-width:1.4}}
.road{{fill:none;stroke:url(#rd);stroke-width:4;stroke-linecap:round;stroke-linejoin:round}}
.roadglow{{fill:none;stroke:#8CC4FF;stroke-width:10;opacity:.35}}
.stop{{fill:#0A0A0A;stroke:#8CC4FF;stroke-width:3}}
.stop.end{{fill:#8CC4FF;filter:drop-shadow(0 0 10px #8CC4FF)}}
.txt{{position:absolute;left:96px;top:0;bottom:0;display:flex;flex-direction:column;justify-content:center;width:700px}}
.parts{{font-family:IS;font-size:112px;line-height:1.02;letter-spacing:.02em;color:#F5F5F5}}
.parts i{{font-family:ISI;font-style:normal;color:#8CC4FF}}
.rule{{height:2px;background:#424242;margin:34px 0 28px;width:560px}}
.meta{{font-family:DMS;font-size:44px;letter-spacing:.04em;color:#A3A3A3;line-height:1.3}}
.meta b{{color:#F5F5F5;font-weight:500}}
</style></head><body><div class="bg"></div><div class="grid"></div>{svg}
<div class="txt"><div class="parts">From the law<br>to the <i>players.</i></div><div class="rule"></div>
<div class="meta"><b>21 episodes</b> · 4 parts<br>about 4½ hours</div></div></body></html>'''
OUT.write_text(html)
print('counties lit:', len(lit), order)
