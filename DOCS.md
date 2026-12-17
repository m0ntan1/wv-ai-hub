# WV AI Hub: How the site works

This file covers the architecture and the data formats. For the update routine (sources, cadence, checklists, verification rules), see [`docs/update-plan.md`](docs/update-plan.md).

## Architecture

A static site with no build step and no backend. `index.html` is a small shell. Everything you see is rendered in the browser by ES modules from JSON files in `data/`.

```
index.html                 Shell: <head> SEO, header/nav, footer, mobile tab bar. Loads assets/js/main.js.
assets/css/watch.css       All styles. Themes: "ink" (dark, default) and "news" (light newsprint; also the print style).
assets/js/
  main.js                  Boot: loads data, renders header and ticker, hash router, theme and Receipts-mode toggles.
  data.js                  Fetches data/*.json once; builds lookups (projects by id, counties, upcoming events, docket "next" dates).
  lib.js                   Helpers: escaping, dates (with ?today= override), status and event vocab, stamps, ⚠ Verify chips, .ics export.
  map.js                   SVG map: 55 counties, state border, projects, transmission lines, upcoming-date badges, time slider.
  parts.js                 Shared markup: countdown chips, event cards and rows, docket cards, project cards, standing meetings.
  views/front.js           /            masthead, countdowns, headline numbers, desk log, map, "this week near you", docket strip, projects
  views/project.js         /projects/:id case file: facts, scale art, timeline, permits and cases, people and connections, take part, receipts
  views/docket.js          /cases        stage board (not yet filed → open → briefing → awaiting decision → decided)
  views/calendar.js        /calendar    agenda and month views, filters, .ics, standing meetings
  views/people.js          /people      connections web (deterministic force layout) and directory
  views/county.js          /counties, /counties/:slug   county index and printable field sheet
  views/misc.js            /projects, /map, /receipts, 404
  views/hubs.js            /hubs: reference page of hub stories, tagged by place and topic (filters live in the URL); no menu item, linked from /news
  views/contact.js         /contact     contact form (Netlify Forms; the hidden copy in index.html registers it at deploy)
  views/news.js            /news        one feed: outside headlines plus our desk log, Rook's Reads and dated hub stories, each marked by type
                                        (label + color); filters by type, project, outlet, search (in the URL). Also the front-page news helpers.
  views/session.js         /session/:year  legislative session play-by-play: bill scoreboard and a running log back to day one
data/*.json                The content. Edit these to update the site.
calendar.ics, feed.json    Built by tools/build_feeds.py from data/.
assets/qr/*.svg            County-sheet QR codes, built by tools/build_feeds.py.
tools/check.py             Validator: run before every publish.
tools/build_feeds.py       Builds calendar.ics, feed.json, rook.xml, podcast.xml (WV AI Hubcast), QR codes. Runs at deploy too.
podcast.xml, assets/podcast-cover-v3.jpg  The podcast feed and its 3000x3000 show art (when the art changes, save it under a new file name and update tools/build_feeds.py and tools/build_pages.py: directories cache art by address; the old podcast-cover.jpg stays for old links). The /podcast page (assets/js/views/podcast.js) shows a button per directory once its link is in data/meta.json podcast.links. Episodes are dated 6 a.m. Eastern; plain-text transcripts are written beside each MP3 at deploy. Owner email for Apple/Spotify: data/meta.json podcast.owner_email.
data/series.json, audio/rsf/              Series episodes (The Road So Far): longer numbered pieces at /series/<id>, in the same podcast feed.
                                         Add one from an approved draft with tools/series_add.py (see its header); the MP3, its .voice.json and
                                         .script.md go in audio/rsf/ under the episode id. An episode shows only with "approved" set (the editor's call).
tools/build_geo.py         Builds data/geo.json from Census-derived county GeoJSON (run once; rerun only to change the boundaries).
tools/fetch_filings.py     Money Desk collector: SEC EDGAR filings and figures plus FRED indicators -> data/filings.json (needs SEC_USER_AGENT).
tools/voice_read.py        Voices a cleared Rook's Read from its spoken script with ElevenLabs eleven_v4, checks each section by transcript, mixes the show music from assets/audio/music/ (needs ELEVENLABS_API_KEY, ROOK_VOICE_ID, ffmpeg). --episode voices a standalone Hubcast script such as The Road So Far (Rook reads every section by default; "## name [Declan]" can pick Declan, Mercer or Piper).
tools/originality_check.py Mercer's originality pass on a Read: copied phrasing vs. source texts, quote limits, and quotes named aloud in the spoken script. Source texts and its report stay out of the repo (private ledger).
tools/suggest_content.py   Lists content suggestions due today (10, 3-5 and 1 day before an event, up to 7 after) for the daily suggestions task. Reads data/ only.
tools/water_watch.py      Desk shift: diffs the governor's water and wastewater projects dashboard (public ArcGIS layer) week to week into private project files.
tools/ijdc_agenda.py      Desk shift: saves each monthly IJDC council agenda (only the current one is posted) and pulls applications and binding-commitment votes.
audio/rook/                Per Read: <id>.script.md (spoken script + fidelity table), <id>.mp3 (the audio), <id>.voice.json (voicing receipt).
tools/migrate/             One-time migration from the old single-file site (kept as a receipt).
research/                  Sourced dossier, calendar receipts, PSC watchlist, verification log and scripts.
design/                    Revamp proposal, concept board, screenshots.
docs/update-plan.md        How the site is kept current.
.claude/skills/            Project skills for the scheduled tasks: rooks-read (the daily Read) and makenomistakes (Mercer's audit).
```

