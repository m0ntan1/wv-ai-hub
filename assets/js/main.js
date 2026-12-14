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
import { stories } from './views/stories.js';
import { desk } from './views/desk.js';
import { about } from './views/about.js';
import { podcast } from './views/podcast.js';
import { series } from './views/series.js';
import { session, SESSION_YEAR } from './views/session.js';

// Five main sections, the rest under "More". Keys are page paths (see PATHS below).
// Broadsheet header: section nav (NAV + SECTIONS) in one centered row; site pages (UTIL) in the small top line.
const NAV = [['projects', 'Projects'], ['counties', 'Counties'], ['calendar', 'Calendar'], ['cases', 'Cases'], ['news', 'News & Reads']];
const SECTIONS = [['session', 'Legislature 2027'], ['map', 'Map'], ['money', 'The money'], ['people', 'People'], ['podcast', 'Podcast']];
const UTIL = [['receipts', 'How we check'], ['about', 'About'], ['contact', 'Contact']];
const MORE = SECTIONS.concat(UTIL);
// Real page paths (PR 3). The first segment maps to the view that draws it;
// tools/build_pages.py writes a static HTML file for each so search engines see real pages.
const PATHS = { projects: 'projects', counties: 'counties', cases: 'docket', calendar: 'calendar', people: 'people', map: 'map',
  hubs: 'hubs', receipts: 'receipts', contact: 'contact', news: 'news', money: 'money', companies: 'company', reads: 'rook', stories: 'stories', desk: 'desk', about: 'about', session: 'session', podcast: 'podcast', series: 'series' };
