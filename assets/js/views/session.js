// The legislative session play-by-play: /session/2027. Think election night: a scoreboard of every
// tracked bill, then one running log, newest first, that scrolls back to the first gavel.
// Data: data/session-<year>.json, written by the session desk task (docs/session-mode-2027.md).
import { D } from '../data.js';
import { esc, fmtDate, fmt12, safeUrl, hostOf, today, daysBetween, toDate, DAYS } from '../lib.js';

export const SESSION_YEAR = '2027';

// Where a bill stands. The bar fills up to its stage; `out` (died or vetoed) stops it there.
const STAGES = [['introduced', 'Introduced'], ['committee', 'In committee'], ['passed-origin', 'Passed first chamber'],
  ['passed-both', 'Passed both'], ['governor', 'On the governor\'s desk'], ['law', 'Law']];
const STAGE_IX = Object.fromEntries(STAGES.map(([k], i) => [k, i]));
export const KINDS = {
  'week-ahead': 'Week ahead', introduced: 'Introduced', referred: 'Referred', hearing: 'Public hearing', 'committee-vote': 'Committee vote',
  reading: 'Reading', amended: 'Amended', 'floor-vote': 'Floor vote', 'to-governor': 'To the governor', signed: 'Signed',
  vetoed: 'Vetoed', 'became-law': 'Became law', died: 'Died', note: 'Note',
};
const KIND_TONE = { 'floor-vote': 'signal', signed: 'ok', 'became-law': 'ok', vetoed: 'alarm', died: 'alarm', 'committee-vote': 'cyan', 'week-ahead': 'legal', note: 'legal' };

const dayOf = (s, d) => daysBetween(s.opens, d) + 1;  // the session counts calendar days; day 1 is the day it convenes
function dayLabel(s, d) {
  const n = dayOf(s, d);
  if (n < 1) return 'Before the session';
  if (d > s.sine_die) return 'After adjournment';
  return `Day ${n} of ${s.days}`;
}
const longDate = d => `${DAYS[toDate(d).getDay()]}, ${fmtDate(d, { year: false, short: true })}`;
function timeOf(x) {
  if (!x.at.includes('T')) return '<span class="sp-time dim" title="The Legislature\'s record gives the date but not the time">During the day</span>';
  const t = fmt12(x.at.slice(11, 16));
  return `<span class="sp-time">${t.t} ${t.ap}</span>`;
}
const srcOf = x => `<a class="src" href="${esc(safeUrl(x.src))}" target="_blank" rel="noopener">${esc(x.src_label || hostOf(x.src))} ↗</a>`;

function bar(b) {
  const at = STAGE_IX[b.stage] ?? 0;
  const steps = STAGES.map(([k, label], i) => `<li class="${i < at ? 'done' : i === at ? 'now' : ''}" title="${esc(label)}"><span>${esc(label)}</span></li>`).join('');
  const end = b.out ? `<span class="stamp t-alarm">${esc(b.out === 'vetoed' ? 'Vetoed' : 'Died')}</span>` : b.stage === 'law' ? '<span class="stamp t-ok">Law</span>' : '';
  return `<ol class="sp-bar${b.out ? ' out' : ''}" aria-label="${esc(STAGES[at][1])}${b.out ? ', then ' + esc(b.out) : ''}">${steps}</ol>${end}`;
}

