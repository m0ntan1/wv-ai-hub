// The Road So Far playlist: plays series episodes back to back, in order, in a bar pinned to the bottom of the screen.
// "Play all" starts at No. 01, or picks up where the listener stopped (saved in this browser only);
// each Part on /series has its own button that plays just that Part. The bar stays up when you change pages.
// Only one thing plays at a time: starting the playlist pauses the Reads rail's Listen button and any audio player
// on the page, and they pause the playlist (the 'wvaudio' event, and 'play' caught on the document).
import { D } from './data.js';
import { esc, safeUrl, store } from './lib.js';

const KEY = 'seriesPlay';
let audio = null, queue = [], at = 0, bar = null, saveT = 0;

const no = n => 'No. ' + String(n).padStart(2, '0');
const eps = () => (D.series.episodes || []).filter(e => e.audio);
/** Episodes grouped by Part, in order. The Part name is the episode's "part" without its "(1 of 2)". */
export function parts() {
  const out = [];
  for (const e of eps()) {
    const name = (e.part || 'Other').replace(/\s*\(.*\)$/, '');
    const last = out[out.length - 1];
    if (last && last.name === name) last.eps.push(e); else out.push({ name, eps: [e] });
  }
  return out;
}
function saved() { try { return JSON.parse(store.get(KEY) || 'null'); } catch (e) { return null; } }
/** Where "Play all" would start: the saved episode if there is one (and it isn't the last one finished). */
export function resumePoint() {
  const s = saved(), all = eps(), i = s ? all.findIndex(e => e.id === s.id) : -1;
  return i >= 0 ? { i, t: s.t || 0, e: all[i] } : null;
}
/** Label for the Play all button. */
export const playAllLabel = () => { const r = resumePoint(); return r && (r.i > 0 || r.t > 5) ? 'Resume ' + no(r.e.n) : 'Play all'; };

function save() { const e = queue[at]; if (e && audio) store.set(KEY, JSON.stringify({ id: e.id, t: Math.floor(audio.currentTime || 0) })); }

function draw() {
  if (!bar) {
    bar = document.createElement('div');
    bar.className = 'pl-bar'; bar.setAttribute('role', 'region'); bar.setAttribute('aria-label', 'Road So Far playlist');
    document.body.appendChild(bar);
    bar.addEventListener('click', ev => {
      const b = ev.target.closest('button'); if (!b) return;
      const k = b.dataset.k;
      if (k === 'toggle') audio.paused ? start() : audio.pause();
      else if (k === 'next') go(at + 1);
      else if (k === 'prev') (audio.currentTime > 5 ? (audio.currentTime = 0) : go(at - 1));
      else if (k === 'close') stop(true);
      draw();
    });
  }
  const e = queue[at];
  if (!e) { bar.hidden = true; document.body.classList.remove('has-pl'); return; }
  bar.hidden = false; document.body.classList.add('has-pl');
  const playing = audio && !audio.paused;
  bar.innerHTML = `<div class="wrap pl-in">
    <button type="button" class="pl-tg" data-k="toggle" aria-label="${playing ? 'Pause' : 'Play'}"><span aria-hidden="true">${playing ? '❚❚' : '▶'}</span></button>
    <div class="pl-now"><small>${esc((D.series.series || {}).title || 'The Road So Far')} · ${no(e.n)} · ${at + 1} of ${queue.length}</small>
      <a href="/series/${esc(e.id)}">${esc(e.title)}</a></div>
    <button type="button" class="pl-sk" data-k="prev" aria-label="Previous episode"${at === 0 ? ' disabled' : ''}>⏮</button>
    <button type="button" class="pl-sk" data-k="next" aria-label="Next episode"${at >= queue.length - 1 ? ' disabled' : ''}>⏭</button>
    <button type="button" class="pl-sk" data-k="close" aria-label="Stop and close">✕</button>
  </div>`;
}

function start() {
  window.dispatchEvent(new CustomEvent('wvaudio', { detail: 'playlist' }));
  document.querySelectorAll('audio').forEach(a => a.pause());
  audio.play().catch(() => draw());
}

function go(i, t = 0) {
  if (i < 0 || i >= queue.length) { if (i >= queue.length) { stop(true); store.set(KEY, ''); } return; }
  at = i;
  if (audio) audio.pause();
  audio = new Audio(safeUrl(queue[i].audio));
  audio.preload = 'auto';
  if (t) audio.addEventListener('loadedmetadata', () => { audio.currentTime = t; }, { once: true });
  audio.addEventListener('ended', () => { go(at + 1); });
  audio.addEventListener('play', draw); audio.addEventListener('pause', () => { save(); draw(); });
  audio.addEventListener('timeupdate', () => { const n = Date.now(); if (n - saveT > 5000) { saveT = n; save(); } });
  save(); start(); draw();
}

function stop(close) { if (audio) { save(); audio.pause(); } if (close) { queue = []; audio = null; draw(); } }

/** Play the whole series (resuming if there's a saved spot), or one Part by its name. */
export function playSeries(partName) {
  const all = eps();
  if (partName) { const p = parts().find(x => x.name === partName); if (!p) return; queue = p.eps; go(0); return; }
  queue = all;
  const r = resumePoint();
  r ? go(r.i, r.t) : go(0);
}

// Something else started playing: pause the playlist (the bar stays, so it can be resumed).
window.addEventListener('wvaudio', ev => { if (ev.detail !== 'playlist' && audio && !audio.paused) audio.pause(); });
document.addEventListener('play', ev => { if (audio && ev.target !== audio && !audio.paused) audio.pause(); }, true);

/** Buttons with data-play-series (empty = all, or a Part name) start the playlist. Wired once for the whole site. */
document.addEventListener('click', ev => {
  const b = ev.target.closest('[data-play-series]'); if (!b) return;
  ev.preventDefault();
  playSeries(b.dataset.playSeries || '');
});
