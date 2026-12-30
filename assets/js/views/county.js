import { D } from '../data.js';
import { esc, plainText, fmtDate, timeRange, plural, srcLink, vfy, toDate, ymd } from '../lib.js';
import { mountMap } from '../map.js';
import { statusStamp, followBox } from '../parts.js';

export function counties(main) {
  main.innerHTML = `<div class="wrap">
    <header style="padding-top:28px">
      <div class="kicker">Counties · printable field sheets</div>
      <h1 class="page-h">Pick your <em>county</em></h1>
      <p class="lede">Each sheet fits on one printed page: the projects, the standing meetings with times and addresses, upcoming dates, what to watch for, and a QR code back to the live case files. Bring it to the commission meeting.</p>
    </header>
    <section class="sec cty-lead">
      <div id="ctyMap"></div>
      <div class="cty-grid" aria-label="County sheets, A to Z">${D.counties.map(c => `<a class="cty" href="/counties/${c.slug}" data-county="${esc(c.name)}"><h3>${esc(c.name)}</h3><span class="n">${[c.projects.length && plural(c.projects.length, 'project'), c.lines.length && plural(c.lines.length, 'line'), c.standing.length && plural(c.standing.length, 'meeting')].filter(Boolean).join(' · ') || 'dates on the calendar'}</span></a>`).join('')}</div>
    </section>
  </div>`;
  const map = mountMap(main.querySelector('#ctyMap'), { mode: 'counties', layers: ['projects', 'names'], label: 'Counties with tracked projects, lines, meetings, or dates' });
  // Pointing at (or tabbing to) a county button lights that county up on the map.
  const grid = main.querySelector('.cty-grid');
  const light = ev => { const b = ev.target.closest('.cty'); map.select(b ? b.dataset.county : null); };
  grid.addEventListener('mouseover', light);
  grid.addEventListener('focusin', light);
  grid.addEventListener('mouseleave', () => map.select(null));
  grid.addEventListener('focusout', ev => { if (!grid.contains(ev.relatedTarget)) map.select(null); });
  return 'Counties';
}

