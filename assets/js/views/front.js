// Front page: map, The Road So Far (newest series episode) and news on the left, Rook's three latest Reads and "Coming up" in the right rail,
// then projects by status and where each case stands. Design: /design (Dec 2026 mockup, version 20).
import { D, updatedLine } from '../data.js';
import { esc, safeUrl, toDate, DAYS, MONTHS, MON, DOW, STAGES, STATUS, STATUS_ORDER, statusColor, store, timeRange, isBitcoin } from '../lib.js';
import { mountMap } from '../map.js';
import { stories } from './news.js';
import { notifyHTML, wireNotify } from './notify.js';
import { readsRail, wireListen } from './reads.js';
import { roadRail } from './series.js';

// Short labels for the date tags in "Coming up".
const TYPE = { hearing: 'Hearing', psc: 'PSC', court: 'Court', legislature: 'Legislature', protest: 'Rally', community: 'Town hall', government: 'Government', developer: 'Developer', money: 'Money' };
const STAGE_COLOR = { prefiling: 'var(--fg-3)', open: 'var(--cyan)', briefing: 'var(--legal)', awaiting: 'var(--signal)', closed: 'var(--fg-2)' };

export function front(main) {
  const T = D.today, td = toDate(T);
  const counties = [...new Set(D.counties.map(c => c.name))].sort();
  let county = store.get('fpCounty') || 'All';
  if (county !== 'All' && !counties.includes(county)) county = 'All';
  const operating = D.projects.filter(p => p.status === 'operating');
  const used = STATUS_ORDER.filter(k => D.projects.some(p => p.status === k && !isBitcoin(p)));
  const allStories = stories();
  const stageN = id => D.docket.filter(k => k.stage === id).length;
  const stageTot = STAGES.reduce((a, s) => a + stageN(s.id), 0) || 1;

  // Date line and masthead live in the site header on the front page (broadsheet layout).
  document.getElementById('hdrDate').textContent = `${DAYS[td.getDay()]}, ${MONTHS[td.getMonth()]} ${td.getDate()}, ${td.getFullYear()} · Data updated ${updatedLine()}`;
  document.getElementById('hdrMast').innerHTML = `
    <div class="fp-mast">
      <h1>West Virginia's <span class="ai">AI</span> Hub</h1>
      <p>The tech and power buildout in the Mountain State - with receipts.</p>
    </div>`;

  main.innerHTML = `
  <div class="wrap fp">
    <section class="fp-lead">
      <div class="fp-colL">
        <div class="fp-blk fp-b-map">
          <div class="fp-sh"><h2 class="quiet">${D.projects.length} projects (${operating.length} already operating), ${D.lines.length} power lines</h2><a href="/projects">All projects →</a></div>
          <div id="fpMap"></div>
          <div class="fp-legend">${used.map(k => `<span><i class="lg lg-${k}" style="--c:${statusColor(k)}"></i>${esc(STATUS[k].label)} · ${D.projects.filter(p => p.status === k && !isBitcoin(p)).length}</span>`).join('')}
            <span><i class="lg lg-line"></i>Proposed power line</span>
            ${D.projects.some(isBitcoin) ? `<span><b class="btc">₿</b> Bitcoin mine · ${D.projects.filter(isBitcoin).length}</span>` : ''}</div>
          <p class="fp-note">Markers are approximate (town or road level). MARL is drawn as a simplified corridor; the faint Valley Link lines are every potential route its developer has published (none chosen yet). Click a county to see its dates.</p>
        </div>
        ${roadRail()}
        <div class="fp-blk fp-b-news">
          <div class="fp-sh"><h2>In the news</h2><a href="/news">All ${allStories.length} stories →</a></div>
          <div id="fpNews">${allStories.slice(0, 30).map(s => `<div class="fp-story"><a href="${esc(safeUrl(s.lead.url))}" target="_blank" rel="noopener">${esc(s.lead.title)}</a>
            <div class="m">${esc(s.lead.source)}${s.also.length ? ` + ${s.also.length} more outlet${s.also.length > 1 ? 's' : ''}` : ''} · ${esc(fmtShort(s.latest))}</div></div>`).join('')}</div>
        </div>
      </div>

      <aside class="fp-rail" aria-label="Rook's Read and coming up">
        ${readsRail()}
        <div class="fp-blk fp-b-coming">
          <div class="fp-sh"><h2>Coming up</h2><a href="/calendar">Full calendar →</a></div>
          <div class="fp-ctl"><label for="fpCounty">Show</label><select id="fpCounty"><option value="All">Everything</option>${counties.map(c => `<option${c === county ? ' selected' : ''}>${esc(c)}</option>`).join('')}</select></div>
          <div id="fpComing"></div>
          <p class="fp-note">⚠ marks what we couldn't confirm. <a href="/receipts">How we check →</a></p>
        </div>
      </aside>
    </section>
  </div>

  <section class="fp-band"><div class="wrap fp-glance">
    <div>
      <div class="fp-sh"><h2>Projects by status</h2><a href="/projects">Projects →</a></div>
      <div class="fp-counts">${STATUS_ORDER.map(k => [k, D.projects.filter(p => p.status === k).length]).filter(x => x[1]).map(([k, n]) => `<a href="/projects"><b style="color:${statusColor(k)}">${n}</b><span>${esc(STATUS[k].label)}</span></a>`).join('')}</div>
      <p class="fp-note">Under HB 2014, state-certified sites skip county zoning. ${D.certified.length} projects have been certified.</p>
    </div>
    <div>
      <div class="fp-sh"><h2>Where each case stands</h2><a href="/cases">Cases →</a></div>
      <div class="fp-stack" role="img" aria-label="${STAGES.map(s => stageN(s.id) + ' ' + s.label).join(', ')}">${STAGES.map(s => `<i style="width:${stageN(s.id) / stageTot * 100}%;background:${STAGE_COLOR[s.id]}"></i>`).join('')}</div>
      <div class="fp-keys">${STAGES.map(s => `<a href="/cases?stage=${s.id}"><b style="color:${STAGE_COLOR[s.id]}">${stageN(s.id)}</b> ${esc(s.label)}</a>`).join('')}</div>
    </div>
  </div></section>

  ${notifyHTML()}`;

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
    const all = D.upcoming.filter(e => county === 'All' || D.inCounty(e, county) || e.county === 'Statewide');
    const list = county === 'All' ? all.slice(0, 6) : all;
    let html = '', mo = -1, lastDay = '';
    list.forEach(e => {
      const d = toDate(e.date), m = d.getFullYear() * 12 + d.getMonth(), n = D.daysTo(e.date);
      if (m !== mo) { html += `<div class="fp-mo">${MONTHS[d.getMonth()]} ${d.getFullYear()}</div>`; mo = m; }
      const same = e.date === lastDay; lastDay = e.date;
      const where = [timeRange(e), e.venue, e.county && e.county !== 'Statewide' ? D.countyLabel(e, (e.alsoCounties || []).length ? ' counties' : ' County') : 'Statewide'].filter(Boolean).join(' · ');
      // An estimated date shows only what its source gives: "~29" when the label names a day, the month alone ("Jan") when it doesn't.
      const big = e.approx ? (/^~?[A-Z][a-z]{2} \d{1,2}$/.test(e.label || '') ? '~' + d.getDate() : MON[d.getMonth()]) : d.getDate();
      const small = e.approx ? 'approx.' : n === 0 ? 'Today' : n === 1 ? 'Tomorrow' : n < 14 ? 'in ' + n + ' days' : DOW[d.getDay()];
      html += `<a class="fp-ev${n <= 2 ? ' soon' : ''}" href="/calendar?e=${encodeURIComponent(e.id)}"><div class="d">${same ? '' : `${big}<small>${small}</small>`}</div>
        <div><div class="t"><span class="fp-tag">${esc(TYPE[e.type] || e.type)}</span>${esc(e.title)}${e.flag ? ' <span title="Not fully confirmed">⚠</span>' : ''}</div><div class="w">${esc(where)}</div></div></a>`;
    });
    const c = county === 'All' ? null : D.counties.find(x => x.name === county);
    if (c) html += c.standing.map(s => `<div class="fp-std"><b>${esc(s.body)}</b>: ${esc(s.rule.replace(/\.$/, ''))}. ${esc(s.where)}</div>`).join('') + `<p class="fp-note"><a href="/counties/${esc(c.slug)}">${esc(county)} County sheet →</a></p>`;
    if (list.length < all.length) html += `<p class="fp-note"><a href="/calendar">${all.length - list.length} more dates in the calendar →</a> Pick a county to see everything near you.</p>`;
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

  const stopListen = wireListen(main);

  drawComing(); fitNews(); wireNotify(main);
  const ro = new ResizeObserver(() => fitNews());
  ro.observe(main.querySelector('.fp-rail'));
  document.fonts?.ready.then(fitNews);
  window.addEventListener('routechange', () => { ro.disconnect(); stopListen(); }, { once: true });
  return 'West Virginia AI Hub';
}

function fmtShort(iso) { const d = new Date(iso); return isNaN(d) ? '' : MON[d.getMonth()] + ' ' + d.getDate(); }
