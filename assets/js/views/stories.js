// Long reads: our own longform pieces (data/articles.json, kind "longform"), one page each at /stories/<id>.
// Body text is plain text: it is escaped here. A paragraph that starts with "## " is a subhead,
// and [n] markers become links to the numbered sources below the piece.
import { D } from '../data.js';
import { esc, fmtDate, safeUrl } from '../lib.js';

export const longreads = () => (D.articles || []).filter(a => a.kind === 'longform');

const paraHTML = (a, p) => esc(p).replace(/\[(\d+)\]/g, (m, n) => `<sup><a href="/stories/${esc(a.id)}#ss-${esc(a.id)}-${n}" class="rr-ref" aria-label="Source ${n}">${n}</a></sup>`);
const bodyHTML = a => (a.body || []).map(p => p.startsWith('## ') ? `<h2 class="st-h">${esc(p.slice(3))}</h2>` : `<p>${paraHTML(a, p)}</p>`).join('');

export function stories(main, id) {
  const all = longreads();
  if (id) {
    const a = all.find(x => x.id === id);
    if (!a) return null;
    const words = (a.body || []).join(' ').match(/\S+/g) || [];
    const mins = Math.max(1, Math.round(words.length / 230));
    main.innerHTML = `<div class="wrap" style="max-width:900px">
      <div class="crumb"><a href="/news">News</a> / Long read / ${esc(fmtDate(a.d))}</div>
      <article class="rook-read" id="story-${esc(a.id)}" style="margin-top:18px">
        <div class="rr-top"><span class="rr-kick">Long read</span><time datetime="${esc(a.d)}">${esc(fmtDate(a.d))}</time></div>
        <h1 class="rr-title">${esc(a.title)}</h1>
        ${a.dek ? `<p class="lede">${esc(a.dek)}</p>` : ''}
        <div class="rr-by">WV AI Hub · ${mins} min read · checked against the sources below on ${esc(fmtDate(a.checked))}</div>
        <div class="rr-body">${bodyHTML(a)}</div>
        <h2 class="st-h">Sources</h2>
        <ol class="rr-src">${(a.sources || []).map(s => `<li id="ss-${esc(a.id)}-${esc(s.n)}" value="${esc(s.n)}"><a href="${esc(safeUrl(s.url))}" target="_blank" rel="noopener">${esc(s.label)} ↗</a></li>`).join('')}</ol>
        <p class="rr-disc">Drafted with AI tools and checked line by line against the sources above; the editor read and approved it before it published. Spot an error? <a href="/contact">Tell us</a> and we'll correct it.</p>
      </article>
      ${(a.projects || []).length ? `<div class="rel" style="margin-top:14px">${a.projects.map(p => `<a class="tag" href="${D.projLink(p)}">${esc(D.projName(p))}</a>`).join('')}</div>` : ''}
    </div>`;
    return a.title;
  }
  main.innerHTML = `<div class="wrap" style="max-width:900px">
    <header style="padding-top:28px"><div class="kicker">Long reads · ${all.length}</div><h1 class="page-h">Long <em>reads</em></h1>
      <p class="lede">Our longer pieces: a claim or a fight, set next to the public record, with every source linked.</p></header>
    <section class="sec">${all.map(a => `<article class="news-item"><div class="news-meta"><time datetime="${esc(a.d)}">${esc(fmtDate(a.d))}</time></div>
      <h3><a class="own" href="/stories/${esc(a.id)}">${esc(a.title)}</a></h3>${a.dek ? `<p class="news-sum">${esc(a.dek)}</p>` : ''}</article>`).join('') || '<p>None yet.</p>'}</section>
  </div>`;
  return 'Long reads';
}
