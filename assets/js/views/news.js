// News: one feed, newest first. Outside headlines gathered by tools/fetch_news.py (data/news.json), grouped into stories,
// mixed with our own work: desk log (data/desk.json), Rook's Reads (data/reads.json) and hub stories (data/hubs.json).
import { D } from '../data.js';
import { esc, safeUrl, MON, countyHref } from '../lib.js';
import { readsRail, wireListen } from './reads.js';

const when = iso => { const d = new Date(iso); return isNaN(d) ? '' : MON[d.getMonth()] + ' ' + d.getDate(); };
export function ago(iso) {
  const h = Math.round((Date.now() - new Date(iso)) / 3600000);
  if (!isFinite(h)) return '';
  if (h < 1) return 'less than an hour ago';
  if (h < 48) return h + ' hour' + (h === 1 ? '' : 's') + ' ago';
  return Math.round(h / 24) + ' days ago';
}

/** Group items into stories: the lead item plus the other outlets that covered it. Newest first. */
export function stories({ project, source, q } = {}) {
  const by = new Map();
  (D.news.items || []).forEach(i => { const k = i.story || i.id; if (!by.has(k)) by.set(k, []); by.get(k).push(i); });
  let list = [...by.entries()].map(([k, items]) => {
    const lead = items.find(i => i.id === k) || items[0];
    return { lead, also: items.filter(i => i !== lead), latest: items.reduce((m, i) => i.d > m ? i.d : m, ''), projects: [...new Set(items.flatMap(i => i.projects || []))] };
  });
  if (project) list = list.filter(s => s.projects.includes(project));
  if (source) list = list.filter(s => [s.lead, ...s.also].some(i => i.source === source));
  if (q) { const qq = q.toLowerCase(); list = list.filter(s => [s.lead, ...s.also].some(i => (i.title + ' ' + i.summary + ' ' + i.source).toLowerCase().includes(qq))); }
  return list.sort((a, b) => a.latest < b.latest ? 1 : -1);
}

export function storyHTML(s, { summary = false, tags = true } = {}) {
  const l = s.lead;
  return `<article class="news-item">
    <div class="news-meta"><time datetime="${esc(l.d)}">${esc(when(l.d))}</time><span>${esc(l.source)}</span>${l.by ? `<span class="news-by">by ${esc(l.by)}</span>` : ''}</div>
    <h3><a href="${esc(safeUrl(l.url))}" target="_blank" rel="noopener">${esc(l.title)}</a></h3>
    ${summary && l.summary ? `<p class="news-sum">${esc(l.summary)}</p>` : ''}
    <div class="news-foot">
      ${tags && [s.lead, ...s.also].some(i => i.energy) ? `<span class="tag tag-energy" title="Coal, gas, utilities and the grid">Energy</span>` : ''}
      ${tags ? s.projects.map(id => `<a class="tag" href="${D.projLink(id)}">${esc(D.projName(id))}</a>`).join('') : ''}
      ${s.also.length ? `<details class="news-also"><summary>+${s.also.length} more outlet${s.also.length > 1 ? 's' : ''}</summary>${s.also.map(i => `<a href="${esc(safeUrl(i.url))}" target="_blank" rel="noopener">${esc(i.source)}: ${esc(i.title)}</a>`).join('')}</details>` : ''}
    </div>
  </article>`;
}

export const newsNote = () => `Outside headlines are gathered ${D.news.schedule ? D.news.schedule + ' ' : ''}from ${D.news.sources ? D.news.sources.length : 'several'} sources${D.news.updated ? ', last updated ' + ago(D.news.updated) : ''}. They are each outlet's own words; we haven't checked them. Our own work is marked by type and color.`;

// ---- One feed: outside news plus our own work, each item marked by type (label + color).
// Color is never the only signal: every item carries its text label too.
// Picks and Video join in the next PR, when their data files exist.
export const TYPES = [
  ['ours', 'Our coverage', 'WV AI Hub'],
  ['read', "Rook's Read", "Rook's Read"],
  ['hubs', 'Hubs', 'Hubs'],
  ['news', 'Outside news', ''],
];
const TYPE_LABEL = Object.fromEntries(TYPES.map(([k, , l]) => [k, l]));
const plain = h => String(h || '').replace(/<[^>]+>/g, ' ').replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&').replace(/\s+/g, ' ').trim();
const clip = (t, n = 240) => t.length > n ? t.slice(0, t.lastIndexOf(' ', n)) + '…' : t;
// Date-only items sort as midday Eastern on their day, so a same-day headline with a time can land either side.
const sortKey = d => d && d.length === 10 ? d + 'T17:00:00Z' : d || '';

