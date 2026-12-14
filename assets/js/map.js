// SVG map of West Virginia: counties, border, projects, lines, upcoming dates, and the time slider.
import { D } from './data.js';
import { esc, toDate, ymd, fmtDate, STATUS, statusColor, isBitcoin, go } from './lib.js';

const NS = 'http://www.w3.org/2000/svg';
const W = 1000;
let PROJ = null; // cached projection

function projection() {
  if (PROJ) return PROJ;
  let minX = 180, maxX = -180, minY = 90, maxY = -90;
  D.geo.border.forEach(seg => seg.forEach(([x, y]) => { minX = Math.min(minX, x); maxX = Math.max(maxX, x); minY = Math.min(minY, y); maxY = Math.max(maxY, y); }));
  const kx = Math.cos(((minY + maxY) / 2) * Math.PI / 180);
  const pad = 14, S = (W - pad * 2) / ((maxX - minX) * kx);
  const H = Math.ceil((maxY - minY) * S + pad * 2);
  const p = ([lng, lat]) => [+(pad + (lng - minX) * kx * S).toFixed(1), +(pad + (maxY - lat) * S).toFixed(1)];
  PROJ = { p, H };
  return PROJ;
}
const ringPath = ring => { const { p } = projection(); return 'M' + ring.map(pt => p(pt).join(',')).join('L') + 'Z'; };

// Labels are placed by placeLabels() below. Each label gets about a hundred candidate spots around its
// marker, near ones first. A short annealing search then picks one spot per label so that labels never
// sit on each other and, as far as possible, don't cover markers or lines, don't sit closer to a
// neighbour's marker than to their own, and keep their leader lines from crossing. A label that sits
// away from its marker gets a thin grey leader line back to it.
const SHORT = { 'adams-tg': 'Adams Fork · Twisted Gun', 'adams-h': 'Adams Fork · Harless', monroe: 'Monroe Co. (rumored)' };
// Which labels may be left off when there is truly no room (very small screens). Lower = kept first.
const LBL_RANK = { contested: 0, paused: 0, construction: 0, certified: 1, line: 1, proposed: 2, grid: 3, rumored: 3, operating: 4 };

