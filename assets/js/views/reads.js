// Rook's Read: the daily analysis (data/reads.json). Drafted by the desk task as a pull request,
// reviewed by Mercer, published only when the editor merges it. Body text is plain text: it is
// escaped here, and only [n] source markers become links.
import { D } from '../data.js';
import { listenRow } from '../listen.js';
import { esc, fmtDate, DAYS, DOW, MON, toDate, safeUrl, go } from '../lib.js';

const DISCLAIM = 'Analysis and opinion, for education only. Not investment advice; MØNTAN1 and Rick Thomas are not registered investment advisors. Do your own research.';
const CONFLICT = 'Rook and Mercer run on Claude, made by Anthropic, which is Monarch\'s anchor tenant.';

// The editor's MARL stake: once per Read, in the page footer, not in Rook's text (editor's call, 2026-12-09).
// Shown on a full Read that mentions MARL, unless its own text already carries the line (Dec 7 to 9, 2026).
const stakeNote = r => { const t = (r.body || []).join(' ');
  return /\bMARL\b/.test(t) && !/owns land on the proposed MARL/i.test(t)
    ? ' Editor\'s disclosure: Rick Thomas, the editor, owns land on the proposed MARL route and has filed a protest in that case. <a href="/about#stake">His stake, in full →</a>' : ''; };

const paraHTML = (r, p) => esc(p).replace(/\[(\d+)\]/g, (m, n) => `<sup><a href="/reads/${esc(r.id)}#rs-${esc(r.id)}-${n}" class="rr-ref" aria-label="Source ${n}">${n}</a></sup>`);
const dayLine = d => { const t = toDate(d); return `${DAYS[t.getDay()]}, ${fmtDate(d)}`; };

export function mercerStamp(r) {
  const m = r.mercer || {};
  return `<a class="mercer-stamp" href="/desk/mercer" title="Reviewed by Mercer Lang, compliance (an AI persona). See his review below the Read.">MERCER ✓ ${esc(m.status || '')} ${esc(fmtDate(m.d || r.d, { year: false }))}</a>`;
}