### Routes
Real page paths (since PR 3): `/`, `/map`, `/projects`, `/projects/:id`, `/cases`, `/calendar`, `/people`, `/counties`, `/counties/:slug`, `/hubs`, `/receipts`, `/contact`, `/news`, `/money`, `/companies/:id`, `/reads`, `/reads/:id`, `/desk`, `/desk/rook`, `/desk/mercer`, `/session/2027` (`/session` forwards to the current session). The table is `PATHS` in `assets/js/main.js`.
Query strings work as usual: `/people?focus=bowles-rice`, `/calendar?county=Mason`, `/calendar?e=<event id>`, `/cases?body=psc`, `/contact?topic=correction&about=<project>`.
Old hash addresses (`/project/monarch`, `/docket`, `/rook/<id>`, and so on) forward to the real paths, so old links, bookmarks and printed QR codes keep working.

**Static pages for search engines.** `tools/build_pages.py` runs at deploy (`netlify.toml`) and writes one HTML file per page (`projects/monarch.html` and so on): a copy of `index.html` with that page's title, description, canonical address, share preview, structured data and key facts as plain text. The app draws the full page over it. These files are not committed (`.gitignore`); `assets/sitemap.xml` is, and lists every page. To preview locally, run `python3 -I tools/build_pages.py`, then serve the folder with a server that maps `/projects/monarch` to `projects/monarch.html` (Netlify does this itself). `tools/check.py` builds the pages into a temporary folder and checks titles, descriptions, canonicals and the sitemap.

**Follow feeds for each county and project.** `tools/build_follow.py` also runs at deploy and writes `feeds/counties/<slug>.ics|.xml` and `feeds/projects/<id>.ics|.xml`, which the Follow box on each county and project page links to. A county calendar holds events in that county plus statewide dates and PSC steps for any project or power line that crosses it; local events elsewhere on a line stay in their own county. RSS carries the desk-log entries for the same projects and lines. Standing commission meetings appear only when their record has a confirmed `schedule` (see data/standing.json below). Not committed; the shared calendar and RSS code lives in `tools/feedlib.py`, used by `build_feeds.py` too. `tools/check.py` confirms every county and project page has both files and that each reads back.

### Contact form
`/contact` posts to Netlify Forms (form name `contact`). Netlify finds the form by reading the hidden copy at the bottom of `index.html` when it deploys, so if you add or rename a field, change both places. Submissions land in the Netlify dashboard under Forms, behind Akismet spam filtering and a honeypot field. To get them by email, add a notification there (Forms > Submission notifications); the address stays private to Netlify.

