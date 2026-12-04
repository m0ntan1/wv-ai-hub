// Captures footage for the Rook's Read promo: the live site (clean page paths), the public GitHub repo, and
// phone-size stills for the vertical cut. Desktop shots are laid out at 1280x720 and rendered at 1.5x (1920x1080).
//
//   node video/promo/capture.js <out-dir> [only,names]
//
//   PIN_DATE=2026-12-04   pins the site's "today" (?today=) so countdowns match the narration
//   READ=2026-12-04       which Read to show as "this morning's" (default: PIN_DATE)
//   READ_PR=91            that Read's pull request on GitHub (Mercer's audit is in its body)
//   SITE=https://deploy-preview-N--wv-ai-hub.netlify.app   to shoot a preview instead of the live site
//
// The site moved from hash routes (#/money) to real paths (/money) in PR 3. Hash routes still forward, but the
// forward drops ?today=, so this script uses the real paths. sec.gov is not captured (it blocks scripted browsers).
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const OUT = process.argv[2];
const ONLY = process.argv[3] ? new Set(process.argv[3].split(',')) : null;
const SITE = process.env.SITE || 'https://wvaihub.com';
const TODAY = process.env.PIN_DATE || '2026-12-04';
const READ = process.env.READ || TODAY;
const PR = process.env.READ_PR || '91';
const REPO = 'https://github.com/m0ntan1/wv-ai-hub';
const FPS = 30;
const ease = t => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
const want = n => !ONLY || ONLY.has(n);

// name, page path, optional element to scroll into view first
const STILLS = [
  ['front', '/'], ['reads', '/reads'], ['read_top', `/reads/${READ}`], ['read_sources', `/reads/${READ}`, `#read-${READ} .rr-src`],
  ['read_audio', `/reads/${READ}`, `#read-${READ} .rr-audio`], ['desk_mercer', '/desk/mercer'], ['about', '/about'],
  ['cases', '/cases'], ['case_monarch', '/projects/monarch'], ['calendar', '/calendar'], ['money', '/money'],
  ['anthropic_top', '/companies/anthropic'], ['corrections', '/receipts', '#corrections'],
];
// name, page path, scroll distance (px), seconds on screen. No case-file scroll: it would pass the People row, and the
// promo keeps named people off screen (plan.json frames case_monarch on its top half only).
const SCROLLS = [['seq_read', `/reads/${READ}`, 1500, 10], ['seq_calendar', '/calendar', 600, 5]];
// GitHub (public, logged out). Each: name, url, optional selector to scroll to.
const GITHUB = [['gh_repo', REPO], ['gh_readme', REPO, 'article.markdown-body'], ['gh_pulls', `${REPO}/pulls?q=is%3Apr+%22Rook%27s+Read%22`],
  ['gh_pr', `${REPO}/pull/${PR}`], ['gh_pr_mercer', `${REPO}/pull/${PR}`, "text=Mercer's review"]];
// Phone stills for the 9:16 cut: name, url
const PHONE = [['ph_front', `${SITE}/?today=${TODAY}`], ['ph_read', `${SITE}/reads/${READ}?today=${TODAY}`], ['ph_map', `${SITE}/map?today=${TODAY}`],
  ['ph_gh_pr', `${REPO}/pull/${PR}`]];

const site = p => `${SITE}${p.split('#')[0]}${p.includes('?') ? '&' : '?'}today=${TODAY}`;

