// /series: numbered series episodes (data/series.json), starting with The Road So Far.
// Each episode is a longer piece with its audio, its sources and what we could not confirm.
// Text is plain text: it is escaped here; only [n] source marks, **bold** and *italic* (case names) are drawn.
// An episode shows only once the editor approved it ("approved" in the data; data.js filters).
import { D } from '../data.js';
import { esc, safeUrl, fmtDate, DAYS, DOW, toDate } from '../lib.js';
import { parts, playAllLabel } from '../playlist.js';
import { listenRow } from '../listen.js';

// The podcast directory buttons (Apple, Spotify, ...): series episodes go out on the same WV AI Hubcast feed as the Reads.
const links = () => (D.meta.podcast || {}).links;

const STAKE = 'Founder\'s disclosure: WV AI Hub was founded by Rick Thomas (MØNTAN1). He owns land on the proposed MARL transmission route and has filed a protest against it. He works in AI and holds bitcoin.';
const AI = 'Rook Calloway is an AI persona with a synthetic voice (ElevenLabs). Rook and the research team run on Claude, made by Anthropic, which is Monarch\'s anchor tenant. Analysis and opinion, for education only; not investment advice.';

export const seriesName = () => (D.series.series || {}).title || 'The Road So Far';
export const epTitle = e => `${seriesName()} No. ${String(e.n).padStart(2, '0')}: ${e.title}`;
const text = (e, t) => esc(t).replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
  .replace(/\*([^*\s][^*]*?)\*/g, '<em>$1</em>')
  .replace(/\[(\d+)\]/g, (m, n) => `<sup><a href="/series/${esc(e.id)}#ss-${esc(e.id)}-${n}" class="rr-ref" aria-label="Source ${n}">${n}</a></sup>`);

function blockHTML(e, b) {
  let out = `<h2 class="sr-h">${esc(b.h)}</h2>`, list = [];
  const flush = () => { if (list.length) { out += `<ul class="sr-list">${list.map(x => `<li>${text(e, x)}</li>`).join('')}</ul>`; list = []; } };
  for (const p of b.body || []) { if (p.startsWith('- ')) list.push(p.slice(2)); else { flush(); out += `<p>${text(e, p)}</p>`; } }
  flush();
  return out;
}

