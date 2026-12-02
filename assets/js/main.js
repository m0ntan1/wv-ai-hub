// WV AI Hub: boot, router, header controls.
import { loadData, D, updatedLine } from './data.js';
import { esc, fmtDate, store, $, $$ } from './lib.js';
import { front } from './views/front.js';
import { project } from './views/project.js';
import { docket } from './views/docket.js';
import { calendar } from './views/calendar.js';
import { people } from './views/people.js';
import { counties, county } from './views/county.js';
import { projectsIndex, mapPage, receipts, notFound } from './views/misc.js';
import { hubs } from './views/hubs.js';
import { contact } from './views/contact.js';
import { news } from './views/news.js';
import { money, company } from './views/money.js';
import { rook } from './views/reads.js';
import { desk } from './views/desk.js';

// Five main sections, the rest under "More". "Cases" keeps the #/docket address so old links work.
const NAV = [['projects', 'Projects'], ['counties', 'Counties'], ['calendar', 'Calendar'], ['docket', 'Cases'], ['news', 'News & Reads']];
const MORE = [['map', 'Map'], ['money', 'The money'], ['people', 'People'], ['hubs', 'Other AI stories'], ['receipts', 'How we check'], ['contact', 'Contact']];
// Old single-page anchors keep working.
const LEGACY = { projects: 'projects', docket: 'docket', calendar: 'calendar', people: 'people', hero: '', watch: 'map' };

function parse() {
  let h = decodeURIComponent(location.hash.replace(/^#/, ''));
  if (!h.startsWith('/')) {
    if (h.startsWith('proj-')) return { redirect: '#/project/' + h.slice(5) };
    if (h.startsWith('sec-')) return { redirect: '#/hubs' };
    if (h in LEGACY) return { redirect: '#/' + LEGACY[h] };
    if (h) return { redirect: '#/' };
    h = '/';
  }
  const [path, qs] = h.split('?');
  const parts = path.split('/').filter(Boolean);
  return { parts, q: new URLSearchParams(qs || '') };
}

function render() {
  const r = parse();
  if (r.redirect) { history.replaceState(null, '', r.redirect); return render(); }
  const [a = '', b] = r.parts;
  const main = $('#app');
  // The filings file loads on first visit to the Money pages.
  if ((a === 'money' || a === 'company') && !D.filings) {
    main.innerHTML = '<div class="wrap loading">Loading the filings…</div>';
    D.loadFilings().then(() => { if (parse().parts[0] === a) render(); });
    return;
  }
  let title;
  window.scrollTo(0, 0);
  switch (a) {
    case '': title = front(main); break;
    case 'map': title = mapPage(main); break;
    case 'projects': title = projectsIndex(main); break;
    case 'project': title = project(main, b); break;
    case 'docket': title = docket(main, r.q); break;
    case 'calendar': title = calendar(main, r.q); break;
    case 'people': title = people(main, r.q); break;
    case 'counties': title = counties(main); break;
    case 'county': title = county(main, b); break;
    case 'hubs': title = hubs(main, r.q); break;
    case 'receipts': title = receipts(main, r.q); break;
    case 'contact': title = contact(main, r.q); break;
    case 'news': title = news(main, r.q); break;
    case 'money': title = money(main, r.q); break;
    case 'company': title = company(main, b); break;
    case 'rook': title = rook(main, b); break;
    case 'desk': title = desk(main, b); break;
  }
  if (!title) title = notFound(main);
  document.title = title === 'West Virginia AI Hub' ? 'West Virginia AI Hub: Data Centers, PSC Filings, Court Cases, and Hearings Mapped' : `${title} · WV AI Hub`;
  const cur = a === 'project' ? 'projects' : a === 'county' ? 'counties' : a === 'company' ? 'money' : a === 'rook' || a === 'desk' ? 'news' : a;
  $$('[data-nav]').forEach(x => x.toggleAttribute('aria-current', false));
  $$(`[data-nav="${cur}"]`).forEach(x => x.setAttribute('aria-current', 'page'));
  $$('details.more').forEach(d => { d.open = false; d.classList.toggle('on', MORE.some(([k]) => k === cur)); });
  $('#drawer').classList.remove('open');
  $('#menuBtn').setAttribute('aria-expanded', 'false');
  // In-page anchors like #/docket#dk-marl
  const anchor = location.hash.split('#')[2];
  if (anchor) setTimeout(() => document.getElementById(anchor)?.scrollIntoView({ block: 'center' }), 60);
  main.focus({ preventScroll: true });
}

function header() {
  const link = ([k, l]) => `<a href="#/${k}" data-nav="${k}">${esc(l)}</a>`;
  const rxBtn = '<button type="button" class="rx-tg" data-rx-toggle>Show sources inline</button>';
  $('#nav').innerHTML = NAV.map(link).join('') + `<details class="more"><summary>More</summary><div class="more-menu">${MORE.map(link).join('')}${rxBtn}</div></details>`;
  $('#drawerLinks').innerHTML = '<a href="#/" data-nav="">Home</a>' + NAV.concat(MORE).map(link).join('') + rxBtn;
  setReceipts(store.get('receipts') === '1');
  syncTheme();
  // Follow the system setting until the visitor picks a theme themselves.
  matchMedia('(prefers-color-scheme: dark)').addEventListener?.('change', () => { if (!store.get('theme')) { document.documentElement.dataset.theme = systemTheme(); syncTheme(); } });
  $('#thmBtn').addEventListener('click', () => { const t = document.documentElement.dataset.theme === 'news' ? 'ink' : 'news'; store.set('theme', t); document.documentElement.dataset.theme = t; syncTheme(); });
  document.addEventListener('click', ev => {
    const x = ev.target.closest('[data-rx-set]'); if (x) setReceipts(x.dataset.rxSet === '1');
    if (ev.target.closest('[data-rx-toggle]')) setReceipts(!document.body.classList.contains('receipts'));
    // Close the More menu when clicking anywhere else, or on one of its links.
    $$('details.more[open]').forEach(d => { if (!d.contains(ev.target) || ev.target.closest('a')) d.open = false; });
  });
  const toggleDrawer = () => { const o = $('#drawer').classList.toggle('open'); $('#menuBtn').setAttribute('aria-expanded', o); };
  $('#menuBtn').addEventListener('click', toggleDrawer);
  $('#tabMore')?.addEventListener('click', toggleDrawer);
  $('#updated').textContent = updatedLine();
}
const systemTheme = () => matchMedia('(prefers-color-scheme: dark)').matches ? 'ink' : 'news';
function syncTheme() {
  const t = document.documentElement.dataset.theme === 'news' ? 'news' : 'ink';
  $('#thmBtn').textContent = t === 'news' ? 'Dark' : 'Light';
  document.querySelector('meta[name=theme-color]').setAttribute('content', t === 'news' ? '#E6E0D3' : '#0E1013');
  document.dispatchEvent(new CustomEvent('themechange'));
}
function setReceipts(on) {
  document.body.classList.toggle('receipts', on); store.set('receipts', on ? '1' : '0');
  $$('[data-rx-toggle]').forEach(b => { b.textContent = on ? 'Hide sources' : 'Show sources inline'; b.setAttribute('aria-pressed', on); });
}

loadData().then(() => {
  header();
  window.addEventListener('hashchange', render);
  render();
}).catch(err => {
  console.error(err);
  $('#app').innerHTML = `<div class="wrap loading">Could not load the site data (${esc(err.message)}). If you opened this file directly, serve the folder over HTTP instead, for example: <code>python3 -m http.server</code>.</div>`;
});
