// The "Listen on" row for the WV AI Hubcast, shared by the front page (Rook's Read rail) and /podcast.
// Directory links live in data/meta.json under podcast.links; a button shows only once its link is filled in,
// so a directory that hasn't listed the show yet never gets a dead button. RSS (the feed itself) always shows.
// Official badges are used only where the directory's brand rules allow it and we have their file, unaltered:
//   Apple Podcasts: Apple Marketing Tools badge (identity guidelines: at least 30 px tall, clear space 1/10 of height).
//   Amazon Music, Pocket Casts: badges each service supplies for creators.
// Spotify's badge comes only from the show's Spotify for Creators dashboard, so it stays a plain button until that file is added.
import { esc, safeUrl } from './lib.js';

export const FEED = 'https://wvaihub.com/podcast.xml';
export const DIRS = [['apple', 'Apple Podcasts'], ['spotify', 'Spotify'], ['amazon', 'Amazon Music'], ['pocketcasts', 'Pocket Casts'],
  ['youtube', 'YouTube Music'], ['fountain', 'Fountain'], ['overcast', 'Overcast'], ['podcastindex', 'Podcast Index']];
const BADGES = { apple: 'assets/badges/apple-podcasts.svg', amazon: 'assets/badges/amazon-music.png', pocketcasts: 'assets/badges/pocket-casts.svg' };

const btn = (k, label, url) => BADGES[k]
  ? `<a class="ls-badge" href="${esc(safeUrl(url))}" target="_blank" rel="noopener"><img src="${BADGES[k]}" alt="Listen on ${esc(label)}"></a>`
  : `<a class="ls-btn" href="${esc(safeUrl(url))}" target="_blank" rel="noopener" aria-label="Listen on ${esc(label)}"><small>Listen on</small>${esc(label)}</a>`;

/** The row of buttons. `small` is the compact size for the front page rail. */
export function listenRow(links = {}, { small = false } = {}) {
  const dirs = DIRS.filter(([k]) => links[k]);
  return `<div class="ls-row${small ? ' sm' : ''}">${dirs.map(([k, label]) => btn(k, label, links[k])).join('')}<a class="ls-btn" href="/podcast.xml" aria-label="RSS feed of the podcast"><small>Any app</small>RSS feed</a></div>`;
}