export function county(main, slugName) {
  const c = D.countyBySlug[slugName];
  if (!c) return null;
  const projs = c.projects.map(id => D.byId[id]);
  const lines = c.lines.map(id => D.lineById[id]);
  const certified = projs.filter(p => D.certified.includes(p));
  const end = toDate(D.today); end.setDate(end.getDate() + 75);
  const upcoming = D.upcoming.filter(e => D.inCounty(e, c.name) && e.date <= ymd(end));
  const tbd = D.events.filter(e => e.tbd && D.inCounty(e, c.name));
  // One line per pending item: a project's own "next" step wins over the docket card and the TBD calendar entry for the same thing.
  const hasNext = new Set(projs.filter(p => p.timeline.some(t => t.next)).map(p => p.id));
  const watch = [
    ...projs.flatMap(p => p.timeline.filter(t => t.next).map(t => ({ t: `${p.short}: ${t.t}`, d: t.d, verify: t.verify }))),
    ...D.docket.filter(k => k.next && k.projects.some(id => (c.projects.includes(id) && !hasNext.has(id)) || c.lines.includes(id))).map(k => ({ t: `${k.next.t}: ${k.title}`, d: k.next.d, verify: k.next.verify ? k.verify : null })),
    ...tbd.filter(e => !hasNext.has(e.project)).map(e => ({ t: e.title, d: '', verify: e.flag })),
  ].filter((w, i, a) => a.findIndex(x => x.t === w.t) === i);
  const ids = new Set([...c.projects, ...c.lines]);
  const who = D.people.filter(x => x.projects.some(id => ids.has(id)) && x.group !== 'State Government').slice(0, 10);
  const url = `wvaihub.com/counties/${c.slug}`;

  main.innerHTML = `<div class="wrap">
    <div class="crumb"><a href="/counties">Counties</a> / ${esc(c.name)}</div>
    <div class="sheet-tools no-print">
      <button type="button" class="btn pri" id="printBtn">⎙ Print this sheet</button>
      <a class="btn" href="#follow">+ Follow this county</a>
      <span class="dim" style="font-size:13px">Prints on one letter-size page in the light newsprint style.</span>
    </div>
    <div class="print-hint no-print" id="printHint" role="status" hidden>
      <p id="printHintGsa" hidden><b>This is the Google app's built-in viewer, and it cannot print.</b> Look for a menu or Share button with an Open in Safari option, or tap Copy link below and paste the link into Safari. Then tap Share, then Print.</p>
      <p id="printHintGeneric"><b>Nothing opened?</b> Some phone browsers do not support printing from a web page. <b>iPhone:</b> open this page in Safari, tap Share, then Print (or Save to Files as a PDF). <b>Android:</b> open it in Chrome, tap the ⋮ menu, then Share, then Print. Opened it from Facebook, Instagram, or an email? Copy the link and open it in your browser.</p>
      <button type="button" class="btn" id="copyLinkBtn">Copy link</button>
    </div>
    <article class="sheet sh">
      <div class="sh-top">
        <div><div class="kicker">WV AI Hub · County field sheet</div><h1 class="sh-title">${esc(c.name)} <em>County</em></h1></div>
        <div><div class="qr"><img src="assets/qr/${c.slug}.svg" alt="QR code linking to ${esc(url)}" onerror="this.parentNode.style.display='none'"></div><div class="qr-cap">${esc(url)}</div></div>
      </div>
      <div class="sh-strip"><span>Printed ${esc(fmtDate(D.today))}</span><span>Data checked ${esc(fmtDate(D.meta.updated))}</span>${projs.length ? `<span>${plural(projs.length, 'project')}</span>` : ''}${certified.length ? `<span>${certified.length} state-certified</span><span>County zoning preempted (HB 2014)</span>` : ''}${lines.length ? `<span>${lines.map(l => esc(l.short)).join(' · ')}</span>` : ''}</div>
      <div class="sh-cols">
        <div>
          ${projs.length ? `<h3 style="margin-top:20px">Projects in the county</h3>${projs.map(p => `<div class="sh-proj">
            <h4><a href="/projects/${p.id}">${esc(p.name)}</a> ${statusStamp(p)}</h4>
            <p><b>${esc(p.developer.split('.')[0])}.</b> ${esc(p.place)}. ${vfy(p.verify)}</p>
            ${p.facts.slice(0, 2).map(f => `<p><b>${esc(f.k)}:</b> ${esc(f.v)} ${vfy(f.verify)}</p>`).join('')}
            <p><b>Latest (${esc(p.latest.d)}):</b> ${esc(p.latest.t)}</p></div>`).join('')}` : ''}
          ${lines.length ? `<h3 style="margin-top:20px">Transmission lines</h3>${lines.map(l => `<div class="sh-proj"><h4>${esc(l.name)}</h4><p>${esc(l.note)}</p></div>`).join('')}` : ''}
          ${!projs.length && !lines.length ? `<h3 style="margin-top:20px">On the record</h3><div class="cty-quiet"><p>No projects on file here yet. We're watching this county. Know something? <a href="/contact">Tell us</a><span class="print-only"> at wvaihub.com/contact</span>.</p><p class="dim">We protect our sources. We will not reveal who sent a tip, and name and email are optional.</p></div>` : ''}
          ${who.length ? `<h3 style="margin-top:6px">Who to know</h3><p style="font-size:13px;line-height:1.55">${who.map(x => `<b>${esc(x.name)}</b> <span class="dim">${esc(plainText(x.role).replace(/\s*\.$/, ''))}</span>`).join(' · ')}</p>` : ''}
        </div>
        <div>
          <div class="sh-box" style="margin-top:20px">
            <h5>Where to show up</h5>
            ${c.standing.length ? c.standing.map(s => `<div class="sh-meet"><div class="sh-big">${esc(s.body)}</div><p style="margin-top:4px"><b>${esc(s.rule)}</b><br>${esc(s.where)}${s.next ? `<br>Next posted: ${esc(s.next)}` : ''} ${vfy(s.verify)}</p></div>`).join('') : '<p>No standing meeting tracked for this county. Check the county commission\'s website.</p>'}
          </div>
          <div class="sh-box">
            <h5>Upcoming dates</h5>
            ${upcoming.length ? `<ul>${upcoming.map(e => `<li><b>${esc(e.approx && e.label ? e.label : fmtDate(e.date, { year: false }))}${e.start ? ', ' + esc(timeRange(e)) : ''}</b>: ${esc(e.title)}${e.venue ? '. ' + esc(e.venue) : ''} ${vfy(e.flag)}</li>`).join('')}</ul>` : '<p>No dated events in the next 75 days.</p>'}
          </div>
          ${watch.length ? `<div class="sh-box"><h5>Watch for</h5><ul>${watch.map(w => `<li>${esc(w.t)}${w.d ? ` (${esc(fmtDate(w.d))})` : ''} ${vfy(w.verify)}</li>`).join('')}</ul></div>` : ''}
          <div class="sh-box dash"><h5>Know the law</h5><p><b>HB 2014 (2025)</b> lets certified data centers skip county zoning. It sends the host county 30% of the growth in their regular property tax; half goes to a state income tax fund. <b>HB 4983 (2026)</b> keeps certification petitions confidential.</p></div>
          <p class="mono" style="font-size:10.5px;line-height:1.5">Every line on this sheet is sourced at wvaihub.com/receipts. Items marked ⚠ VERIFY could not be confirmed against their source.</p>
        </div>
      </div>
      <div class="sh-foot"><span>WV AI Hub · Montani Semper Liberi</span><span>Curated by MØNTAN1.com</span></div>
    </article>
    ${govSection(c)}
    <section class="sec no-print cty-follow">${followBox('counties', c.slug, c.name + ' County')}<div id="ctyLoc"></div></section>
  </div>`;
  // window.print() does nothing in some phone browsers (in-app browsers, some iPhone browsers) and gives no error.
  // The browser fires "beforeprint" when a print dialog really opens, so if it does not fire, say what to do instead.
  // The Google app on iPhone puts "GSA/" in its user agent and never prints, so it gets its own message right away.
  const printHint = main.querySelector('#printHint');
  const inGoogleApp = /\bGSA\//.test(navigator.userAgent);
  main.querySelector('#printHintGsa').hidden = !inGoogleApp;
  main.querySelector('#printHintGeneric').hidden = inGoogleApp;
  let printTimer;
  main.querySelector('#printBtn').addEventListener('click', () => {
    let opened = false;
    const mark = () => { opened = true; printHint.hidden = true; };
    window.addEventListener('beforeprint', mark, { once: true });
    printHint.hidden = true;
    window.print();
    clearTimeout(printTimer);
    printTimer = setTimeout(() => { window.removeEventListener('beforeprint', mark); if (!opened) printHint.hidden = false; }, inGoogleApp ? 0 : 900);
  });
  main.querySelector('#copyLinkBtn').addEventListener('click', async ev => {
    const btn = ev.currentTarget, link = location.origin + '/counties/' + c.slug;
    try { await navigator.clipboard.writeText(link); btn.textContent = 'Link copied'; }
    catch (e) { window.prompt('Copy this link:', link); }
  });
  mountMap(main.querySelector('#ctyLoc'), { mode: 'counties', county: c.name, layers: ['projects', 'lines'], label: `${c.name} County on the map` });
  return c.name + ' County';
}

// "County government": when the commission meets, how to watch, agendas, and the latest meeting in brief with
// time codes into the county's own video (data/meetings.json). Screen only; the printed sheet stays one page.
const tc = sec => { const h = Math.floor(sec / 3600), m = Math.floor(sec % 3600 / 60), x = String(sec % 60).padStart(2, '0'); return h ? `${h}:${String(m).padStart(2, '0')}:${x}` : `${m}:${x}`; };
const play = (m, t) => `<a class="mt-tc" href="https://www.youtube.com/watch?v=${encodeURIComponent(m.video)}&t=${Number(t) || 0}s" target="_blank" rel="noopener" title="Play from ${tc(t)}">▶ ${tc(t)}</a>`;
const items = (m, list, key = 'text') => `<ul class="mt-list">${list.map(x => `<li>${play(m, x.t)} ${esc(x[key])}</li>`).join('')}</ul>`;

// Where the commission's video lives decides the button label.
const watchLabel = u => /youtube\.com|youtu\.be/.test(u) ? 'Watch on YouTube' : /facebook\.com/.test(u) ? 'Watch on Facebook' : 'Watch meeting video';
// The commission's own accounts, as the county lists them (site, social, live page, minutes).
const LINK_NAMES = [['site', 'County website'], ['youtube', 'YouTube'], ['facebook', 'Facebook'], ['x', 'X'], ['instagram', 'Instagram'], ['linkedin', 'LinkedIn'], ['live', 'Live meeting page'], ['minutes', 'Minutes']];
const officialLinks = l => l ? `<p class="mt-links"><b>Official links:</b> ${LINK_NAMES.filter(([k]) => l[k]).map(([k, n]) => `<a href="${esc(l[k])}" target="_blank" rel="noopener">${n}</a>`).join(' · ')}</p>` : '';

function govSection(c) {
  const bodies = c.standing.filter(s => /commission/i.test(s.body));
  if (!bodies.length) return '';
  const meets = (D.meetings || []).filter(m => m.county === c.name);
  const [m, ...older] = meets;
  const body = bodies[0];
  const len = m && m.end ? Math.round((m.end - (m.start || 0)) / 60) : 0;
  return `<section class="sec no-print mt" id="government" aria-label="County government">
    <div class="sec-h">County government</div>
    ${bodies.map(s => `<div class="mt-when"><h3>${esc(s.body)}</h3>
      <p><b>${esc(s.rule)}</b> · ${esc(s.where)}</p>
      <p class="mt-acts">${s.video ? `<a class="btn" href="${esc(s.video)}" target="_blank" rel="noopener">▶ ${watchLabel(s.video)}</a>` : ''}<a class="btn" href="${esc(s.url)}" target="_blank" rel="noopener">Agendas</a></p>
      ${s.watch_note ? `<p class="mt-note">${esc(s.watch_note)}</p>` : ''}
      ${s.verify ? `<p class="mt-note">${vfy(s.verify)} ${esc(s.verify)}</p>` : ''}
      ${officialLinks(s.links)}</div>`).join('')}
    ${m ? `<div class="mt-latest">
      <p class="mt-lede">Can't make a weekday-morning meeting? Here's the latest one in brief. Every ▶ link plays the county's own video from that moment.</p>
      <h4>Latest meeting: ${esc(fmtDate(m.date))}${len ? ` · ${len} min` : ''}</h4>
      <p class="mt-title">${esc(m.title)}</p>
      <p class="mt-src"><a href="https://www.youtube.com/watch?v=${encodeURIComponent(m.video)}&t=${m.start || 0}s" target="_blank" rel="noopener">Full video</a>${m.agenda ? ` · <a href="${esc(m.agenda)}" target="_blank" rel="noopener">Agenda (PDF)</a>` : ''}${m.work_session_agenda ? ` · <a href="${esc(m.work_session_agenda)}" target="_blank" rel="noopener">Work session agenda</a>` : ''}${m.present ? ` · ${esc(m.present)}` : ''}</p>
      <div class="mt-beat"><h5>On our beat</h5><p>${esc(m.beat_note || 'Nothing on our beat this week.')}</p>${(m.flags || []).length ? items(m, m.flags) : ''}</div>
      ${(m.decided || []).length ? `<h5>What they decided</h5>${items(m, m.decided)}` : ''}
      ${(m.heard || []).length ? `<h5>What they heard</h5>${items(m, m.heard)}` : ''}
      ${(m.comment || []).length ? `<h5>Public comment</h5>${m.comment_note ? `<p class="mt-note">${esc(m.comment_note)}</p>` : ''}${items(m, m.comment, 'topic')}` : ''}
      ${(m.coming || []).length ? `<h5>Coming up</h5><ul class="mt-list">${m.coming.map(x => `<li><b>${esc(fmtDate(x.d, { year: false }))}</b>: ${esc(x.text)}</li>`).join('')}</ul>` : ''}
      ${older.length ? `<h5>Earlier meetings</h5><ul class="mt-list">${older.slice(0, 8).map(o => `<li><a href="https://www.youtube.com/watch?v=${encodeURIComponent(o.video)}&t=${o.start || 0}s" target="_blank" rel="noopener">${esc(fmtDate(o.date))}</a>: ${esc(o.title)}</li>`).join('')}</ul>` : ''}
      <p class="mt-how">How we make these: we read the meeting's YouTube transcript and the posted agenda, and every ▶ link plays the county's own video. Residents who speak at public comment are listed by topic, not name. Checked ${esc(fmtDate(m.checked))}. Something wrong? <a href="/contact">Tell us</a> and we'll correct it in public.</p>
    </div>` : `<p class="mt-note">We don't summarize this commission's meetings yet.</p>`}
  </section>`;
}