### Email waitlist form
The front page's Get notifications box posts to a second Netlify form, `waitlist` (fields: `want` checkboxes, `counties`, `email`), registered by its own hidden copy in `index.html`. Email is not running yet, so this only collects addresses and what each reader would like. Promise on the page: one message when email starts, asking them to confirm, and deletion on request. Code: `assets/js/views/notify.js`. Layout (Dec 2026): email row first with optional topic pills (the counties box opens when County updates is ticked), then the no-sign-up feeds as a row of buttons. To get each signup by email, add a notification in Netlify (Forms > waitlist > Submission notifications) to info@wvaihub.com.

### Session play-by-play
`data/session-<year>.json` feeds `/session/<year>`: a board of tracked bills (`bills`, each with a `stage` from `introduced` to `law`, and `out` when it died or was vetoed) and an append-only `log`, one entry per thing that happened, with the time the Legislature recorded (`at`, Eastern; date only when no time is known), the `kind`, the `bill`, a `tally` on floor votes, and a source. The checker refuses an entry without a source, a floor vote without a tally, and any change to an entry already on `main` (fix one with a `note` entry that `corrects` it). `tools/build_follow.py` writes its RSS feed to `feeds/session/<year>.xml`. The session desk task fills it; the full format and routine are in `docs/session-mode-2027.md`.

### Corrections list
`data/corrections.json` feeds the Corrections section on `/receipts`. Newest first is not required (the page sorts). Each item: `d` (date fixed), `what`, optional `link` (site path) and `log` (anchor in the verification log).
Links from the old one-page site (`#projects`, `#docket`, `#calendar`, `#people`, `#proj-<id>`, `#sec-<city>`) redirect to their new homes.

### Wording that goes stale
Text that says "expected", "planned", "coming soon" or names a future date goes out of date quietly, so `tools/check.py` watches it three ways:
- **`reviewBy`**: any record in `projects`, `docket`, `events`, `people`, `hubs` or `companies` (a project, a timeline item, a fact, a hub story) may carry `"reviewBy": "YYYY-MM-DD"` and an optional `"reviewWhy"`. Once the date arrives, the checker warns. Add one whenever you write "expected", "planned" or "will". Clear it by rewriting the text and removing or moving the date.
- **Text dates**: the checker warns when "expected", "planned", "will", "due", "on or about" and similar words come shortly before a date that has passed (`Nov 16, 2026`, `November 2026`, `early 2027` counts until Apr 30, `summer 2027` until Sep 22, `by 2028` until Dec 31). It also warns about "later this year", "next month" and similar words in a record whose own date `d` is more than 30 days old. Put `"noReview": true` on a record (it covers everything inside it) to silence a false alarm. Source fields, `verify` notes, `desk.json` and Reads are never scanned: dated records are not rewritten.
- **`data/provisional.json`**: a list of placeholder copy that lives in code, each entry `{id, file, match, trigger, owner, reviewBy}`. A dashed "planned" chip (`class="fut"`) or "coming soon" in `assets/js` or `index.html` with no entry fails the build. The checker warns when an entry's `reviewBy` arrives, and when its `match` text is gone from the file (delete the entry then).

### Time travel
Add `?today=YYYY-MM-DD` to any address (for example `/?today=2027-03-01`) to see the site as of another day. Countdowns, past/upcoming events, and the checker's warnings all follow it. Use it to test updates and to check what readers will see next week.

### Run locally
```bash
python3 -m http.server 8000
```
Then open `http://localhost:8000`. Opening `index.html` directly from disk won't work, because the browser blocks module and JSON loading from `file://`.

---

## Data formats

All dates are `YYYY-MM-DD`, or `YYYY-MM` / `YYYY` when only the month or year is known. Times are 24-hour `HH:MM`, US Eastern. A **source** is always `{ "label": "...", "url": "https://..." }`.