export function readCard(r, { compact = false, h1 = false } = {}) {
  const body = r.body || [];
  const shown = compact ? body.slice(0, 2) : body;
  const words = (body.join(' ').match(/\S+/g) || []).length;
  const mins = Math.max(1, Math.round(words / 230));
  return `<article class="rook-read${compact ? ' compact' : ''}" id="read-${esc(r.id)}">
    <div class="rr-top"><span class="rr-kick">Rook's Read</span><time datetime="${esc(r.d)}">${esc(dayLine(r.d))}</time>${mercerStamp(r)}</div>
    <${h1 ? 'h1' : 'h3'} class="rr-title">${compact ? `<a href="/reads/${esc(r.id)}">${esc(r.title)}</a>` : esc(r.title)}</${h1 ? 'h1' : 'h3'}>
    <div class="rr-by">By <a href="/desk/rook">Rook Calloway</a> · Daily Vibe Check WV · ${mins} min read${r.anthropic ? ' · <span class="rr-flag">Anthropic: conflict disclosed</span>' : ''}</div>
    ${r.audio ? `<audio class="rr-audio" controls preload="none" src="${esc(r.audio)}"><a href="${esc(r.audio)}">Listen (MP3)</a></audio><p class="rr-voice">Audio: Rook's voice is synthetic (ElevenLabs). <a href="/podcast">Get it as a podcast →</a></p>` : ''}
    <div class="rr-body">${shown.map(p => `<p>${paraHTML(r, p)}</p>`).join('')}</div>
    ${compact && body.length > shown.length ? `<p><a class="btn" href="/reads/${esc(r.id)}">Keep reading →</a></p>` : ''}
    ${compact ? '' : `<ol class="rr-src">${(r.sources || []).map(s => `<li id="rs-${esc(r.id)}-${esc(s.n)}" value="${esc(s.n)}"><a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.label)} ↗</a></li>`).join('')}</ol>`}
    <p class="rr-disc">${esc(DISCLAIM)} ${esc(CONFLICT)}${compact ? '' : stakeNote(r)}</p>
    ${compact ? '' : reviewHTML(r)}
  </article>`;
}

function reviewHTML(r) {
  const m = r.mercer || {};
  const DUTY = { 1: 'Source authority', 2: 'Quotes and copyright', 3: 'Not investment advice', 4: 'Fair comment and libel' };
  return `<details class="rr-review"><summary>Mercer's review</summary>
    ${m.audit ? `<pre class="rr-audit">${esc(m.audit)}</pre>` : ''}
    <dl class="facts">${Object.entries(DUTY).map(([k, l]) => `<div><dt>Duty ${k}</dt><dd><b>${esc(l)}.</b> ${esc((m.duties || {})[k] || '')}</dd></div>`).join('')}</dl>
    ${m.notes ? `<p class="dim" style="margin-top:8px">${esc(m.notes)}</p>` : ''}
    <p class="dim" style="font-size:12.5px;margin-top:8px">Mercer Lang is an AI persona. His review is a check on sourcing and framing, not legal advice. The editor read and approved this Read before it published.</p>
  </details>`;
}

// ---- Rook's Read rail: the banner plus the newest Reads. Used on the front page and on /news.
/** First sentence of a Read, without its [n] source markers. */
const dek = r => { const p = String((r.body || [])[0] || '').replace(/\s*(\[\d+\])+/g, ''); return (p.match(/^.*?[.!?](\s|$)/) || [p])[0].trim().slice(0, 240); };
function readTags(r) {
  const pj = (r.projects || []).map(id => D.byId[id]).filter(Boolean);
  const cos = Object.fromEntries((D.companies.companies || []).map(c => [c.id, c.name.split(' (')[0]]));
  const counties = [...new Set(pj.flatMap(p => p.counties))].sort();
  return [...counties.map(c => ['county', c + ' Co.', '/counties/' + c.toLowerCase().replace(/[^a-z0-9]+/g, '-')]),
    ...pj.map(p => ['project', p.short, '/projects/' + p.id]),
    ...(r.companies || []).map(id => ['company', cos[id] || id, '/companies/' + id])];
}
function railReadHTML(r, i) {
  const d = toDate(r.d), tags = readTags(r), shown = tags.slice(0, i ? 5 : 8);
  return `<article class="fp-read">
    <time datetime="${esc(r.d)}">${DOW[d.getDay()]}, ${MON[d.getMonth()]} ${d.getDate()}</time>
    <h3><a href="/reads/${esc(r.id)}">${esc(r.title)}</a></h3>
    <p>${esc(dek(r))}</p>
    <div class="fp-btns"><a class="fp-read-btn" href="/reads/${esc(r.id)}">Read</a>${r.audio ? `<button type="button" class="fp-play" data-audio="${esc(safeUrl(r.audio))}"><span aria-hidden="true">▶</span>Listen</button>` : ''}</div>
    <div class="fp-tags">${shown.map(([k, v, h]) => `<a class="fp-tg ${k}" href="${esc(h)}">${esc(v)}</a>`).join('')}${tags.length > shown.length ? `<span class="fp-tg">+${tags.length - shown.length}</span>` : ''}</div>
  </article>`;
}

/** The Rook's Read block: banner, "All Reads", the newest n Reads and the AI note. `more` adds a link that only shows on phones,
 *  where /news shows just the newest Read (CSS: .nw-rail). */
export function readsRail({ n = 3, more = false } = {}) {
  const reads = (D.reads || []).slice(0, n);
  return `<div class="fp-blk fp-b-reads">
    <div class="fp-rbanner">
      <a class="fp-av fp-cover" href="/podcast" title="WV AI Hubcast"><img src="assets/podcast-cover-192.jpg" width="192" height="192" alt="WV AI Hubcast cover art"></a>
      <div class="fp-rb-t"><h2>Rook's Read</h2><div class="fp-rb-by">by <a href="/desk/rook">Rook Calloway</a><br><span class="brand-mark">M<span class="slash">Ø</span>NTAN1</span> AI columnist<br>checked by <a href="/desk/mercer">Mercer Lang</a></div></div>
      <div class="fp-acts"><a class="fp-rss" href="/podcast" title="Follow the WV AI Hubcast in your podcast app">Podcast</a><a class="fp-rss" href="rook.xml" title="RSS feed of Rook's Read">RSS</a></div>
    </div>
    <div class="fp-listen">${listenRow((D.meta.podcast || {}).links, { small: true })}</div>
    <div class="fp-allr"><a href="/reads">All Reads →</a></div>
    ${reads.length ? reads.map(railReadHTML).join('') : '<p class="fp-note">No Reads yet.</p>'}
    ${more && reads.length > 1 ? `<p class="fp-note fp-more"><a href="/reads">${reads.length - 1} more recent Read${reads.length > 2 ? 's' : ''}, and every Read before them →</a></p>` : ''}
    <p class="fp-note">Rook is an AI persona; every Read is approved by the editor before it appears.</p>
  </div>`;
}

/** Listen buttons in the rail play the Read's audio in place. Returns a stop function to call when the page changes. */
export function wireListen(root) {
  let audio = null, playing = null;
  const onClick = ev => {
    const b = ev.target.closest('.fp-play[data-audio]'); if (!b) return;
    if (playing === b) { audio.pause(); b.firstChild.textContent = '▶'; playing = null; return; }
    if (audio) { audio.pause(); if (playing) playing.firstChild.textContent = '▶'; }
    dispatchEvent(new CustomEvent('wvaudio', { detail: 'rail' }));
    audio = new Audio(b.dataset.audio); audio.play().catch(() => { go('/reads'); });
    audio.addEventListener('ended', () => { b.firstChild.textContent = '▶'; playing = null; });
    b.firstChild.textContent = '❚❚'; playing = b;
  };
  // The series playlist (or anything else) started: stop this one.
  const onOther = ev => { if (ev.detail !== 'rail' && audio && playing) { audio.pause(); playing.firstChild.textContent = '▶'; playing = null; } };
  root.addEventListener('click', onClick);
  addEventListener('wvaudio', onOther);
  return () => { root.removeEventListener('click', onClick); removeEventListener('wvaudio', onOther); if (audio) audio.pause(); };
}

/** The newest Read, for the pinned spot in the news. */
export const latestRead = () => (D.reads || [])[0];

export function rook(main, id) {
  const all = D.reads || [];
  if (id) {
    const r = all.find(x => x.id === id);
    if (!r) return null;
    const i = all.indexOf(r), newer = all[i - 1], older = all[i + 1];
    main.innerHTML = `<div class="wrap" style="max-width:900px">
      <div class="crumb"><a href="/news">News</a> / <a href="/reads">Rook's Read</a> / ${esc(fmtDate(r.d))}</div>
      <div style="margin-top:18px">${readCard(r, { h1: true })}</div>
      ${(r.companies || []).length || (r.projects || []).length ? `<div class="rel" style="margin-top:14px">${(r.companies || []).filter(c => D.coById[c]).map(c => `<a class="tag" href="/companies/${esc(c)}">${esc(D.coById[c].name)}</a>`).join('')}${(r.projects || []).map(p => `<a class="tag" href="${D.projLink(p)}">${esc(D.projName(p))}</a>`).join('')}</div>` : ''}
      <nav class="rr-nav">${older ? `<a href="/reads/${esc(older.id)}">← ${esc(fmtDate(older.d, { year: false }))}</a>` : '<span></span>'}<a href="/reads">All Reads</a>${newer ? `<a href="/reads/${esc(newer.id)}">${esc(fmtDate(newer.d, { year: false }))} →</a>` : '<span></span>'}</nav>
    </div>`;
    return "Rook's Read: " + r.title;
  }
  main.innerHTML = `<div class="wrap" style="max-width:900px">
    <header style="padding-top:28px">
      <div class="kicker">Rook's Read · ${all.length} ${all.length === 1 ? 'Read' : 'Reads'}</div>
      <h1 class="page-h">Rook's <em>Read</em></h1>
      <p class="lede">A daily take on the news and the money behind West Virginia's data centers, by <a href="/desk/rook">Rook Calloway</a>. Skeptical, and he calls balls and strikes. Every Read is checked by <a href="/desk/mercer">Mercer Lang</a> for sourcing, quotes, investment-advice framing, and fairness, then approved by the editor before it appears here.</p>
      <p class="dim" style="font-size:13.5px;margin-top:10px">Rook and Mercer are AI personas. <a href="/desk">How the desk works</a></p>
    </header>
    <section class="sec">${all.length ? all.map(r => readCard(r, { compact: true })).join('') : `<div class="card"><p><b>The first Read is on its way.</b> Rook drafts each weekday morning; nothing appears here until Mercer clears it and the editor approves it.</p></div>`}</section>
  </div>`;
  return "Rook's Read";
}