async function settle(page) {
  await page.waitForTimeout(900);
  // Netlify deploy previews add a "Collaborate" bar in an iframe; keep it out of the video.
  await page.evaluate(() => {
    const kill = () => document.querySelectorAll('iframe[src*="netlify" i]').forEach(f => (f.closest('div') || f).remove());
    kill(); new MutationObserver(kill).observe(document.documentElement, { childList: true, subtree: true });
  }).catch(() => {});
}
async function go(page, url) {
  try { await page.goto(url, { waitUntil: 'networkidle', timeout: 45000 }); }
  catch (e) { await page.waitForLoadState('domcontentloaded').catch(() => {}); }
  await settle(page);
  const t = await page.title();
  if (/not found/i.test(t)) throw new Error(`page not found: ${url}`);
}
async function scrollTo(page, sel) {
  const loc = page.locator(sel).first();
  if (!(await loc.count())) { console.warn('  (no element for', sel + '; shooting the top)'); return; }
  // 'instant': GitHub sets smooth scrolling, which would still be moving when the screenshot is taken.
  await loc.evaluate(e => window.scrollTo({ top: e.getBoundingClientRect().top + window.scrollY - 90, behavior: 'instant' }));
  await page.waitForTimeout(400);
}

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1.5, colorScheme: 'dark' });
  await ctx.route(/app\.netlify\.com/, r => r.abort());
  const page = await ctx.newPage();

  for (const [name, p, sel] of STILLS) {
    if (!want(name)) continue;
    await go(page, site(p));
    if (sel) await scrollTo(page, sel);
    await page.screenshot({ path: path.join(OUT, name + '.png') });
    console.log('still', name);
  }

  if (want('map_hero')) {
    await go(page, site('/map'));
    await page.waitForSelector('#bigMap svg');
    await page.waitForTimeout(800);
    await (await page.$('#bigMap svg')).screenshot({ path: path.join(OUT, 'map_hero_raw.png') });
    console.log('still map_hero_raw');
  }

  for (const [name, p, dist, secs] of SCROLLS) {
    if (!want(name)) continue;
    await go(page, site(p));
    const dir = path.join(OUT, name); fs.mkdirSync(dir, { recursive: true });
    const n = Math.round(secs * FPS);
    for (let i = 0; i < n; i++) {
      // Drive CSS animations (the top ticker) from the frame number, so they play at real-time speed.
      await page.evaluate(([y, t]) => { window.scrollTo(0, y); document.getAnimations().forEach(a => { a.pause(); a.currentTime = t; }); },
        [Math.round(dist * ease(i / (n - 1))), (i * 1000) / FPS]);
      await page.waitForTimeout(30);
      await page.screenshot({ path: path.join(dir, String(i).padStart(4, '0') + '.jpg'), type: 'jpeg', quality: 92 });
    }
    console.log('sequence', name, n, 'frames');
  }

  // The map's time slider, from HB 2014 to the pinned date; the caption text is saved for the big-type composite.
  if (want('seq_map')) {
    await go(page, site('/map'));
    await page.waitForSelector('.scrub input[type=range]');
    const today = await page.$eval('.scrub input[type=range]', el => +el.value);
    const dir = path.join(OUT, 'seq_map'); fs.mkdirSync(dir, { recursive: true });
    const svg = await page.$('#bigMap svg');
    const n = 6 * 20, caps = [];
    for (let i = 0; i < n; i++) {
      const v = Math.round(today * ease(i / (n - 1)));
      await page.$eval('.scrub input[type=range]', (el, val) => { el.value = val; el.dispatchEvent(new Event('input', { bubbles: true })); }, v);
      await page.waitForTimeout(40);
      await svg.screenshot({ path: path.join(dir, String(i).padStart(4, '0') + '.jpg'), type: 'jpeg', quality: 92 });
      caps.push(await page.$eval('.scrub-cap', el => ({ label: (el.querySelector('b') || {}).innerText || '', text: (el.querySelector('span') || {}).innerText || '' })));
    }
    fs.writeFileSync(path.join(dir, 'captions.json'), JSON.stringify(caps));
    console.log('sequence seq_map', n, 'frames');
  }

  for (const [name, url, sel] of GITHUB) {
    if (!want(name)) continue;
    await go(page, url);
    if (sel) await scrollTo(page, sel);
    await page.screenshot({ path: path.join(OUT, name + '.png') });
    console.log('still', name);
  }

  const ph = await (await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true, colorScheme: 'dark' })).newPage();
  for (const [name, url] of PHONE) {
    if (!want(name)) continue;
    await go(ph, url);
    await ph.screenshot({ path: path.join(OUT, name + '.png') });
    console.log('phone', name);
  }

  await b.close();
})();