/** Small seeded random generator, so the same map always gets the same layout. */
function rng(seed) { return () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

/**
 * Place labels. items: [{ x, y, r, w, h, rank, line? }] in SVG units (x, y = anchor, r = marker radius,
 * w/h = label box). obstacles: [x0, y0, x1, y1, weight] boxes labels should not cover (markers).
 * segs: line segments [x1, y1, x2, y2] labels should not sit on. marks: marker centres [x, y].
 * Sets item.box and item.far (draw a leader), or item.drop.
 */
function placeLabels(items, obstacles, segs, f, bounds, marks, tight) {
  const area = (a, b) => Math.max(0, Math.min(a[2], b[2]) - Math.max(a[0], b[0])) * Math.max(0, Math.min(a[3], b[3]) - Math.max(a[1], b[1]));
  const boxDist = (b, x, y) => Math.hypot(Math.max(b[0] - x, 0, x - b[2]), Math.max(b[1] - y, 0, y - b[3]));
  const ccw = (a, b, c) => (c[1] - a[1]) * (b[0] - a[0]) > (b[1] - a[1]) * (c[0] - a[0]);
  const cross = (a, b, c, d) => ccw(a, c, d) !== ccw(b, c, d) && ccw(a, b, c) !== ccw(a, b, d);
  const crossBox = (a, z, p) => cross(a, z, [p[0], p[1]], [p[2], p[3]]) || cross(a, z, [p[2], p[1]], [p[0], p[3]]);
  // Line samples on a grid, so "how much line is under this box" is cheap.
  const cell = f, grid = new Map();
  for (const [x1, y1, x2, y2] of segs) {
    const k = Math.max(1, Math.ceil(Math.hypot(x2 - x1, y2 - y1) / (f * .5)));
    for (let i = 0; i <= k; i++) {
      const x = x1 + (x2 - x1) * i / k, y = y1 + (y2 - y1) * i / k, key = Math.floor(x / cell) + ',' + Math.floor(y / cell);
      (grid.get(key) || grid.set(key, []).get(key)).push(x, y);
    }
  }
  const lineUnder = b => {
    let n = 0;
    for (let gx = Math.floor(b[0] / cell); gx <= Math.floor(b[2] / cell); gx++) for (let gy = Math.floor(b[1] / cell); gy <= Math.floor(b[3] / cell); gy++) {
      const a = grid.get(gx + ',' + gy); if (!a) continue;
      for (let i = 0; i < a.length; i += 2) if (a[i] > b[0] && a[i] < b[2] && a[i + 1] > b[1] && a[i + 1] < b[3]) n++;
    }
    return Math.min(n, 20);
  };
  const DIRS = [];
  for (let i = 0; i < 16; i++) { const a = i * Math.PI / 8; DIRS.push([Math.cos(a), Math.sin(a)]); }
  // On a small map, keep leaders short: a label that would need a long one is left off instead.
  const DIST = tight ? [.5, 1.5, 2.8, 4.3] : [.5, 1.5, 2.8, 4.3, 6, 8.5, 11.5, 15];
  const F2 = f * f;

  // 1. Candidates per label, each with its own (static) cost.
  items.forEach(it => {
    it.cands = [];
    for (const dm of DIST) for (const [cx, cy] of DIRS) {
      const d = it.r + dm * f, ax = it.x + cx * d, ay = it.y + cy * d;
      const x0 = cx > .38 ? ax : cx < -.38 ? ax - it.w : ax - it.w / 2;
      const y0 = cy > .38 ? ay : cy < -.38 ? ay - it.h : ay - it.h / 2;
      const b = [x0, y0, x0 + it.w, y0 + it.h];
      if (b[0] < bounds[0] || b[1] < bounds[1] || b[2] > bounds[2] || b[3] > bounds[3]) continue;
      // Attached: right beside its marker (or just above / below it), close enough to read as its own with
      // no line. Anything further out is a callout and gets a leader, so callouts cost more.
      const snug = dm < 1 || (dm < 2 && Math.abs(cy) < .38);
      let c = dm * 7 + (snug ? (Math.abs(cy) < .38 ? 0 : 3) : 14) + (cx < -.38 ? 1.5 : 0);
      let cover = 0;
      for (const o of obstacles) cover += area(b, o) * (o[4] || 1);
      c += cover / F2 * 60 + lineUnder(b) * 3;
      const lz = [Math.max(b[0], Math.min(it.x, b[2])), Math.max(b[1], Math.min(it.y, b[3]))];
      // Would this label read as a neighbour's? For a label right beside its marker, check the whole box;
      // for one with a leader, check the end of the leader: no other marker may sit closer to it.
      const own = Math.hypot(lz[0] - it.x, lz[1] - it.y);
      const nb = !it.line && marks.find(m => (m[0] !== it.x || m[1] !== it.y) &&
        (snug ? boxDist(b, m[0], m[1]) < own - f * .2 : Math.hypot(m[0] - lz[0], m[1] - lz[1]) < Math.min(own, f * 1.5)));
      if (nb) c += 300;
      // A leader that runs across another marker is hard to follow.
      if (!snug) for (const o of obstacles) if ((o[4] || 1) >= 1 && (o[0] + o[2]) / 2 !== it.x && crossBox([it.x, it.y], lz, o)) c += 60;
      it.cands.push({ b, c, lead: [[it.x, it.y], lz], far: !snug });
    }
    // Dropping a label is a last resort, priced so it only wins when every spot is a pile-up.
    // On a phone-sized map the power-plant and rumored labels are left off (their markers stay, and open
    // the project page); proposed sites give way only when there is no room.
    it.cands.push({ drop: true, c: it.rank <= 1 ? 1e9 : it.rank === 2 ? (tight ? 450 : 900) : (tight ? 0 : 700) });
  });
  // 2. Cost between two chosen spots.
  const pair = (A, B) => {
    if (A.drop || B.drop) return 0;
    let c = area(A.b, B.b) / F2 * 2000;
    if (A.far && B.far && cross(A.lead[0], A.lead[1], B.lead[0], B.lead[1])) c += 80;
    if (A.far && crossBox(A.lead[0], A.lead[1], B.b)) c += 40;
    if (B.far && crossBox(B.lead[0], B.lead[1], A.b)) c += 40;
    return c;
  };
  // 3. Start from each label's best spot, then anneal.
  const n = items.length, pick = items.map(it => it.cands.reduce((m, c, i) => c.c < it.cands[m].c ? i : m, 0));
  const local = (i, k) => { let c = items[i].cands[k].c; for (let j = 0; j < n; j++) if (j !== i) c += pair(items[i].cands[k], items[j].cands[pick[j]]); return c; };
  const rand = rng(n * 7919 + Math.round(f * 10));
  const STEPS = 160 * n;
  let T = 60;
  for (let s = 0; s < STEPS; s++) {
    const i = Math.floor(rand() * n), it = items[i];
    // Mostly try nearby spots; sometimes any spot.
    const k = rand() < .7 ? Math.min(it.cands.length - 1, Math.floor(rand() * 48)) : Math.floor(rand() * it.cands.length);
    if (k === pick[i]) continue;
    const d = local(i, k) - local(i, pick[i]);
    if (d < 0 || rand() < Math.exp(-d / T)) pick[i] = k;
    T = Math.max(.3, T * Math.pow(.3 / 60, 1 / STEPS));
  }
  // 4. Final clean-up: each label in turn takes its best spot given the others (a few rounds).
  for (let r = 0; r < 3; r++) for (let i = 0; i < n; i++) {
    let bk = pick[i], bc = local(i, bk);
    for (let k = 0; k < items[i].cands.length; k++) { const c = local(i, k); if (c < bc) { bc = c; bk = k; } }
    pick[i] = bk;
  }
  items.forEach((it, i) => { const c = it.cands[pick[i]]; if (c.drop) it.drop = true; else { it.box = c.b; it.far = c.far; } delete it.cands; });
}

/** First date a project is on the record, and its status on a given date. */
const firstDate = p => p.history[0].d;
function statusOn(p, day) {
  let st = null;
  for (const h of p.history) if (ymd(toDate(h.d)) <= day) st = h.status;
  return st;
}

/** Milestones for the slider caption: everything dated, past and scheduled. */
function milestones() {
  const m = [];
  D.projects.forEach(p => {
    p.history.forEach(h => m.push({ d: h.d, t: `${p.short}: ${h.t}.`, pid: p.id }));
    p.timeline.forEach(t => { if (t.d && t.d.length >= 7 && ['certified', 'court', 'violation', 'hearing', 'protest', 'redaction'].includes(t.kind)) m.push({ d: t.d, t: `${p.short}: ${t.t}`, pid: p.id }); });
  });
  D.lines.forEach(l => m.push({ d: l.appears, t: l.appears_note, pid: l.id }));
  D.desk.forEach(x => m.push({ d: x.d, t: x.t, pid: x.project }));
  D.docket.forEach(k => { if (k.next && k.next.d && k.next.d.length >= 7) m.push({ d: k.next.d, t: `Scheduled: ${k.next.t} (${k.title.split(':')[0]}).`, future: true, verify: k.next.verify }); });
  m.push({ d: '2025-04-30', t: 'Gov. Patrick Morrisey signs HB 2014, the Power Generation and Consumption Act. Certified data centers can now skip county zoning.' });
  const seen = new Set();
  return m.filter(x => { const k = x.d + x.t; if (seen.has(k)) return false; seen.add(k); return true; })
    .map(x => ({ ...x, day: ymd(toDate(x.d)) })).sort((a, b) => a.day < b.day ? -1 : 1);
}

function el(tag, attrs = {}, parent) {
  const e = document.createElementNS(NS, tag);
  for (const k in attrs) if (attrs[k] !== undefined && attrs[k] !== null) e.setAttribute(k, attrs[k]);
  if (parent) parent.appendChild(e);
  return e;
}

/**
 * Mount a map.
 * opts.mode: 'front' | 'full' | 'locator' | 'counties'
 * opts.focus: project id to highlight (locator); opts.county: county name to highlight
 * opts.scrubber: show the time slider; opts.autoplay: play once per session
 */
export function mountMap(host, opts = {}) {
  const mode = opts.mode || 'front';
  const { p, H } = projection();
  const state = { day: D.today, layers: new Set(opts.layers || ['projects', 'lines', 'dates']), raf: 0, playing: false };
  const M = milestones();
  const START = '2025-01-01', END = (() => { const e = toDate(D.today); e.setDate(e.getDate() + 150); const f = ymd(e); return f > '2027-04-01' ? f : '2027-04-01'; })();
  const span = (toDate(END) - toDate(START)) / 86400000;
  const dayAt = v => { const d = toDate(START); d.setDate(d.getDate() + Math.round(v)); return ymd(d); };
  const valOf = day => (toDate(day) - toDate(START)) / 86400000;

  host.classList.add('mapcard');
  host.innerHTML = `
    ${opts.layerPills ? `<div class="map-top" role="group" aria-label="Map layers">
      ${[['projects', 'Projects'], ['lines', 'Transmission lines'], ['dates', 'Upcoming dates'], ['names', 'County names']].map(([k, l]) => `<button type="button" class="pill" data-layer="${k}" aria-pressed="${state.layers.has(k)}">${l}</button>`).join('')}
    </div>` : ''}
    <svg class="map-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(opts.label || 'Map of West Virginia data center and power projects')}"></svg>
    <div class="map-tip" hidden></div>
    ${opts.scrubber ? `<div class="scrub">
      <div class="scrub-row">
        <button type="button" class="play" aria-label="Play the timeline">▶</button>
        <div class="track">
          <div class="base"></div><div class="fill"></div>
          <input type="range" min="0" max="${span}" step="1" value="${valOf(D.today)}" aria-label="Map date">
          <div class="handle"></div>
        </div>
      </div>
      <div class="scrub-cap" aria-live="polite"></div>
    </div>` : ''}
    ${opts.note ? `<p class="map-note">${opts.note}</p>` : ''}`;
  const svg = host.querySelector('svg'), tip = host.querySelector('.map-tip');

  // ---- static layers
  el('path', { class: 'shade', d: D.geo.counties.map(c => c.rings.map(ringPath).join('')).join(''), transform: 'translate(6 10)' }, svg);
  const gC = el('g', { class: 'g-counties' }, svg);
  const active = new Set(D.counties.map(c => c.name));
  const focusCounties = new Set(opts.focus ? (D.byId[opts.focus]?.counties || []) : opts.county ? [opts.county] : []);
  D.geo.counties.forEach(c => {
    const isLink = active.has(c.name) && mode !== 'locator';
    const cls = ['county', isLink ? 'link' : '', focusCounties.has(c.name) ? 'sel' : '', mode === 'counties' && active.has(c.name) ? 'hot' : ''].filter(Boolean).join(' ');
    const path = el('path', { d: c.rings.map(ringPath).join(''), class: cls, 'data-county': c.name }, gC);
    if (isLink) { path.setAttribute('tabindex', '-1'); el('title', {}, path).textContent = c.name + ' County: open the county sheet'; }
  });
  el('path', { class: 'border', d: D.geo.border.map(([a, b]) => 'M' + p(a).join(',') + 'L' + p(b).join(',')).join('') }, svg);
  const gNames = el('g', { class: 'g-names' }, svg);
  const gLines = el('g', { class: 'g-lines' }, svg);
  const gDates = el('g', { class: 'g-dates' }, svg);
  const gPts = el('g', { class: 'g-pts' }, svg);
  const gLbl = el('g', { class: 'g-lbl' }, svg);
  let lblCache = {};
  // Shown only when a small screen leaves some names off.
  const noteEl = mode === 'locator' ? null : Object.assign(document.createElement('p'), { className: 'map-note map-lblnote', hidden: true, textContent: 'Some names are hidden at this size. Tap a marker to open it, or turn the phone sideways.' });
  if (noteEl) svg.after(noteEl);

  function fs() { const w = svg.getBoundingClientRect().width || W; return Math.max(10, Math.min(30, 13.5 * W / w)); }

  function draw() {
    const f = fs(), day = state.day;
    // county names
    gNames.innerHTML = '';
    if (state.layers.has('names')) {
      D.geo.counties.forEach(c => {
        const [x, y] = p(c.label);
        const t = el('text', { x, y: y + f * .3, class: 'clbl', 'font-size': (f * .72).toFixed(1) }, gNames);
        t.textContent = c.name;
        if (focusCounties.has(c.name)) t.setAttribute('style', 'fill:var(--fg);font-weight:700');
      });
    }
    // lines (labels are placed with the project labels further down)
    gLines.innerHTML = '';
    const lineLbls = [], segs = [];
    if (state.layers.has('lines') && mode !== 'locator') {
      D.lines.forEach(l => {
        if (ymd(toDate(l.appears)) > day) return;
        const w = Math.max(2.5, f * .22);
        // Valley Link has no chosen route yet: show every potential route it has published.
        const paths = l.routes || [l.pts];
        // The routes are drawn as one soft band (the group carries the opacity, so overlaps don't stack):
        // it reads as "somewhere in here" rather than as 25 separate lines.
        const host = l.routes ? el('g', { class: 'ln-band' }, gLines) : gLines;
        paths.forEach(r => {
          const xy = r.map(p);
          el('polyline', { points: xy.map(q => q.join(',')).join(' '), fill: 'none', class: 'ln', 'stroke-width': l.routes ? Math.max(5, f * .5) : w }, host);
          xy.forEach((q, i) => { if (i) segs.push([...xy[i - 1], ...q]); });
        });
        const a = l.label_at ? p(l.label_at) : p(l.pts[Math.floor(l.pts.length / 2)]);
        lineLbls.push({ line: l, x: a[0], y: a[1], r: w, text: l.short, sub: l.map_sub || '', rank: LBL_RANK.line });
      });
    }
    // upcoming dates by county
    gDates.innerHTML = '';
    if (state.layers.has('dates') && mode !== 'locator') {
      const win = [day, (() => { const d = toDate(day); d.setDate(d.getDate() + (day === D.today ? 30 : 7)); return ymd(d); })()];
      const counts = {};
      D.events.forEach(e => { if (e.date && !e.tbd && e.county && e.county !== 'Statewide' && e.date >= win[0] && e.date <= win[1]) D.evCounties(e).forEach(c => { counts[c] = (counts[c] || 0) + 1; }); });
      D.geo.counties.forEach(c => {
        const n = counts[c.name]; if (!n) return;
        const [x, y] = p(c.label);
        const g = el('g', { transform: `translate(${x},${y})`, 'data-cal': c.name }, gDates);
        el('circle', { r: f * .46, class: 'evdot' }, g);
        const t = el('text', { y: f * .25, 'text-anchor': 'middle', 'font-size': (f * .7).toFixed(1), style: 'fill:#000;font-family:var(--mono);font-weight:700' }, g);
        t.textContent = n;
        el('title', {}, g).textContent = `${n} public date${n > 1 ? 's' : ''} in ${c.name} County in the next ${day === D.today ? 30 : 7} days`;
      });
    }
    // projects
    gPts.innerHTML = '';
    const ptLbls = [], obstacles = [], marks = [];
    if (state.layers.has('projects')) {
      D.projects.forEach(pr => {
        const st = statusOn(pr, day);
        if (!st) return;
        if (mode === 'locator' && pr.id !== opts.focus) return;
        const [x, y] = p([pr.lng, pr.lat]), c = statusColor(st), r = f * .55;
        const g = el('g', { class: 'pt', tabindex: mode === 'locator' ? null : 0, role: 'link', 'aria-label': `${pr.name}, ${STATUS[st].label}, ${pr.place}`, 'data-id': pr.id }, gPts);
        // A soft halo marks the projects that are moving (no animation).
        if (['construction', 'paused', 'certified', 'contested'].includes(st)) el('circle', { cx: x, cy: y, r: r * 2.1, fill: c, opacity: .18 }, g);
        if (isBitcoin(pr)) {
          // Bitcoin mines: a small ring with a ₿ inside, outlined in the status colour.
          const R = r * 1.15;
          el('circle', { cx: x, cy: y, r: R, fill: 'var(--map-land)', class: 'mk', stroke: st === 'operating' ? 'var(--fg-3)' : c, 'stroke-width': 1.8 }, g);
          const b = el('text', { x, y: y + R * .52, 'text-anchor': 'middle', 'font-size': (R * 1.45).toFixed(1), class: 'btc' }, g); b.textContent = '₿';
        } else if (st === 'operating') el('circle', { cx: x, cy: y, r: r * .6, fill: 'none', class: 'mk op', stroke: 'var(--fg-3)', 'stroke-width': 1.6 }, g);
        else if (st === 'grid') el('rect', { x: x - r * .85, y: y - r * .85, width: r * 1.7, height: r * 1.7, fill: c, class: 'mk', stroke: 'var(--map-land)', 'stroke-width': 2 }, g);
        else if (st === 'rumored') el('circle', { cx: x, cy: y, r: r * .8, fill: 'var(--map-land)', class: 'mk', stroke: c, 'stroke-width': 2, 'stroke-dasharray': '3 3' }, g);
        else if (st === 'proposed') el('circle', { cx: x, cy: y, r: r * .85, fill: 'var(--map-land)', class: 'mk', stroke: c, 'stroke-width': 2.5 }, g);
        else el('circle', { cx: x, cy: y, r, fill: c, class: 'mk', stroke: 'var(--map-land)', 'stroke-width': 2.5 }, g);
        el('circle', { cx: x, cy: y, r: r * 2.2, fill: 'transparent' }, g); // bigger hit area
        // Sites already operating stay quiet: no label, the name shows on hover.
        obstacles.push([x - r * 1.1, y - r * 1.1, x + r * 1.1, y + r * 1.1, 1.5]); marks.push([x, y]);
        if (mode === 'locator' || (st === 'operating' && opts.focus !== pr.id)) return;
        ptLbls.push({ pr, g, x, y, r: r * 1.05, text: SHORT[pr.id] || pr.short, sub: pr.verify ? '⚠ VERIFY' : '', rank: LBL_RANK[st] ?? 2 });
      });
    }
    // county names (when shown) are light obstacles: better not to cover them
    if (state.layers.has('names')) D.geo.counties.forEach(c => { const [x, y] = p(c.label), w = c.name.length * f * .72 * .56; obstacles.push([x - w / 2, y - f * .35, x + w / 2, y + f * .4, .35]); });
    // date dots are obstacles too
    gDates.querySelectorAll('circle').forEach(c => { const g = c.parentNode, m = /translate\(([-\d.]+),([-\d.]+)\)/.exec(g.getAttribute('transform')); if (m) { const R = f * .5; obstacles.push([+m[1] - R, +m[2] - R, +m[1] + R, +m[2] + R, 1]); } });
    layoutLabels([...ptLbls, ...lineLbls], obstacles, segs, f, marks);
  }

  // Measure each label, place them all together, then draw text and leader lines.
  function layoutLabels(items, obstacles, segs, f, marks) {
    gLbl.innerHTML = '';
    if (!items.length) return;
    const fsMain = f, fsSub = f * .68, pad = f * .18;
    items.forEach(it => {
      const host = it.g ? el('g', { class: 'pt', 'data-id': it.pr.id, 'aria-hidden': 'true' }, gLbl) : el('g', { class: 'lnlbl', 'aria-hidden': 'true' }, gLbl);
      const t = el('text', { class: 'lbl' + (it.line ? ' lbl-line' : ''), 'font-size': fsMain.toFixed(1), 'stroke-width': (f * .3).toFixed(1) }, host);
      t.textContent = it.text;
      let w = 0;
      try { w = t.getComputedTextLength(); } catch (e) { /* not rendered yet */ }
      if (!w) w = it.text.length * fsMain * .56;
      let s = null, sw = 0;
      if (it.sub) {
        s = el('text', { class: 'lbl lbl-sub' + (it.sub.startsWith('⚠') ? ' lbl-vfy' : ''), 'font-size': fsSub.toFixed(1), 'stroke-width': (f * .24).toFixed(1) }, host);
        s.textContent = it.sub;
        try { sw = s.getComputedTextLength(); } catch (e) { /* ignore */ }
        if (!sw) sw = it.sub.length * fsSub * .56;
      }
      Object.assign(it, { host, t, s, w: Math.max(w, sw) + pad * 2, h: fsMain * 1.15 + (s ? fsSub * 1.2 : 0) + pad });
    });
    // Same labels at the same size as last time (the time slider redraws every frame): reuse the layout.
    const tight = svg.getBoundingClientRect().width < 520;
    const key = f.toFixed(2) + tight + items.map(it => it.text + Math.round(it.x) + ',' + Math.round(it.y) + ',' + Math.round(it.w)).join('|');
    if (lblCache.key === key) items.forEach((it, i) => Object.assign(it, lblCache.out[i]));
    else {
      placeLabels(items, obstacles, segs, f, [2, 2, W - 2, projection().H - 2], marks, tight);
      lblCache = { key, out: items.map(it => ({ box: it.box, far: it.far, drop: it.drop })) };
    }
    const dropped = items.filter(it => it.drop).length;
    if (noteEl) noteEl.hidden = !dropped;
    items.forEach(it => {
      if (it.drop) { it.host.remove(); return; }
      const [x0, y0, x1] = it.box;
      // Align the text to the side the label sits on, so it reads as attached to its marker.
      const cxBox = (x0 + x1) / 2, side = cxBox > it.x + 1 ? 'start' : cxBox < it.x - 1 ? 'end' : 'middle';
      const tx = side === 'start' ? x0 + pad : side === 'end' ? x1 - pad : cxBox;
      it.t.setAttribute('x', tx.toFixed(1)); it.t.setAttribute('y', (y0 + pad / 2 + fsMain * .9).toFixed(1)); it.t.setAttribute('text-anchor', side);
      if (it.s) { it.s.setAttribute('x', tx.toFixed(1)); it.s.setAttribute('y', (y0 + pad / 2 + fsMain * 1.15 + fsSub * .95).toFixed(1)); it.s.setAttribute('text-anchor', side); }
      if (it.far) {  // labels right beside their marker stay plain; callouts get a thin leader
        // Leader: from the marker's edge to the label's text (its side, at the height of the name),
        // or to the top / bottom of a label centred above or below.
        const midY = y0 + pad / 2 + fsMain * .55;
        let nx, ny;
        if (side === 'start') { nx = x0 + pad - 3; ny = midY; }
        else if (side === 'end') { nx = x1 - pad + 3; ny = midY; }
        else { nx = cxBox; ny = it.y < y0 ? y0 + pad / 2 - 1 : it.box[3] - pad / 2 + 1; }
        const dx = nx - it.x, dy = ny - it.y, L = Math.hypot(dx, dy) || 1, r0 = it.line ? 0 : it.r + 2;
        if (L - r0 > f * .9) {
          const ld = el('line', { class: 'leader', x1: (it.x + dx / L * r0).toFixed(1), y1: (it.y + dy / L * r0).toFixed(1), x2: nx.toFixed(1), y2: ny.toFixed(1) });
          it.host.insertBefore(ld, it.host.firstChild);
          if (it.line) el('circle', { class: 'leader-dot', cx: it.x.toFixed(1), cy: it.y.toFixed(1), r: Math.max(1.8, f * .12).toFixed(1) }, it.host);
        }
      }
    });
  }

  // ---- slider
  function caption(day) {
    const cap = host.querySelector('.scrub-cap'); if (!cap) return;
    let best = null;
    for (const m of M) if (m.day <= day) best = m;
    const ahead = day > D.today ? M.find(m => m.day >= day) || M.filter(m => m.day > D.today).pop() : null;
    const it = ahead || best;
    const label = day === D.today ? 'Today · ' + fmtDate(day) : fmtDate(day);
    const visible = D.projects.filter(pr => statusOn(pr, day)).length;
    cap.innerHTML = it ? `<b>${esc(label)}</b><span>${visible} on the map. ${ahead ? '' : '<span class="dim">Latest:</span> '}${esc(it.t)}${it.verify ? ' <span class="vfy">⚠ Verify</span>' : ''}</span>` : `<b>${esc(label)}</b><span>Nothing on the record yet.</span>`;
  }
  function setDay(day, fromUser) {
    state.day = day;
    const inp = host.querySelector('input[type=range]');
    if (inp) {
      const v = valOf(day); if (!fromUser) inp.value = v;
      host.querySelector('.fill').style.width = (v / span * 100) + '%';
      host.querySelector('.handle').style.left = (v / span * 100) + '%';
      inp.setAttribute('aria-valuetext', fmtDate(day));
    }
    draw(); caption(day);
  }
  if (opts.scrubber) {
    const track = host.querySelector('.track');
    const ticks = [['2025-04-30', 'HB 2014 LAW', 'first'], ['2026-02-01', 'FEB 2026 · PENZANCE'], ['2026-09-03', 'SEP 3 · MASON CERTS'], [D.today, 'TODAY', 'today'], ['2027-03-06', 'MAR 6 · MARL', 'lastlbl']];
    ticks.forEach(([d, l, cls]) => {
      if (d > END) return;
      const k = document.createElement('div');
      k.className = 'tick' + (d > D.today ? ' future' : '') + (cls ? ' ' + cls : '');
      k.style.left = (valOf(d) / span * 100) + '%';
      k.innerHTML = `<span>${l}</span>`;
      track.insertBefore(k, track.querySelector('input'));
    });
    const inp = host.querySelector('input[type=range]');
    inp.addEventListener('input', () => { stop(); setDay(dayAt(+inp.value), true); });
    const btn = host.querySelector('.play');
    btn.addEventListener('click', () => state.playing ? stop() : play(state.day >= D.today ? START : state.day));
  }
  function play(from) {
    stop(); state.playing = true;
    const btn = host.querySelector('.play'); if (btn) { btn.textContent = '❚❚'; btn.setAttribute('aria-label', 'Pause the timeline'); }
    const v0 = valOf(from), v1 = valOf(D.today), dur = Math.max(2500, (v1 - v0) / 120 * 1000);
    let t0 = null;
    const stepF = ts => {
      if (!host.isConnected) return stop();
      if (t0 === null) t0 = ts;
      const k = Math.min(1, (ts - t0) / dur), e = 1 - Math.pow(1 - k, 2);
      setDay(dayAt(v0 + (v1 - v0) * e));
      if (k < 1) state.raf = requestAnimationFrame(stepF); else stop();
    };
    state.raf = requestAnimationFrame(stepF);
  }
  function stop() {
    cancelAnimationFrame(state.raf); state.playing = false;
    const btn = host.querySelector('.play'); if (btn) { btn.textContent = '▶'; btn.setAttribute('aria-label', 'Play the timeline'); }
  }

  // ---- interaction
  svg.addEventListener('click', ev => {
    const pt = ev.target.closest('.pt');
    if (pt && mode !== 'locator') { go('/projects/' + pt.dataset.id); return; }
    const cal = ev.target.closest('[data-cal]');
    if (cal) { go('/calendar?county=' + encodeURIComponent(cal.dataset.cal)); return; }
    const c = ev.target.closest('.county.link');
    if (c && opts.onCounty) { opts.onCounty(c.dataset.county); return; }
    if (c) go('/counties/' + c.dataset.county.toLowerCase().replace(/[^a-z0-9]+/g, '-'));
  });
  svg.addEventListener('keydown', ev => { if ((ev.key === 'Enter' || ev.key === ' ') && ev.target.closest('.pt')) { ev.preventDefault(); go('/projects/' + ev.target.closest('.pt').dataset.id); } });
  const showTip = (target, cx, cy) => {
    const pt = target.closest('.pt'), cty = target.closest('.county.link');
    if (pt) {
      const pr = D.byId[pt.dataset.id], st = statusOn(pr, state.day);
      tip.innerHTML = `<span>${esc(STATUS[st].label)}${isBitcoin(pr) ? ' · Bitcoin mine' : ''}</span><b>${esc(pr.name)}</b>${esc(pr.place)}`;
    } else if (cty && mode !== 'locator') {
      const c = D.counties.find(x => x.name === cty.dataset.county);
      tip.innerHTML = `<span>County sheet</span><b>${esc(c.name)} County</b>${c.projects.length ? c.projects.length + ' project' + (c.projects.length > 1 ? 's' : '') + ' · ' : ''}${c.standing.length ? c.standing.length + ' standing meeting' + (c.standing.length > 1 ? 's' : '') : 'dates on the calendar'}`;
    } else { tip.hidden = true; return; }
    const r = host.getBoundingClientRect();
    tip.hidden = false;
    const x = Math.min(cx - r.left + 14, r.width - tip.offsetWidth - 8), y = Math.max(8, cy - r.top - tip.offsetHeight - 10);
    tip.style.left = x + 'px'; tip.style.top = y + 'px';
  };
  svg.addEventListener('pointermove', ev => { if (ev.pointerType === 'mouse') showTip(ev.target, ev.clientX, ev.clientY); });
  svg.addEventListener('pointerleave', () => { tip.hidden = true; });
  svg.addEventListener('focusin', ev => { const b = ev.target.getBoundingClientRect(); showTip(ev.target, b.right, b.top); });
  svg.addEventListener('focusout', () => { tip.hidden = true; });
  host.querySelectorAll('[data-layer]').forEach(b => b.addEventListener('click', () => {
    const k = b.dataset.layer; state.layers.has(k) ? state.layers.delete(k) : state.layers.add(k);
    b.setAttribute('aria-pressed', state.layers.has(k)); draw();
  }));

  // ---- resize: labels are sized in screen pixels
  let rt = 0;
  const ro = new ResizeObserver(() => { clearTimeout(rt); rt = setTimeout(draw, 80); });
  ro.observe(svg);

  setDay(D.today);
  if (opts.autoplay && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
    let played = false; try { played = sessionStorage.getItem('wvaiwatch.played') === '1'; sessionStorage.setItem('wvaiwatch.played', '1'); } catch (e) { /* ignore */ }
    if (!played) { setDay(START); setTimeout(() => play(START), 400); }
  }
  const select = name => gC.querySelectorAll('.county').forEach(x => x.classList.toggle('sel', x.dataset.county === name));
  return { setDay, draw, select };
}