const DETAIL = { projects: 'project', counties: 'county' };  // /projects/monarch draws one project
// Old addresses: the single-page anchors (#watch) and the hash routes (#/project/monarch) forward to the real paths.
const LEGACY = { projects: '/projects', docket: '/cases', calendar: '/calendar', people: '/people', hero: '/', watch: '/map' };
const OLD_SEG = { project: 'projects', county: 'counties', docket: 'cases', company: 'companies', rook: 'reads' };
export function fromHash(h) {
  h = decodeURIComponent(h.replace(/^#/, ''));
  if (h.startsWith('/')) {
    const [path, ...rest] = h.split('#');
    const parts = path.split('/'); if (OLD_SEG[parts[1]?.split('?')[0]]) parts[1] = parts[1].replace(/^[a-z]+/, m => OLD_SEG[m]);
    return parts.join('/') + (rest.length ? '#' + rest.join('#') : '');
  }
  if (h.startsWith('proj-')) return '/projects/' + h.slice(5);
  if (h.startsWith('sec-')) return '/hubs';
  if (h in LEGACY) return LEGACY[h];
  return null;  // a plain in-page anchor such as #app
}

function parse() {
  const parts = location.pathname.replace(/\.html$/, '').replace(/\/index$/, '').split('/').filter(Boolean);
  return { parts, q: new URLSearchParams(location.search) };
}

const PRERENDERED = !!document.querySelector('.prerender');
let firstRender = true;
function render() {
  if (location.hash.startsWith('#/') || (location.hash && fromHash(location.hash) && location.pathname === '/')) {
    const to = fromHash(location.hash); if (to) { history.replaceState(null, '', to); return render(); }
  }
  const r = parse();
  const [seg = '', b] = r.parts;
  const a = seg === '' ? '' : b && DETAIL[seg] ? DETAIL[seg] : PATHS[seg];
  dispatchEvent(new Event('routechange'));
  const main = $('#app');
  // The front page puts its date line and masthead in the header; every other page leaves them empty.
  document.body.classList.toggle('is-front', seg === '');
  $('#hdrMast').innerHTML = ''; $('#hdrDate').textContent = '';
  // The filings file loads on first visit to the Money pages.
  if ((a === 'money' || a === 'company') && !D.filings) {
    main.innerHTML = '<div class="wrap loading">Loading the filings…</div>';
    D.loadFilings().then(() => { if (parse().parts[0] === seg) render(); });
    return;
  }
  // The session play-by-play: /session goes to the current session; its data loads on first visit.
  if (a === 'session') {
    if (!b) { history.replaceState(null, '', '/session/' + SESSION_YEAR + location.search + location.hash); return render(); }
    if (!D.session[b]) {
      main.innerHTML = '<div class="wrap loading">Loading the session log…</div>';
      D.loadSession(b).then(() => { if (parse().parts[1] === b) render(); });
      return;
    }
  }
  let title;
  if (!(a === 'session' && location.hash)) window.scrollTo(0, 0);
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
    case 'stories': title = stories(main, b); break;
    case 'desk': title = desk(main, b); break;
    case 'about': title = about(main); break;
    case 'podcast': title = podcast(main); break;
    case 'series': title = series(main, b); break;
    case 'session': title = session(main, b, r.q); break;
  }
  if (!title) title = notFound(main);
  // On the first load the static page (tools/build_pages.py) already carries the search-ready title; keep it.
  if (firstRender && PRERENDERED) firstRender = false;
  else document.title = title === 'West Virginia AI Hub' ? 'West Virginia AI Hub: data centers and hearings, mapped' : `${title} · WV AI Hub`;
  firstRender = false;
  const cur = seg === 'companies' ? 'money' : seg === 'reads' || seg === 'stories' || seg === 'desk' ? 'news' : seg === 'series' ? 'podcast' : seg;
  $$('[data-nav]').forEach(x => x.toggleAttribute('aria-current', false));
  $$(`[data-nav="${cur}"]`).forEach(x => x.setAttribute('aria-current', 'page'));
  $$('details.more').forEach(d => { d.open = false; d.classList.toggle('on', MORE.some(([k]) => k === cur)); });
  $('#drawer').classList.remove('open');
  $('#menuBtn').setAttribute('aria-expanded', 'false');
  // In-page anchors like /cases#dk-marl
  const anchor = location.hash.slice(1);
  if (anchor) setTimeout(() => { const t = document.getElementById(anchor); if (!t) return; openDetails(t); t.scrollIntoView({ block: 'center' }); }, 60);
  main.focus({ preventScroll: true });
}

/** A collapsed case card (or any <details>) opens when a link points at it or inside it. */
function openDetails(el) { for (let d = el.closest('details'); d; d = d.parentElement && d.parentElement.closest('details')) d.open = true; }
function header() {
  const link = ([k, l]) => `<a href="/${k}" data-nav="${k}">${esc(l)}</a>`;
  const rxBtn = '<button type="button" class="rx-tg" data-rx-toggle>Show sources inline</button>';
  $('#nav').innerHTML = NAV.concat(SECTIONS).map(link).join('');
  $('#util').innerHTML = UTIL.map(link).join('') + rxBtn;
  $('#drawerLinks').innerHTML = '<a href="/" data-nav="">Home</a>' + NAV.concat(MORE).map(link).join('') + rxBtn;
  setReceipts(store.get('receipts') === '1');
  syncTheme();
  // Dark ("ink") is the default; the header button switches themes and the choice is remembered per browser.
  $('#thmBtn').addEventListener('click', () => { const t = THEMES[(THEMES.indexOf(document.documentElement.dataset.theme) + 1) % THEMES.length]; store.set('theme', t); document.documentElement.dataset.theme = t; syncTheme(); });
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
// Themes the header button cycles through, in order. Each needs a matching [data-theme] block in watch.css
// and a label (the name of the theme the button switches TO). The first one is the default.
const THEMES = ['ink', 'news'];
const THEME_LABEL = { ink: 'Dark', news: 'Light' };
function syncTheme() {
  const t = THEMES.includes(document.documentElement.dataset.theme) ? document.documentElement.dataset.theme : THEMES[0];
  $('#thmBtn').textContent = THEME_LABEL[THEMES[(THEMES.indexOf(t) + 1) % THEMES.length]];
  const color = getComputedStyle(document.documentElement).getPropertyValue('--theme-color').trim();
  if (color) document.querySelector('meta[name=theme-color]').setAttribute('content', color);
  document.dispatchEvent(new CustomEvent('themechange'));
}
function setReceipts(on) {
  document.body.classList.toggle('receipts', on); store.set('receipts', on ? '1' : '0');
  $$('[data-rx-toggle]').forEach(b => { b.textContent = on ? 'Hide sources' : 'Show sources inline'; b.setAttribute('aria-pressed', on); });
}

loadData().then(() => {
  header();
  // Same-site links change the page without a reload; old #/ links still work.
  document.addEventListener('click', ev => {
    if (ev.defaultPrevented || ev.button || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return;
    const a = ev.target.closest('a[href]'); if (!a || a.target || a.hasAttribute('download')) return;
    const raw = a.getAttribute('href');
    // Plain in-page anchors (the skip link): the <base href="/"> tag would otherwise send them to the home page.
    if (raw.startsWith('#') && !raw.startsWith('#/')) { ev.preventDefault(); const t = document.getElementById(raw.slice(1)); if (t) { openDetails(t); t.scrollIntoView(); t.focus?.({ preventScroll: true }); } return; }
    const u = new URL(a.getAttribute('href'), location.href);
    if (u.origin !== location.origin || /\.(json|xml|ics|png|svg|mp3|pdf|txt|webmanifest)$/.test(u.pathname)) return;
    if (u.pathname === location.pathname && u.search === location.search && u.hash && !u.hash.startsWith('#/')) return;  // in-page anchor
    ev.preventDefault();
    if (u.href !== location.href) history.pushState(null, '', u.href);
    render();
  });
  addEventListener('popstate', render);
  addEventListener('hashchange', () => { if (location.hash.startsWith('#/')) render(); });
  render();
}).catch(err => {
  console.error(err);
  $('#app').innerHTML = `<div class="wrap loading">Could not load the site data (${esc(err.message)}). If you opened this file directly, serve the folder over HTTP instead, for example: <code>python3 -m http.server</code>.</div>`;
});
