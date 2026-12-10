// /podcast: the WV AI Hubcast. How to follow the show, the trailer and the episodes in the feed.
// The feed itself is podcast.xml (tools/build_feeds.py). Directory links (Apple, Spotify, YouTube and so on)
// live in data/meta.json under podcast.links; a button shows only once its link is filled in.
import { D } from '../data.js';
import { esc, safeUrl, DAYS, fmtDate, toDate } from '../lib.js';
import { epTitle } from './series.js';

const FEED = 'https://wvaihub.com/podcast.xml';
const DIRS = [['apple', 'Apple Podcasts'], ['spotify', 'Spotify'], ['youtube', 'YouTube'], ['amazon', 'Amazon Music'],
  ['pocketcasts', 'Pocket Casts'], ['overcast', 'Overcast'], ['fountain', 'Fountain'], ['podcastindex', 'Podcast Index']];
// Official "Listen on" badges, used as supplied by each directory. A directory without one here gets a plain button.
const BADGES = { amazon: 'assets/badges/amazon-music.png', pocketcasts: 'assets/badges/pocket-casts.svg' };
const dirBtn = (k, label, url) => BADGES[k]
  ? `<a class="pc-badge" href="${esc(safeUrl(url))}" target="_blank" rel="noopener"><img src="${BADGES[k]}" height="44" alt="Listen on ${esc(label)}"></a>`
  : `<a class="btn pri" href="${esc(safeUrl(url))}" target="_blank" rel="noopener">${esc(label)} ↗</a>`;

export function podcast(main) {
  const P = D.meta.podcast || {}, links = P.links || {};
  // Episodes in the feed: weekday Reads plus series episodes (The Road So Far), newest first; on one day the series episode leads.
  const eps = [...(D.reads || []).filter(r => r.audio && r.d >= (P.first_episode || '')).map(r => ({ d: r.d, title: r.title, audio: r.audio, href: '/reads/' + r.id })),
    ...(D.series.episodes || []).filter(e => e.audio).map(e => ({ d: e.d, title: epTitle(e), audio: e.audio, href: '/series/' + e.id, ser: 1 }))]
    .sort((x, y) => x.d < y.d ? 1 : x.d > y.d ? -1 : (y.ser || 0) - (x.ser || 0));
  const dirs = DIRS.filter(([k]) => links[k]);
  const T = P.trailer;
  main.innerHTML = `<div class="wrap">
    <header class="pc-head">
      <img class="pc-art" src="assets/podcast-cover-600.jpg" width="600" height="600" alt="WV AI Hubcast cover: the show's name over the outline of West Virginia, with power lines in one corner. Rook's Read, every weekday. AI columnist.">
      <div>
        <div class="kicker">Podcast · every weekday</div>
        <h1 class="page-h">WV AI <em>Hubcast</em></h1>
        <p class="lede">West Virginia's data center, AI, and power buildout, read aloud with receipts. Each weekday's <a href="/reads">Rook's Read</a> in about six minutes, with every claim linked to its source on the episode's page.</p>
        <p class="pc-ai"><b>The host is an AI.</b> Rook Calloway is an AI persona with a synthetic voice (ElevenLabs). Each Read is drafted and checked by AI personas and approved by a human editor before release. <a href="/desk">How a Read gets made →</a></p>
      </div>
    </header>
    <div class="pc-grid">
      <section>
        ${T ? `<div class="side-box act"><h4>Start here: the trailer</h4><p>${esc(T.title)}, two minutes on what the show is and who makes it.</p><audio class="rr-audio" controls preload="none" src="${esc(safeUrl(T.audio))}"><a href="${esc(safeUrl(T.audio))}">Listen (MP3)</a></audio></div>` : ''}
        <div class="sec-h">Episodes</div>
        ${eps.length ? eps.map(r => { const t = toDate(r.d); return `<article class="pc-ep">
          <time datetime="${esc(r.d)}">${DAYS[t.getDay()]}, ${esc(fmtDate(r.d))}</time>
          <h3><a href="${esc(r.href)}">${esc(r.title)}</a></h3>
          <audio class="rr-audio" controls preload="none" src="${esc(safeUrl(r.audio))}"><a href="${esc(safeUrl(r.audio))}">Listen (MP3)</a></audio>
          <p class="pc-links"><a href="${esc(r.href)}">Text and sources</a></p>
        </article>`; }).join('') : '<p class="dim">No episodes yet.</p>'}
        <p class="dim pc-older">Reads from before ${esc(fmtDate(P.first_episode || ''))} have audio on their own pages. <a href="/reads">All Reads →</a> · <a href="/series">The Road So Far →</a></p>
      </section>
      <aside>
        <div class="side-box">
          <h4>Follow the show</h4>
          ${dirs.length ? `<div class="pc-btns">${dirs.map(([k, label]) => dirBtn(k, label, links[k])).join('')}</div>` : ''}
          <p>${dirs.length ? 'Or add' : 'Add'} the show to any podcast app with its feed address. Look for "Add by URL" or "Follow a show by URL" in your app.</p>
          <p class="pc-feed"><code>${FEED}</code></p>
          <div class="pc-btns"><button type="button" class="btn${dirs.length ? '' : ' pri'}" id="pcCopy">Copy feed address</button><a class="btn" href="/podcast.xml">Open the feed</a></div>
          <p class="pc-app">On a phone with the app installed: <a href="podcast://wvaihub.com/podcast.xml">Apple Podcasts</a> · <a href="overcast://x-callback-url/add?url=${encodeURIComponent(FEED)}">Overcast</a> · <a href="pktc://subscribe/wvaihub.com/podcast.xml">Pocket Casts</a></p>
        </div>
        <div class="side-box">
          <h4>Good to know</h4>
          <p>Analysis and opinion, for education only. Not investment advice.</p>
          <p>Rook and Mercer run on Claude, made by Anthropic, which is Monarch's anchor tenant.</p>
          <p>The editor works in AI, is a bitcoiner, and owns land on the proposed MARL route and has filed a protest. <a href="/about#stake">His stake, in full →</a></p>
          <p>Prefer to read? <a href="/rook.xml">Rook's Read by RSS</a>.</p>
        </div>
      </aside>
    </div>
  </div>`;
  main.querySelector('#pcCopy').addEventListener('click', async ev => {
    const btn = ev.currentTarget;
    try { await navigator.clipboard.writeText(FEED); btn.textContent = 'Address copied'; }
    catch (e) { btn.textContent = 'Copy it from the box above'; }
  });
  return 'WV AI Hubcast, the podcast';
}