/** Every item in the feed, newest first. Each: { type, d, key, ... } */
export function feedItems() {
  const out = stories().map(s => ({ type: 'news', d: s.latest, key: s.lead.id, s, projects: s.projects,
    hay: [s.lead, ...s.also].map(i => i.title + ' ' + (i.summary || '') + ' ' + i.source).join(' ') }));
  (D.reads || []).forEach(r => out.push({ type: 'read', d: r.d, key: 'read-' + r.id, r, projects: r.projects || [],
    hay: r.title + ' ' + (r.body || []).join(' ') }));
  (D.desk || []).forEach((e, i) => out.push({ type: 'ours', d: e.d, key: 'desk-' + i, e, projects: e.project ? [e.project] : [], hay: e.t }));
  (D.articles || []).forEach(a => out.push({ type: 'ours', d: a.d, key: 'art-' + a.id, a, projects: a.projects || [],
    hay: a.title + ' ' + (a.body || []).join(' ') + ' ' + (a.counties || []).join(' ') }));
  (D.hubs || []).forEach(h => (h.stories || []).forEach((st, i) => { if (st.d && !st.dnote) out.push({ type: 'hubs', d: st.d, key: 'hf-' + h.id + '-' + i, st,
    projects: [], hay: st.title + ' ' + plain(st.html) + ' ' + (st.sources || []).map(x => x.label).join(' ') + ' ' + (st.county || '') }); }));
  return out.sort((a, b) => sortKey(a.d) < sortKey(b.d) ? 1 : sortKey(a.d) > sortKey(b.d) ? -1 : 0);
}

const typeTag = t => TYPE_LABEL[t] ? `<span class="type-tag tt-${t}">${esc(TYPE_LABEL[t])}</span>` : '';
const projTags = ids => ids.map(id => `<a class="tag" href="${D.projLink(id)}">${esc(D.projName(id))}</a>`).join('');

export function feedItemHTML(it) {
  if (it.type === 'news') return storyHTML(it.s, { summary: true });
  let body = '';
  if (it.type === 'read') {
    const r = it.r;
    body = `<div class="news-meta"><time datetime="${esc(r.d)}">${esc(when(r.d + 'T12:00:00'))}</time>${typeTag('read')}</div>
      <h3><a class="own" href="/reads/${esc(r.id)}">${esc(r.title)}</a></h3>
      <p class="news-sum">${esc(clip((r.body || [''])[0].replace(/\s*\[\d+\]/g, '')))}</p>
      <div class="news-foot">${r.anthropic ? '<span class="tag">Anthropic: conflict disclosed</span>' : ''}${projTags(it.projects)}</div>`;
  } else if (it.type === 'ours' && it.a) {
    const a = it.a, src = (a.sources || [])[0];
    const lf = a.kind === 'longform';
    body = `<div class="news-meta"><time datetime="${esc(a.d)}">${esc(when(a.d + 'T12:00:00'))}</time>${typeTag('ours')}<span>${lf ? 'Long read' : 'Catch-up'}</span></div>
      <h3>${lf ? `<a class="own" href="/stories/${esc(a.id)}">${esc(a.title)}</a>` : esc(a.title)}</h3>
      <p class="news-sum">${esc(clip(lf && a.dek ? a.dek : (a.body || [''])[0].replace(/\s*\[\d+\]/g, '')))}</p>
      <div class="news-foot">${(a.counties || []).map(c => c === 'Statewide' ? '<span class="tag">Statewide</span>' : `<a class="tag" href="${countyHref(c)}">${esc(c)} Co.</a>`).join('')}${projTags(it.projects)}${src ? `<a class="tag" href="${esc(safeUrl(src.url))}" target="_blank" rel="noopener">${esc(src.label)} ↗</a>` : ''}</div>`;
  } else if (it.type === 'ours') {
    const e = it.e;
    body = `<div class="news-meta"><time datetime="${esc(e.d)}">${esc(when(e.d + 'T12:00:00'))}</time>${typeTag('ours')}</div>
      <p class="feed-desk">${esc(e.t)}</p>
      <div class="news-foot">${projTags(it.projects)}${e.src ? `<a class="tag" href="${esc(safeUrl(e.src))}" target="_blank" rel="noopener">Source ↗</a>` : ''}<a class="tag" href="/desk">Desk log</a></div>`;
  } else if (it.type === 'hubs') {
    const st = it.st;
    body = `<div class="news-meta"><time datetime="${esc(st.d)}">${esc(when(st.d + 'T12:00:00'))}</time>${typeTag('hubs')}</div>
      <h3><a class="own" href="/hubs#${esc(it.key)}">${esc(st.title)}</a></h3>
      <p class="news-sum">${esc(clip(plain(st.html)))}</p>
      <div class="news-foot">${st.county ? `<span class="tag">${esc(st.county)} Co.</span>` : ''}${(st.sources || []).slice(0, 1).map(x => `<a class="tag" href="${esc(safeUrl(x.url))}" target="_blank" rel="noopener">${esc(x.label)} ↗</a>`).join('')}</div>`;
  }
  return `<article class="news-item feed-item ft-${it.type}">${body}</article>`;
}

