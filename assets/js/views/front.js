// Front page: map and news on the left, Rook's three latest Reads and "Coming up" in the right rail,
// then projects by status and where each case stands. Design: /design (Dec 2026 mockup, version 20).
import { D, updatedLine } from '../data.js';
import { esc, safeUrl, toDate, DAYS, MONTHS, MON, DOW, STAGES, STATUS, STATUS_ORDER, statusColor, store, timeRange, isBitcoin } from '../lib.js';
import { mountMap } from '../map.js';
import { stories } from './news.js';

// Short labels for the date tags in "Coming up".
const TYPE = { hearing: 'Hearing', psc: 'PSC', court: 'Court', legislature: 'Legislature', protest: 'Rally', community: 'Town hall', government: 'Government', developer: 'Developer open house', money: 'Money' };
const STAGE_COLOR = { prefiling: 'var(--fg-3)', open: 'var(--cyan)', briefing: 'var(--legal)', awaiting: 'var(--signal)', closed: 'var(--fg-2)' };
const ROOK_SVG = '<svg viewBox="0 0 100 100" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path fill="currentColor" fill-opacity=".22" stroke-width="2" d="M70 22c-1-4-4-6-6-7 1-2 0-4-2-5-2 1-3 0-4-1-3-2-6-1-8 0-2-2-5-2-8-1-2 1-4 0-6 1-3 1-4 3-5 5-3 0-5 2-6 5-2 2-1 5-2 7-2 2-3 5-2 8-2 2-3 5-2 8 1 2 0 5 0 7 1 3 3 4 3 7 0 3 2 6 5 7 2 1 4 0 6 0-2-3-2-6 0-9 1-2 4-3 5-6 1-2 0-5 2-7 2-3 6-3 9-5 3-1 5-3 8-4 4-2 7-4 9-6z"/><path stroke-width="1.2" d="M26 26c6-8 15-11 25-10M24 36c4-9 12-14 22-14M21 47c2-9 8-15 16-18M22 58c0-8 4-14 10-18M27 68c-2-6 0-12 5-16M38 15c6-3 13-3 19 0M52 12c6 1 11 4 15 9"/><path stroke-width="1.2" d="M44 8c-2-2-5-3-8-2M58 9c2-3 5-4 8-3M28 18c-3-1-6 0-8 2M17 40c-3 0-5 2-5 4M18 60c-3 1-4 4-3 6M31 74c-1 2-3 3-5 3"/><path stroke-width="2.4" d="M70 22c3 2 5 6 6 10l2 6c1 2 3 3 5 5 1 1 1 3-1 3l-4 1c1 2 0 3-2 4"/><path stroke-width="1.8" d="M62 28c3-1 7-1 10 1"/><path stroke-width="1.8" d="M63 34c2-2 5-2 7 0-2 1-5 1-7 0z"/><circle cx="67.3" cy="33.6" r="1.1" fill="currentColor" stroke="none"/><path stroke-width="1.2" d="M60 38c2 2 5 3 8 3"/><path stroke-width="1.8" d="M50 38c-3-1-5 2-4 5 0 3 3 5 5 4"/><path fill="currentColor" fill-opacity=".3" stroke-width="2" d="M50 47c0 8 4 15 10 19 5 3 11 3 15-1 3-3 3-7 2-11l-2-2c-1 1-3 2-5 2l-3-1c-3 0-5-2-6-4l-3-1c-3 0-5-1-8-1z"/><path stroke-width="1" d="M54 52l1 4M58 56l1 4M62 59v4M66 60l-1 4M70 60l-1 3M74 57l-2 3M56 61l2 3M64 64v3"/><path stroke-width="1.6" d="M70 51c2 0 4 0 6-1"/><path stroke-width="2" d="M56 66l-2 11M70 66l1 10"/><path stroke-width="2.2" d="M54 77l-7 9 9 5 5-11M71 76l6 9-9 6-3-11"/><path stroke-width="2.4" d="M47 86c-10 2-17 7-20 14M77 85c9 2 15 7 18 15"/></svg>';

