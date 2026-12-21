// Renders the Road So Far art with the pre-installed Playwright.
//   The /series hero is the share card drawn at 2x (deviceScaleFactor 2), saved as assets/series-hero-v2.webp, quality 88.
//   node assets/scripts/series_art/shot.js "$PWD/assets/scripts/series_art/share-card.html?l=og" 1200 630 assets/og-series-v1.png
//   (?l=sq 1080x1080 and ?l=v 1080x1350 give the feed-post sizes)
// When the art changes, bump the file names (v2...) in assets/js/views/series.js and tools/build_pages.py (CARDS).
const { chromium } = require('playwright');
(async () => {
  const [src, w, h, out] = process.argv.slice(2);  // optional 5th arg: scale (2 for the hero)
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: +(process.argv[6] || 1) });
  await p.goto('file://' + src);
  await p.evaluate(() => document.fonts.ready);
  await p.waitForTimeout(300);
  await p.screenshot({ path: out });
  await b.close();
})();