### `projects.json`
| Field | Notes |
|---|---|
| `id`, `short`, `name` | `id` is used in URLs (`/projects/monarch`) and every cross-reference |
| `status` | `construction` · `paused` (construction started, then stopped for now) · `certified` · `contested` · `proposed` · `rumored` · `grid` · `operating` (editorial; `operating` is existing compute such as federal data centers and running bitcoin mines, shown with a small muted marker; see the update plan) |
| `kind` | Optional. `bitcoin` marks a bitcoin mine (small ₿ on the map) |
| `place`, `counties[]` | Display place, and county names exactly as in `geo.json` |
| `lat`, `lng` | Town or road level. The checker confirms the point falls in a listed county |
| `developer`, `facts[]` | Facts are `{k, v}` with optional `verify` (a reason; shows ⚠ Verify) |
| `latest` | `{d, t}`: the most recent development, as display text |
| `history[]` | `{d, status, t}` in date order. **Drives the map's time slider.** The last entry should match `status` |
| `timeline[]` | `{d, t, kind, src, next?, verify?}`. `kind` colors the dot (certified, violation, court, permit, hearing, psc, redaction, protest, money, company, community, government, media, context). `next: true` marks the pending step |
| `scale` | Optional dot art: `{n, unit, color, caption, src, extra?, big?, bars?}` |
| `redactions[]` | Optional `{label, why, src}`, only where information is actually withheld |
| `sources[]`, `checked`, `verify?` | Sources for the facts, the date they were last confirmed, and an optional project-level flag |

### `docket.json`
`{id, body, title, where, case, pscCaseId?, status, stage, stamp, tone, summary, projects[], counties[], next?, sources[], verify?, checked}`

- `pscCaseId` (PSC cases only): the PSC's own numeric case id, the `CaseID=` in its case-page address. When set, the card and the project page's "Case numbers" box link to the PSC case page and its full activity list (every filing).
- `body`: `courts` · `psc` · `dep` · `legislature`
- `stage`: `prefiling` · `open` · `briefing` · `awaiting` · `closed`
- `stamp` is the short rubber-stamp text; `tone` picks its color (`alarm`, `cyan`, `legal`, `signal`, `ok`, `grid`, `dim`)
- `next`: `{t, d, verify?}`. The front page and county sheets read it; the checker warns once `d` has passed
- `summary` may contain `<strong>` for names
- `checked` means **confirmed against its sources** on that date. Set it whenever you re-check a card, even if nothing changed.