export function session(main, year, q = new URLSearchParams()) {
  const s = D.session[year];
  if (!s || s.missing) return null;  // unknown year: the router shows the 404 page
  const T = today();
  const bills = s.bills || [];
  const byBill = Object.fromEntries(bills.map(b => [b.id, b]));
  const log = (s.log || []).slice();
  const byId = Object.fromEntries(log.map(x => [x.id, x]));
  const filter = byBill[q.get('bill')] ? q.get('bill') : '';
  const shown = log.filter(x => !filter || x.bill === filter || (x.bills || []).includes(filter));
  // Newest day first. Within a day, timed entries newest first, then the ones the record gives no time for.
  const key = x => x.at.slice(0, 10) + (x.at.includes('T') ? 'T' + x.at.slice(11, 16) : 'T00:00');
  shown.sort((a, b) => key(a) < key(b) ? 1 : key(a) > key(b) ? -1 : 0);
  const latest = Object.fromEntries(bills.map(b => [b.id, log.filter(x => x.bill === b.id && x.kind !== 'note').sort((a, c) => key(a) < key(c) ? 1 : -1)[0]]));

  // Where we are in the session.
  const n = dayOf(s, T);
  const where = n < 1 ? `Convenes ${longDate(s.opens)}, ${n === 0 ? 'tomorrow' : `in ${1 - n} days`}`
    : T <= s.sine_die ? `Day ${n} of ${s.days} · adjourns ${longDate(s.sine_die)}` : `Adjourned ${longDate(s.sine_die)} · bills still with the governor are tracked until they're signed, vetoed or become law`;
  const live = n >= 1 && T <= s.sine_die;

  // Scoreboard: bills with the latest movement first.
  const order = bills.slice().sort((a, b) => {
    const x = latest[a.id], y = latest[b.id];
    return !x !== !y ? (x ? -1 : 1) : x && y && key(x) !== key(y) ? (key(x) < key(y) ? 1 : -1) : a.num.localeCompare(b.num, undefined, { numeric: true });
  });
  const board = order.length ? `<div class="sp-board">${order.map(b => {
    const l = latest[b.id];
    const today_ = l && l.at.slice(0, 10) === T;
    return `<div class="sp-row${today_ ? ' hot' : ''}${filter === b.id ? ' on' : ''}" id="bill-${esc(b.id)}">
      <div class="sp-bill"><a href="/session/${esc(year)}?bill=${esc(b.id)}" class="sp-num">${esc(b.num)}</a> <span class="sp-title">${esc(b.title)}</span>
        ${b.about ? `<div class="sp-about dim">${esc(b.about)}</div>` : ''}</div>
      <div class="sp-prog">${bar(b)}</div>
      <div class="sp-last">${l ? `<span class="kicker">${esc(fmtDate(l.at.slice(0, 10), { year: false }))}</span> ${esc(l.t)}` : '<span class="dim">No movement logged yet.</span>'}
        ${b.docket ? ` <a class="src" href="/cases#dk-${esc(b.docket)}">Case card</a>` : ''}</div>
    </div>`;
  }).join('')}</div>` : `<p class="dim">No bills on the board yet. When a bill that touches data centers, HB 2014, local control, large-load power rules, water use by large industrial users, or data center tax breaks is filed, it shows up here.</p>`;

  // The log, grouped by day.
  const days = [];
  for (const x of shown) {
    const d = x.at.slice(0, 10);
    if (!days.length || days[days.length - 1].d !== d) days.push({ d, items: [] });
    days[days.length - 1].items.push(x);
  }
  const entry = x => {
    const b = byBill[x.bill];
    const fixes = x.corrects && byId[x.corrects];
    const tone = KIND_TONE[x.kind] || 'dim';
    if (x.kind === 'week-ahead') return `<li class="sp-e sp-week" id="${esc(x.id)}">
      <div class="sp-meta"><span class="kicker" style="color:var(--legal)">Week ahead</span> <a class="sp-link" href="#${esc(x.id)}" aria-label="Link to this entry">#</a></div>
      <p class="sp-t">${esc(x.t)}</p>${x.list?.length ? `<ul class="sp-list">${x.list.map(i => `<li>${esc(i)}</li>`).join('')}</ul>` : ''}
      <div class="srcs">${srcOf(x)}</div></li>`;
    return `<li class="sp-e" id="${esc(x.id)}">
      <div class="sp-meta">${timeOf(x)}${x.chamber ? `<span class="sp-ch">${esc(x.chamber)}</span>` : ''}<span class="sp-kind" style="color:var(--${tone})">${esc(KINDS[x.kind] || x.kind)}</span>
        ${b ? `<a class="sp-num" href="/session/${esc(year)}?bill=${esc(b.id)}">${esc(b.num)}</a>` : ''}<a class="sp-link" href="#${esc(x.id)}" aria-label="Link to this entry">#</a></div>
      <p class="sp-t">${fixes ? `<b>Correction</b> to the <a href="#${esc(fixes.id)}">${esc(fmtDate(fixes.at.slice(0, 10), { year: false }))} entry</a>: ` : ''}${esc(x.t)}${x.tally ? ` <span class="sp-tally">${esc(x.tally)}</span>` : ''}</p>
      <div class="srcs">${srcOf(x)}</div></li>`;
  };
  const logHtml = days.length ? days.map(g => `<section class="sp-day" id="day-${esc(g.d)}">
      <h3 class="sp-dh"><span>${esc(dayLabel(s, g.d))}</span> <span class="dim">${esc(longDate(g.d))}</span></h3>
      <ol class="sp-log">${g.items.map(entry).join('')}</ol></section>`).join('')
    : `<p class="dim">${filter ? 'Nothing logged for this bill yet.' : `The play-by-play starts when the session convenes on ${esc(longDate(s.opens))}. The first Week ahead preview posts the Monday before.`}</p>`;
  const jump = days.length > 1 ? `<label class="sp-jump">Jump to <select id="spJump" aria-label="Jump to a day">${days.map(g => `<option value="day-${esc(g.d)}">${esc(dayLabel(s, g.d))} · ${esc(fmtDate(g.d, { year: false }))}</option>`).join('')}</select></label>
      <a class="src" href="#day-${esc(days[days.length - 1].d)}">Back to the beginning ↓</a>` : '';
  const billPick = bills.length ? `<label class="sp-jump">Follow one bill <select id="spBill" aria-label="Show one bill only"><option value="">All bills</option>${bills.map(b => `<option value="${esc(b.id)}"${filter === b.id ? ' selected' : ''}>${esc(b.num)}: ${esc(b.title)}</option>`).join('')}</select></label>` : '';

  main.innerHTML = `<div class="wrap">
    <header style="padding-top:28px">
      <div class="kicker">Legislature · ${esc(s.session)}${live ? ' · <b>In session</b>' : ''}</div>
      <h1 class="page-h">Session <em>play-by-play</em></h1>
      <p class="lede">Every move on the bills that touch West Virginia's data centers and the power they use, as it happens: filings, committee votes, floor votes with the tally, and what the governor does. Newest first, all the way back to the first gavel. Each line links to the Legislature's own record or the report it came from.</p>
      <p class="kicker sp-where">${esc(where)}</p>
    </header>
    <section class="sec">
      <div class="sec-h">The board <span class="act dim">${bills.length} ${bills.length === 1 ? 'bill' : 'bills'} tracked</span></div>
      ${board}
    </section>
    <section class="sec">
      <div class="sec-h">Play-by-play${filter ? ` <span class="act">${esc(byBill[filter].num)} only · <a class="src" href="/session/${esc(year)}">show all</a></span>` : ''}</div>
      <div class="sp-tools">${billPick}${jump}<a class="src" href="/feeds/session/${esc(year)}.xml">RSS feed</a></div>
      ${logHtml}
    </section>
    <section class="sec dim" style="font-size:13.5px">
      <p>How this works: a scheduled desk run reads the Legislature's bill status pages, committee agendas and journals each morning during the session (and on the last week's evenings), and every entry is checked before it's published. Times are the ones the Legislature records; when its record gives only a date, the entry says "During the day." Nothing here is changed after it's published: a mistake gets a correction entry that links to the original. <a class="src" href="/receipts">How we check</a></p>
    </section>
  </div>`;
  main.querySelector('#spJump')?.addEventListener('change', e => { const t = document.getElementById(e.target.value); if (t) { history.replaceState(null, '', '#' + e.target.value); t.scrollIntoView({ block: 'start' }); } });
  main.querySelector('#spBill')?.addEventListener('change', e => { history.pushState(null, '', `/session/${year}` + (e.target.value ? '?bill=' + e.target.value : '')); dispatchEvent(new PopStateEvent('popstate')); });
  return `Legislature ${year}: session play-by-play`;
}