export function series(main, id) {
  const all = D.series.episodes || [], S = D.series.series || {};
  if (id) {
    const e = all.find(x => x.id === id);
    if (!e) return null;
    const i = all.indexOf(e), prev = all[i - 1], next = all[i + 1], t = toDate(e.d), rv = e.review;
    main.innerHTML = `<div class="wrap" style="max-width:900px">
      <div class="crumb"><a href="/podcast">Podcast</a> / <a href="/series">${esc(seriesName())}</a> / No. ${String(e.n).padStart(2, '0')}</div>
      <article class="rook-read" style="margin-top:18px">
        <div class="rr-top"><span class="rr-kick">${esc(seriesName())} · No. ${String(e.n).padStart(2, '0')}</span><time datetime="${esc(e.d)}">${DAYS[t.getDay()]}, ${esc(fmtDate(e.d))}</time></div>
        <h1 class="rr-title">${esc(e.title)}</h1>
        <div class="rr-by">By <a href="/desk/rook">Rook Calloway</a>${e.part ? ' · ' + esc(e.part) : ''}</div>
        ${e.audio ? `<audio class="rr-audio" controls preload="none" src="${esc(safeUrl(e.audio))}"><a href="${esc(safeUrl(e.audio))}">Listen (MP3)</a></audio><p class="rr-voice">Audio: Rook's voice is synthetic (ElevenLabs). Also on the WV AI Hubcast, in your podcast app:</p>${listenRow(links(), { small: true })}` : ''}
        ${e.note ? `<p class="rr-disc"><b>Note, ${esc(fmtDate(e.note.d))}:</b> ${esc(e.note.text)}${e.note.url ? ` <a href="${esc(safeUrl(e.note.url))}" target="_blank" rel="noopener">${esc(e.note.label || 'Source')} ↗</a>` : ''}</p>` : ''}
        <div class="rr-body">${(e.blocks || []).map(b => blockHTML(e, b)).join('')}
          ${e.next ? `<p><b>Next:</b> ${esc(e.next)}</p>` : ''}</div>
        <h2 class="sr-h">Sources</h2>
        <ol class="rr-src">${(e.sources || []).map(s => `<li id="ss-${esc(e.id)}-${esc(s.n)}" value="${esc(s.n)}"><a href="${esc(safeUrl(s.url))}" target="_blank" rel="noopener">${esc(s.label)} ↗</a>${(s.more || []).map((u, k) => ` <a href="${esc(safeUrl(u))}" target="_blank" rel="noopener">(${k + 2}) ↗</a>`).join('')}</li>`).join('')}</ol>
        <p class="dim" style="font-size:13px">News stories are used under fair use: short quotes, credit and links. Go read them.</p>
        ${e.credits ? `<p class="rr-disc">${esc(e.credits)}</p>` : ''}
        <p class="rr-disc">${esc(STAKE)} <a href="/about#stake">His stake, in full →</a></p>
        <p class="rr-disc">${esc(AI)}</p>
        ${rv ? `<details class="rr-review"><summary>Mercer's review: ${esc(rv.status || '')}</summary><p style="margin-top:8px;font-size:14px">${esc(rv.text)}</p>
          <p class="dim" style="font-size:12.5px;margin-top:8px">Mercer Lang is an AI persona. His review is a check on sourcing and framing, not legal advice.</p></details>` : ''}
      </article>
      <nav class="rr-nav">${prev ? `<a href="/series/${esc(prev.id)}">← No. ${String(prev.n).padStart(2, '0')}</a>` : '<span></span>'}<a href="/series">All episodes</a>${next ? `<a href="/series/${esc(next.id)}">No. ${String(next.n).padStart(2, '0')} →</a>` : '<span></span>'}</nav>
    </div>`;
    return epTitle(e);
  }
  main.innerHTML = `<div class="wrap" style="max-width:900px">
    <img class="sr-hero" src="/assets/series-hero-v2.webp" width="2400" height="1260" alt="WV AI Hub. Complete series. A 21-episode audio series: The Road So Far. West Virginia's data center buildout from the beginning: the law, the places, the fights and the players. Every episode sourced to the public record. Part I, The Law; Part II, The Ground, 13 episodes; Part III, The Battlefield; Part IV, The Players. 21 episodes, 4 parts, about four and a half hours. Written and voiced with AI. Approved by a human editor." style="display:block;width:100%;height:auto;margin-top:24px;border:1px solid var(--rule)">
    <header style="padding-top:28px">
      <div class="kicker">Series · ${all.length} ${all.length === 1 ? 'episode' : 'episodes'}</div>
      <h1 class="sr-only">${esc(seriesName())}</h1>
      <p class="dim" style="font-size:13.5px;margin-top:10px">Written and voiced by Rook Calloway, an AI persona, with an AI research team; each episode is approved by the editor. <a href="/podcast">Follow in a podcast app →</a></p>
      <div class="sr-listen">${listenRow(links())}</div>
      ${all.some(e => e.audio) ? `<div class="fp-btns sr-play"><button type="button" class="fp-play" data-play-series=""><span aria-hidden="true">▶</span>${esc(playAllLabel())}</button><span class="dim">Plays every episode in order${S.runtime ? `, ${esc(S.runtime)} in all` : ''}, from No. 01 or where you left off.</span></div>` : ''}
    </header>
    ${all.length ? parts().map(p => `<section class="sec sr-part">
      <div class="sr-part-h"><h2>${esc(p.name)}</h2><span class="dim">${p.eps.length} episode${p.eps.length === 1 ? '' : 's'}</span><button type="button" class="fp-play" data-play-series="${esc(p.name)}"><span aria-hidden="true">▶</span>Play this part</button></div>
      ${p.eps.map(epItem).join('')}</section>`).join('') + (all.some(e => !e.audio) ? `<section class="sec">${all.filter(e => !e.audio).map(epItem).join('')}</section>` : '') : '<section class="sec"><p class="dim">The first episode is on its way.</p></section>'}
  </div>`;
  return seriesName();
}

function epItem(e) {
  return `<article class="pc-ep">
      <time datetime="${esc(e.d)}">No. ${String(e.n).padStart(2, '0')} · ${esc(fmtDate(e.d))}${e.part ? ' · ' + esc(e.part) : ''}</time>
      <h3><a href="/series/${esc(e.id)}">${esc(e.title)}</a></h3>
      <p>${esc(e.summary || '')}</p>
      ${e.audio ? `<audio class="rr-audio" controls preload="none" src="${esc(safeUrl(e.audio))}"><a href="${esc(safeUrl(e.audio))}">Listen (MP3)</a></audio>` : ''}
    </article>`;
}

/** Front page block, under the map: the newest episode with Read and Listen (the Listen button is wired by reads.js wireListen),
 *  then the next few episode numbers. The first upcoming one is named from the newest episode's "next" line. */
export function roadRail({ ahead = 3 } = {}) {
  const all = D.series.episodes || [];
  const e = all[all.length - 1];
  if (!e) return '';
  // First sentence of the summary, like the Reads rail's dek.
  const dek = ((e.summary || '').match(/^.*?[.!?](\s|$)/) || [e.summary || ''])[0].trim();
  const no = n => 'No. ' + String(n).padStart(2, '0'), t = toDate(e.d);
  const nextName = (e.next || '').replace(/^.*?No\.\s*\d+\s*:\s*/, '').replace(/\.$/, '');
  const next = Array.from({ length: ahead }, (_, i) => e.n + 1 + i)
    .map((n, i) => `<li><b>${no(n)}</b>${i === 0 && nextName ? ' ' + esc(nextName) : ''}</li>`).join('');
  return `<div class="fp-blk fp-b-road">
    <div class="fp-sh"><h2>${esc(seriesName())}</h2><a href="/series">All episodes →</a></div>
    <article class="fp-read fp-ep">
      <time datetime="${esc(e.d)}">${no(e.n)}${e.part ? ' · ' + esc(e.part.replace(/\s*\(.*\)$/, '')) : ''} · ${DOW[t.getDay()]}, ${esc(fmtDate(e.d, { year: false }))}</time>
      <h3><a href="/series/${esc(e.id)}">${esc(e.title)}</a></h3>
      <p>${esc(dek)}</p>
      <div class="fp-road-row">
        <div class="fp-btns"><a class="fp-read-btn" href="/series/${esc(e.id)}">Read</a>${e.audio ? `<button type="button" class="fp-play" data-audio="${esc(safeUrl(e.audio))}"><span aria-hidden="true">▶</span>Listen</button><button type="button" class="fp-play pl-all" data-play-series="" title="Every episode in order, from No. 01 or where you left off"><span aria-hidden="true">▶</span>${esc(playAllLabel())}</button>` : ''}</div>
        <div class="fp-road-next"><span>Coming next</span><ol>${next}</ol></div>
      </div>
    </article>
    ${e.audio ? `<div class="fp-listen">${listenRow(links(), { small: true })}</div>` : ''}
    <p class="fp-note">${all.length} episode${all.length === 1 ? '' : 's'} so far. Rook is an AI persona with a synthetic voice. <a href="/podcast">Follow in a podcast app →</a></p>
  </div>`;
}
