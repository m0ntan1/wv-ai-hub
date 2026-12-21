// Renders the Road So Far art with the pre-installed Playwright.
//   python3 assets/scripts/series_art/make_hero.py . /tmp/series-hero.html
//   node assets/scripts/series_art/shot.js /tmp/series-hero.html 1800 720 /tmp/series-hero.png
//   (then convert to assets/series-hero-v1.webp, quality 86)
//   node assets/scripts/series_art/shot.js "$PWD/assets/scripts/series_art/share-card.html?l=og" 1200 630 assets/og-series-v1.png
//   (?l=sq 1080x1080 and ?l=v 1080x1350 give the feed-post sizes)
// When the art changes, bump the file names (v2...) in assets/js/views/series.js and tools/build_pages.py (CARDS).
const { chromium } = require('playwright');
(async () => {
  const [src, w, h, out] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: +w, height: +h } });
  await p.goto('file://' + src);
  await p.evaluate(() => document.fonts.ready);
  await p.waitForTimeout(300);
  await p.screenshot({ path: out });
  await b.close();
})();