export function news(main, q) {
  const all = feedItems();
  const outlets = [...new Set((D.news.items || []).map(i => i.source))].sort((a, b) => a.localeCompare(b));
  const pids = [...new Set(all.flatMap(i => i.projects))].filter(p => D.byId[p] || D.extraNames[p]).sort((a, b) => D.projName(a).localeCompare(D.projName(b)));
  const count = t => all.filter(i => i.type === t).length;
  const st = { type: TYPE_LABEL[q.get('type')] !== undefined ? q.get('type') : '' };
  main.innerHTML = `<div class="wrap">
    <header style="padding-top:28px">
      <div class="kicker">News · one feed</div>
      <h1 class="page-h">In the <em>news</em></h1>
      <p class="lede">Everything we're reading and everything we publish on AI, data centers and the power buildout in West Virginia, and the issues around it: electricity rates and the grid, coal and gas, water, land and eminent domain, jobs and taxes, and the national and world developments that shape them. Outside headlines are linked as published; they are the outlet's claims, not ours. Our own work is marked.</p>
      <p class="dim" style="font-size:13.5px;margin-top:10px;max-width:820px">${esc(newsNote())} Hub stories are also kept by place and topic on the <a href="/hubs">Hubs page</a>.</p>
    </header>
    <section class="nw-lead">
      <div class="nw-main">
    <div class="pills feed-types" id="nwT" role="group" aria-label="Show">
      <button type="button" class="pill" data-type="" aria-pressed="false">All <span class="hf-n">${all.length}</span></button>
      ${TYPES.map(([k, l]) => `<button type="button" class="pill" data-type="${k}" aria-pressed="false"><i class="tt-dot tt-${k}" aria-hidden="true"></i>${esc(l)} <span class="hf-n">${count(k)}</span></button>`).join('')}
    </div>
    <div class="cx-toolbar">
      <input class="rc-search" id="nwQ" type="search" placeholder="Search the feed" aria-label="Search the feed" value="${esc(q.get('q') || '')}">
      <label>Project <select id="nwP"><option value="">All</option>${pids.map(p => `<option value="${p}"${p === q.get('project') ? ' selected' : ''}>${esc(D.projName(p))}</option>`).join('')}</select></label>
      <label>Outlet <select id="nwS"><option value="">All</option>${outlets.map(o => `<option${o === q.get('source') ? ' selected' : ''}>${esc(o)}</option>`).join('')}</select></label>
      <span class="dim mono" id="nwN" role="status" aria-live="polite" style="font-size:12px"></span>
    </div>
    <section class="news-list" id="nwList"></section>
      </div>
      <aside class="fp-rail nw-rail" aria-label="Rook's Read">${readsRail({ more: true })}</aside>
    </section>
  </div>`;
  const $ = id => main.querySelector('#' + id);
  const render = () => {
    const qq = $('nwQ').value.trim().toLowerCase(), project = $('nwP').value, source = $('nwS').value;
    const list = all.filter(it =>
      (!st.type || it.type === st.type) &&
      (!project || it.projects.includes(project)) &&
      (!source || (it.type === 'news' && [it.s.lead, ...it.s.also].some(i => i.source === source))) &&
      (!qq || qq.split(/\s+/).every(w => it.hay.toLowerCase().includes(w))));
    $('nwN').textContent = list.length + ' of ' + all.length;
    main.querySelectorAll('#nwT .pill').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.type === st.type)));
    let html = '', month = '';
    list.forEach(it => {
      const d = new Date(sortKey(it.d)), m = d.toLocaleString('en-US', { month: 'long', year: 'numeric', timeZone: 'America/New_York' });
      if (m !== month) { html += `<div class="cx-group-h" style="margin-top:22px">${esc(m)}</div>`; month = m; }
      html += feedItemHTML(it);
    });
    $('nwList').innerHTML = html || '<p class="empty">Nothing matches.</p>';
    const p = new URLSearchParams();
    if (st.type) p.set('type', st.type);
    if (qq) p.set('q', $('nwQ').value.trim());
    if (project) p.set('project', project);
    if (source) p.set('source', source);
    history.replaceState(null, '', '/news' + (p.toString() ? '?' + p : '') + location.hash);
  };
  $('nwT').addEventListener('click', e => { const b = e.target.closest('[data-type]'); if (!b) return; st.type = b.dataset.type; render(); });
  ['nwQ', 'nwP', 'nwS'].forEach(id => $(id).addEventListener('input', render));
  render();
  const stopListen = wireListen(main);
  window.addEventListener('routechange', stopListen, { once: true });
  return 'News';
}