/** First sentence of a Read, without its [n] source markers. */
const dek = r => { const p = String((r.body || [])[0] || '').replace(/\s*(\[\d+\])+/g, ''); return (p.match(/^.*?[.!?](\s|$)/) || [p])[0].trim().slice(0, 240); };
function readTags(r) {
  const pj = (r.projects || []).map(id => D.byId[id]).filter(Boolean);
  const cos = Object.fromEntries((D.companies.companies || []).map(c => [c.id, c.name.split(' (')[0]]));
  const counties = [...new Set(pj.flatMap(p => p.counties))].sort();
  return [...counties.map(c => ['county', c + ' Co.', '#/county/' + c.toLowerCase().replace(/[^a-z0-9]+/g, '-')]),
    ...pj.map(p => ['project', p.short, '#/project/' + p.id]),
    ...(r.companies || []).map(id => ['company', cos[id] || id, '#/company/' + id])];
}
function readHTML(r, i) {
  const d = toDate(r.d), tags = readTags(r), shown = tags.slice(0, i ? 5 : 8);
  return `<article class="fp-read">
    <time datetime="${esc(r.d)}">${DOW[d.getDay()]}, ${MON[d.getMonth()]} ${d.getDate()}</time>
    <h3><a href="#/rook/${esc(r.id)}">${esc(r.title)}</a></h3>
    <p>${esc(dek(r))}</p>
    <div class="fp-btns"><a class="fp-read-btn" href="#/rook/${esc(r.id)}">Read</a>${r.audio ? `<button type="button" class="fp-play" data-audio="${esc(safeUrl(r.audio))}"><span aria-hidden="true">▶</span>Listen</button><span class="fut" title="Planned">Follow podcast</span>` : ''}</div>
    <div class="fp-tags">${shown.map(([k, v, h]) => `<a class="fp-tg ${k}" href="${esc(h)}">${esc(v)}</a>`).join('')}${tags.length > shown.length ? `<span class="fp-tg">+${tags.length - shown.length}</span>` : ''}</div>
  </article>`;
}