#### Case cards: Updated, Checked, Needs update
Each card on `/cases` is a collapsed `<details>` (open on a project's own page). Under the heading it shows:
- **Updated**: the last day the card's content changed. Nobody edits this. `tools/changes.py` works it out from git history at deploy and writes `data/changes.json` (not committed). A change to `checked` alone doesn't count. A card that hasn't changed since the oldest commit the build can see shows only "Checked".
- **Checked**: the `checked` field.
- **Needs update**: computed in the reader's browser by `needsUpdate()` in `assets/js/lib.js`, shown only when a rule fires:
  - the `next.d` date has passed (a `YYYY-MM` date passes when that month ends): "Next step was due …; update pending."
  - `checked` is more than 20 days old: "Not re-checked in N days." Project pages show the same line under Receipts (20 days; 180 for sites already operating).
  - `verify` is open: "One part not confirmed yet."
  Decided cases (`stage: closed`) skip the first two. Every case not closed needs a `next` with text `t`; leave `d` blank when no date is set, and say so in `t`. `tools/check.py` uses the same rules but warns the runs at 10 days (`--stale-days`), ten days before readers see it. Nothing waits longer than 30 days (`--max-stale-days`): sites already operating, Money roster companies and People entries all warn at 30, and an operating site's page shows the reader line at 30 too. Past 30 days the warning changes to `FLAG: EDITORIAL REVIEW`: the runs stop carrying the record quietly and put it in front of the editor under "Needs your call". It also warns when a dated event is `--event-window` days away (3) and the event's project, or an open case card tied to it, was last checked before that window: re-check before the meeting, not after. An event with no `project` stands for every project in its county. Change the rules in both places.

### `events.json`
`{id, date, end?, start?, endt?, type, title, desc?, venue?, address?, virtual?, county, host?, how?, project?, sources[], flag?, approx?, tbd?, label?}`
- `type`: `hearing` · `psc` · `court` · `legislature` · `protest` · `community` · `government` · `developer`
- `tbd: true` = pending with no date. `approx: true` = date is a month or estimate (left out of .ics). `flag` = ⚠ Verify reason
- `county`: a county name or `Statewide`

### `standing.json`
`{body, county, rule, where, next?, projects[], url, verify?, note?, checked}`. `rule` is the published schedule in plain words. `next` is a one-off posted date that should be confirmed or cleared every shift. `checked` is the date the schedule was last confirmed against `url` or the note's source; `tools/check.py` sends it to the editor past 30 days, like every other record.

`schedule?` is the same rule in machine form, for the county calendars: `[{day: "MO".."SU", time: "HH:MM", nth?: [1-5 or -1 for last], except?: [...]}]`. Example (Preston): `[{day: "TU", time: "09:30", except: [-1]}, {day: "TU", time: "18:00", nth: [-1]}]` means every Tuesday at 9:30 a.m. except the last one, which is at 6 p.m. Only give a meeting a `schedule` when its rule is confirmed (no `verify`). `tools/build_follow.py` turns it into dated "(regular meeting)" entries for the next 91 days in that county's calendar, each with a note to check the agenda. Every deploy moves the window forward, so subscribers keep getting dates. When a rule changes, update `rule` and `schedule` together. `skip?: ["YYYY-MM-DD"]` drops dates the county has posted as cancelled (holiday weeks), and `extra?: [{date, time, title?}]` adds posted special or moved meetings (such as the January statutory meeting); each needs a source in `note`. Clear past entries in the January re-check.

### `people.json`
`{id, group, name, role, projects[], sources[], checked}`. `role` may contain simple HTML (links), so only the editor writes it. `group` is one of: Companies & Counsel, Residents & Organizations, State Government, Legislators, Counties & Courts, Journalists (groups show in the order they first appear in the file). `checked` is the date the role was last confirmed; `tools/check.py` warns after 30 days (`--people-stale-days`) and sends it to the editor past that. A named private person needs a source showing they chose to be public (`docs/update-plan.md`, rule 4).

### `network.json`
`{nodes: [{id, label, kind, sub?, project?}], edges: [{a, b, label, src, note?}], checked}`. `checked` is the date the edges were last confirmed against their `src`; `tools/check.py` sends the graph to the editor past 30 days.
- `kind`: `person` · `firm` · `company` · `project` · `case` · `group` · `law`
- Edges read left to right: `a` + `label` + `b` (for example: Peter Markham, "attorney at", Bowles Rice). **Every edge needs `src`.**

### Other files
- `lines.json`: transmission corridors `{id, name, short, note, pts[[lng,lat]], appears, appears_note, counties[], sources[]}`
- `desk.json`: dated desk log for the ticker, front page, and feed `{d, t, project?, src}`
- `hubs.json`: the "other AI story" feed. Hubs are the place list: `{id, name, label, tag, region, county, pop?, major, lat?, lng?, stories[]}`. Each story: `{title, html, sources[], d, dnote?, place, county, region, topics[]}`. `d` is the date of the story's newest dated source (YYYY, YYYY-MM or YYYY-MM-DD), or null with a `dnote` saying why (a profile page). `place` is a hub id, `"statewide"` for laws and programs that apply everywhere, or null for a county with no hub. `county` is a county name or null. `region` is the hub's region, `"Statewide"`, or one of `meta.hubRegions`. `topics` come from `meta.hubTopics`. Stories stay nested under the hub they were first filed in; `place` is what the feed uses. A story's `title` must match its Receipts row (`tools/check.py` fails the build if not). Feed URLs: `/hubs?topic=research,grants&county=Cabell&sort=place&q=text` (`place`, `county`, or `region` takes one value)
- `receipts.json`: results of the Nov 2026 verification pass (`rows[]` with `sec`, `title`, `status`, `urls`, `note`). `checked` is the date of that pass; `updated` is the date rows were last added. Every calendar entry needs a row with `sec` "event" and the entry's title (`tools/check.py` warns if not)
- `news.json`: built by `tools/fetch_news.py`; don't edit by hand. `{updated, sources[], items[{id, d, title, url, source, summary, projects[], energy?, via, seen, story}]}`. `energy: true` marks the energy side of the beat (coal, gas, plants, utilities, PJM); the News page shows it as an Energy tag. `story` groups coverage of the same story (the item whose `id` equals `story` leads)
- `news-sources.json`: the collector's settings: `feeds` (outlet RSS), `searches` (Bing News RSS, whose links are unwrapped to the publisher, and Google News RSS limited to one outlet with `site:`, whose links redirect through news.google.com; `wvOutlet: true` means a West Virginia outlet, so its items need not name the state), `match` (beat terms), `energyMatch` (energy-side terms; matching items are kept and tagged `energy`), `wv` (West Virginia terms; all 55 county names are added automatically), `projects` (tagging words per project), `preferred` and `syndicators` (which copy leads a story), and `block` (URLs, hosts, or phrases to drop)
- `companies.json`: the Money Desk roster, hand-curated. `trendRule {pct, quarters}` (a trend arrow shows only after that many quarters in a row at least pct% above or below a year earlier), `tranches[]` (the four sections), `signals[]` (industry indicators: `kind` is `capex`, `fred` with a FRED series id, or `link`), `secSearch[]` (EDGAR full-text phrases, each tied to a project), and `companies[]`: `{id, name, tranche, also[]?, group?, listing (public, ipo, private, foreign, public-body), ticker?, exchange?, sec.cik? (10 digits), hq?, projects[], node? (people-web id), parent?, tie, sources[], facts[{k, v}]? with factsAsOf, risks[]?, catalysts[{t, d?, approx?, src, verify?}]? (events or open questions that could move the company or its projects; dated ones also go on the calendar and in calendar.ics unless approx), docket[]? (docket ids that concern the company beyond its projects; their dated next steps become catalysts automatically), unknown? (what isn't public), irUrl?, verify?, conflict?, selfConflict?, health {status: pending, stable, watch, stressed, nodata, or na; why; approved}, checked}`
- `filings.json`: built by `tools/fetch_filings.py`; don't edit by hand. `sec.<company id>` has `{cik, name, tickers, exchanges, filings[{form, d, accn, doc, period?, items[]?}], metrics{revenue, netIncome, capex: {concept, q[], fy[], ytd}; cash, debt: {concept, v, end, accn, form}}, factsFrom, factsChecked}`; `search.<phrase>` has `{total, hits[]}`; `fred.<series>` has `{last, yearAgo, monthly[[YYYY-MM, value]]}`. A quarter marked `derived` is a year-to-date figure minus the previous one
- `reads.json`: Rook's Reads, newest first. `{id, d, title, body[] (plain-text paragraphs with [n] markers), sources[{n, label, url}], companies[], projects[], counties[]?, anthropic, audio, mercer{status, d, tier, audit, duties{1..4}, notes}}`. The site shows only Reads whose `mercer.status` is `CLEARED`. Written by the daily desk task (`.claude/skills/rooks-read/SKILL.md`)
- `articles.json` (optional until the first one): catch-up articles drafted after the editor approves a content suggestion. `{id, d, kind: "catchup", title, counties[], projects[], event?, body[] (plain text with [n] markers), sources[{n, label, url}], checked, audit?}`. `checked` is the YYYY-MM-DD date of the audit; `audit` is the makenomistakes result line. 150 to 400 words. The site lists them in the news feed and on the county page once the news-feed change lands. Written by `.claude/skills/content-suggestions/SKILL.md`
- `articles.json`, `kind: "longform"`: our longer pieces, each with its own page at `/stories/<id>` (list at `/stories`; `assets/js/views/stories.js`, static pages from `tools/build_pages.py`). Same fields plus `dek` (one-line summary, required). 500 to 1,500 words. A body paragraph that starts with `## ` is a subhead. The news feed shows the title and dek with a "Long read" label
- `meta.json`: `updated` (bump every shift), site URLs, and the Hubs feed's published lists: `hubTopics[{id, label}]` and `hubRegions[]` (`tools/check.py` rejects any story that uses a topic or region not listed here)
- `geo.json`: 55 county outlines and the state border (from the U.S. Census Bureau, via plotly/datasets). Built by `tools/build_geo.py`
- `wv-outline.json`: ordered border ring used by the image scripts in `assets/scripts/`