export function front(main) {
  const T = D.today, td = toDate(T);
  const counties = [...new Set(D.counties.map(c => c.name))].sort();
  let county = store.get('fpCounty') || 'All';
  if (county !== 'All' && !counties.includes(county)) county = 'All';
  const tracked = D.projects.filter(p => p.status !== 'operating');
  const operating = D.projects.filter(p => p.status === 'operating');
  const used = STATUS_ORDER.filter(k => D.projects.some(p => p.status === k && !isBitcoin(p)));
  const reads = (D.reads || []).slice(0, 3);
  const allStories = stories();
  const stageN = id => D.docket.filter(k => k.stage === id).length;
  const stageTot = STAGES.reduce((a, s) => a + stageN(s.id), 0) || 1;

  main.innerHTML = `
  <div class="wrap fp">
    <div class="fp-date">${DAYS[td.getDay()]}, ${MONTHS[td.getMonth()]} ${td.getDate()}, ${td.getFullYear()} · Data updated ${esc(updatedLine())}</div>
    <header class="fp-mast">
      <h1>West Virginia's <span class="ai">AI</span> Hub</h1>
      <p>The public record on West Virginia's data centers, power plants and power lines. A source on every line; ⚠ marks what we couldn't confirm.</p>
    </header>

    <section class="fp-lead">
      <div class="fp-colL">
        <div class="fp-blk fp-b-map">
          <div class="fp-sh"><h2 class="quiet">${tracked.length} projects, ${D.lines.length} power lines</h2><a href="#/projects">All projects →</a></div>
          <div id="fpMap"></div>
          <div class="fp-legend">${used.map(k => `<span><i class="lg lg-${k}" style="--c:${statusColor(k)}"></i>${esc(STATUS[k].label)} · ${D.projects.filter(p => p.status === k && !isBitcoin(p)).length}</span>`).join('')}
            <span><i class="lg lg-line"></i>Proposed power line</span>
            ${D.projects.some(isBitcoin) ? '<span><b class="btc">₿</b> Bitcoin mine</span>' : ''}</div>
          <p class="fp-note">Markers are approximate (town or road level). Lines are illustrative corridors. Click a county to see its dates.</p>
        </div>
        <div class="fp-blk fp-b-news">
          <div class="fp-sh"><h2>In the news</h2><a href="#/news">All ${allStories.length} stories →</a></div>
          <div id="fpNews">${allStories.slice(0, 30).map(s => `<div class="fp-story"><a href="${esc(safeUrl(s.lead.url))}" target="_blank" rel="noopener">${esc(s.lead.title)}</a>
            <div class="m">${esc(s.lead.source)}${s.also.length ? ` + ${s.also.length} more outlet${s.also.length > 1 ? 's' : ''}` : ''} · ${esc(fmtShort(s.latest))}</div></div>`).join('')}</div>
        </div>
      </div>

      <aside class="fp-rail" aria-label="Rook's Read and coming up">
        <div class="fp-blk fp-b-reads">
          <div class="fp-rbanner">
            <a class="fp-av" href="#/desk/rook" aria-label="About Rook Calloway">${ROOK_SVG}</a>
            <div class="fp-rb-t"><h2>Rook's Read</h2><div class="fp-rb-by">by <a href="#/desk/rook">Rook Calloway</a> · AI columnist · checked by <a href="#/desk/mercer">Mercer Lang</a></div></div>
            <div class="fp-acts"><span class="fut" title="Planned">Podcast</span><span class="fut" title="Planned">RSS</span></div>
          </div>
          <div class="fp-allr"><a href="#/rook">All Reads →</a></div>
          ${reads.length ? reads.map(readHTML).join('') : '<p class="fp-note">No Reads yet.</p>'}
          <p class="fp-note">Rook is an AI persona; every Read is approved by the editor before it appears. Dashed buttons are planned, not built yet.</p>
        </div>
        <div class="fp-blk fp-b-coming">
          <div class="fp-sh"><h2>Coming up</h2><a href="#/calendar">Full calendar →</a></div>
          <div class="fp-ctl"><label for="fpCounty">Show</label><select id="fpCounty"><option value="All">Everything</option>${counties.map(c => `<option${c === county ? ' selected' : ''}>${esc(c)}</option>`).join('')}</select><span class="fut" title="Planned">+ Follow</span></div>
          <div id="fpComing"></div>
        </div>
      </aside>
    </section>
  </div>

  <section class="fp-band"><div class="wrap fp-glance">
    <div>
      <div class="fp-sh"><h2>Projects by status</h2><a href="#/projects">Projects →</a></div>
      <div class="fp-counts">${STATUS_ORDER.map(k => [k, D.projects.filter(p => p.status === k).length]).filter(x => x[1]).map(([k, n]) => `<a href="#/projects"><b style="color:${statusColor(k)}">${n}</b><span>${esc(STATUS[k].label)}</span></a>`).join('')}</div>
      <p class="fp-note">Under HB 2014, state-certified sites skip county zoning. ${D.certified.length} projects have been certified.</p>
    </div>
    <div>
      <div class="fp-sh"><h2>Where each case stands</h2><a href="#/docket">Cases →</a></div>
      <div class="fp-stack" role="img" aria-label="${STAGES.map(s => stageN(s.id) + ' ' + s.label).join(', ')}">${STAGES.map(s => `<i style="width:${stageN(s.id) / stageTot * 100}%;background:${STAGE_COLOR[s.id]}"></i>`).join('')}</div>
      <div class="fp-keys">${STAGES.map(s => `<a href="#/docket?stage=${s.id}"><b style="color:${STAGE_COLOR[s.id]}">${stageN(s.id)}</b> ${esc(s.label)}</a>`).join('')}</div>
    </div>
  </div></section>

  <div class="wrap fp-nl">
    <div><h2>A weekly email, starting January 2027</h2><p class="fp-note">One message a week: what changed, and what's coming in your county. Sign-up opens in January.</p></div>
  </div>`;

  const map = mountMap(main.querySelector('#fpMap'), { mode: 'front', layers: ['projects', 'lines'], onCounty: name => setCounty(county === name ? 'All' : name) });
  if (county !== 'All') map.select(county);
  const sel = main.querySelector('#fpCounty');
  function setCounty(name) {
    county = name; sel.value = name; store.set('fpCounty', name);
    map.select(name === 'All' ? null : name);
    drawComing(); fitNews();
  }
  sel.addEventListener('change', () => setCounty(sel.value));

  function drawComing() {
    const all = D.upcoming.filter(e => county === 'All' || e.county === county || e.county === 'Statewide');
    const list = county === 'All' ? all.slice(0, 6) : all;
    let html = '', mo = -1, lastDay = '';
    list.forEach(e => {
      const d = toDate(e.date), m = d.getFullYear() * 12 + d.getMonth(), n = D.daysTo(e.date);
      if (m !== mo) { html += `<div class="fp-mo">${MONTHS[d.getMonth()]} ${d.getFullYear()}</div>`; mo = m; }
      const same = e.date === lastDay; lastDay = e.date;
      const where = [timeRange(e), e.venue, e.county && e.county !== 'Statewide' ? e.county + ' County' : 'Statewide'].filter(Boolean).join(' · ');
      html += `<a class="fp-ev${n <= 2 ? ' soon' : ''}" href="#/calendar?e=${encodeURIComponent(e.id)}"><div class="d">${same ? '' : `${e.approx ? '~' : ''}${d.getDate()}<small>${n === 0 ? 'Today' : n === 1 ? 'Tomorrow' : n < 14 ? 'in ' + n + ' days' : DOW[d.getDay()]}</small>`}</div>
        <div><div class="t"><span class="fp-tag">${esc(TYPE[e.type] || e.type)}</span>${esc(e.title)}${e.flag ? ' <span title="Not fully confirmed">⚠</span>' : ''}</div><div class="w">${esc(where)}</div></div></a>`;
    });
    const c = county === 'All' ? null : D.counties.find(x => x.name === county);
    if (c) html += c.standing.map(s => `<div class="fp-std"><b>${esc(s.body)}</b>: ${esc(s.rule)}. ${esc(s.where)}</div>`).join('') + `<p class="fp-note"><a href="#/county/${esc(c.slug)}">${esc(county)} County sheet →</a></p>`;
    if (list.length < all.length) html += `<p class="fp-note"><a href="#/calendar">${all.length - list.length} more dates in the calendar →</a> Pick a county to see everything near you.</p>`;
    if (!list.length && !(c && c.standing.length)) html = '<p class="fp-note">Nothing dated yet for this county.</p>';
    main.querySelector('#fpComing').innerHTML = html;
  }

  // On a laptop the news list runs until it ends level with "Coming up"; on a phone it shows 8.
  const newsEl = main.querySelector('#fpNews');
  function fitNews() {
    if (!newsEl.isConnected) return;
    const items = [...newsEl.children];
    items.forEach((it, i) => { it.hidden = i >= 8; });
    if (innerWidth <= 860) return;
    const target = main.querySelector('#fpComing').getBoundingClientRect().bottom;
    for (let i = 8; i < items.length; i++) {
      const before = target - newsEl.getBoundingClientRect().bottom;
      items[i].hidden = false;
      const over = newsEl.getBoundingClientRect().bottom - target;
      if (over > 4) { if (over > before) items[i].hidden = true; break; }
    }
  }

  // Listen buttons play the Read's audio in place.
  let audio = null, playing = null;
  main.addEventListener('click', ev => {
    const b = ev.target.closest('.fp-play'); if (!b) return;
    if (playing === b) { audio.pause(); b.firstChild.textContent = '▶'; playing = null; return; }
    if (audio) { audio.pause(); if (playing) playing.firstChild.textContent = '▶'; }
    audio = new Audio(b.dataset.audio); audio.play().catch(() => { location.hash = '#/news'; });
    audio.addEventListener('ended', () => { b.firstChild.textContent = '▶'; playing = null; });
    b.firstChild.textContent = '❚❚'; playing = b;
  });

  drawComing(); fitNews();
  const ro = new ResizeObserver(() => fitNews());
  ro.observe(main.querySelector('.fp-rail'));
  document.fonts?.ready.then(fitNews);
  window.addEventListener('hashchange', () => { ro.disconnect(); if (audio) audio.pause(); }, { once: true });
  return 'West Virginia AI Hub';
}

function fmtShort(iso) { const d = new Date(iso); return isNaN(d) ? '' : MON[d.getMonth()] + ' ' + d.getDate(); }
