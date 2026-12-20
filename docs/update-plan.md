# WV AI Watch: Update Plan

> Iteration 4 · Dec 2, 2026 (corrects the news cadence, the models (Opus 5.5 for both tasks), where the tasks live, branch names and the SEC status to match what actually runs; adds the session-mode daily task plan). Iteration 3 · Nov 3, 2026 added the Money Desk: SEC filings, the Money tab, and Rook's Read. A plan for keeping the site current and honest. It covers who does what, how often, from which sources, with which tools, and where the line is on claims.

## The goal in one paragraph
The site is only useful if its dates are right this week. Countdown chips, the "next" step on every docket card, and the county sheets all go stale fast. The plan is a short **weekly desk shift** (about 60–90 minutes) driven by a checker script that prints a to-do list, plus **same-day updates** for the handful of events that change the story. Automation drafts the work and a person approves it. Nothing publishes without a source.

## How it all fits together

**Several times a day, the news refreshes itself.** A GitHub job, scheduled every three hours but in practice run by GitHub two or three times a day (see 1b in section 5), (`.github/workflows/news.yml`) runs `tools/fetch_news.py`. It reads 15 West Virginia outlet feeds, Google News searches limited to the Gazette-Mail, Herald-Dispatch and WV News (their own feeds refuse automated requests), and targeted Bing News searches, and keeps only stories that are about this beat and mention West Virginia. The beat includes the energy side (coal and the miners, gas, power plants, utilities and rates, PJM); those stories are tagged Energy. It tags each story with the projects it names and groups coverage of the same story under one lead headline. If anything is new, it commits `data/news.json` to `main`, and Netlify republishes the site within seconds. The front page's "In the news" section, the News page, and each case file's news section update without anyone touching them. No AI model is involved and it costs nothing. Every headline is labeled as the outlet's own words, unchecked.

**In the same job, the money data refreshes.** `tools/fetch_filings.py` reads SEC EDGAR for every company on the Money tab's roster (`data/companies.json`): new filings, plus revenue, net income, capital spending, cash, and debt from each company's structured (XBRL) data. It also runs EDGAR full-text searches for filings that name a West Virginia project, and pulls the Henry Hub gas price, the federal funds rate, and the 10-year Treasury yield from the Federal Reserve's FRED database. It writes `data/filings.json` only when something changed. The SEC requires automated readers to identify themselves, so the job reads a contact from the `SEC_USER_AGENT` repository secret; the contact is never written to the repository or the site. Without the secret, it skips the SEC and keeps the old data. Headlines and filings are the only parts of the site that publish without a person.

**Every weekday at about 9 a.m. Eastern (9:03, after the 8 a.m. swarm review), Rook drafts the day's Read.** The scheduled task "WV AI Watch: Rook's Read (daily draft PR)" starts a fresh session on Opus 5.5 (the wvaihub Project's default) that follows `.claude/skills/rooks-read/SKILL.md`. Rook Calloway (an AI persona) reads the past day's headlines and filings and the site's own records, and writes up to 850 words, fewer on a quiet day, with a numbered source for every fact. The same pull request carries the site updates drawn from that morning's swarm timeline rows (skill step 1c), and the run ends with a short morning briefing for the editor (step 8). Then Mercer Lang (also a persona) reviews it: his makenomistakes audit at the Heavy tier, with an independent subagent, and his four duties (source authority, quotes, not-investment-advice framing, and fair comment). He stamps it CLEARED, CONDITIONAL (fixed and re-checked in the same run), or HOLD. The draft arrives as a pull request with Mercer's review and any proposed health-read changes. **Nothing publishes until you merge it**, and the site never shows a Read that isn't CLEARED.

**Every Monday at 5:43 a.m. Eastern, a fresh session does the verified work.** The scheduled task "WV AI Watch: weekly desk shift (draft PR)" starts a fresh session on Opus 5.5 (the wvaihub Project's default), with this repository attached and the Project's Gmail and Firecrawl connectors. It reads this plan and `DOCS.md` and works on its own branch. It runs `tools/check.py` first, and the warnings are its to-do list: docket deadlines that have passed, records not re-checked in 45 days, open ⚠ Verify items, and one-off county meeting dates. Then it works through the sources:
- **PSC emails:** your case-subscription digests from the past eight days. It moves docket cards, adds hearings and deadlines, and cites the PSC document link for each change.
- **News:** the headlines the news job gathered that week. It opens each story worth keeping, confirms it, and turns it into a desk-log entry or a project timeline entry with that article as the source.
- **Official pages:** DEP notices, the Legislature's schedule, and the 17 county agenda pages, for new dates.
- **Water dashboard:** the governor's water and wastewater projects data, diffed week to week (`tools/water_watch.py`, step 4 in section 2).

To keep costs down it reads pages with the built-in web fetch first. It uses Firecrawl only for pages that block plain fetching, need JavaScript, or are PDFs, with a hard cap of 50 Firecrawl calls a run (lowered from 100 by the editor, Dec 8, 2026, to cut cost; it was raised from 25 on Dec 7 for Mercer's background checks). If Firecrawl is out of credits, it carries on without it and says so. PSC facts come from your emails. **The Monday shift reads with a plain named request first, then the ordinary fetch tool for pages that refuse it** (editor, Dec 7, 2026, raising the caps; the Dec 7 refusal was of a read method that has since been dropped). If the session's permission check still refuses a page, list it in the pull request instead.

It marks what it re-confirmed, runs the checker until there are no errors, and rebuilds the calendar feed and county QR codes. Before anything goes out, it runs **Mercer's makenomistakes audit** (`.claude/skills/makenomistakes`, from [m0ntan1.com](https://m0ntan1.com/skills/makenomistakes)) at the Heavy tier. Every changed fact is re-checked against its source and marked CONFIRMED, CONTRADICTED, or UNVERIFIABLE, and a fresh subagent with no memory of the run audits the work independently. Contradicted facts are fixed before the pull request opens. Unverifiable ones are listed, never buried. Then it opens a pull request titled "Desk shift: week of …" that lists every change with its source and ends with Mercer's audit footer.

It is fenced in by the rules in section 4. It cannot change a project's status, add connections to the people web, or add anything about a named private person; those go into a "Needs your call" list with its suggestion and source. A new docket card for a newly subscribed PSC case also goes under "Needs your call". It never merges. If nothing changed, it opens no pull request and says so.

**Wording that goes stale.** `tools/check.py` also warns about text that has outlived its date: a record whose `reviewBy` date has arrived, an "expected", "planned" or "will" line whose date has passed, and "later this year" style words in a story more than 30 days old. When the shift has a source for what actually happened, it rewrites that record's text and cites the source. When it has none, it leaves the text and lists the item under "Needs your call". It never rewrites a desk-log entry or a Read, which are dated records: it adds a newer entry instead. Warnings from `data/provisional.json` are about copy in the site code, which the shift does not edit, so they also go under "Needs your call". When it writes new "expected" or "planned" text itself, it adds a `reviewBy` date to that record.

**The pull request is where you come in.** As soon as it opens, GitHub runs the data check again as a second gate, and Netlify builds a preview: a full working copy of the site with the changes applied, at its own link. You read the change list, click through the preview, decide the "Needs your call" items, and merge. Netlify publishes to wvaihub.com in about 20 seconds, and everything downstream updates at once: the countdowns, the docket board, the county sheets, the `calendar.ics` that subscribers' calendars pull about twice a day, and `feed.json`. What used to be a 60–90 minute shift becomes a 15–30 minute review.

**Between Mondays, big moments don't wait.** A PSC order, a permit decision, a court ruling, a new certification, or a hearing announced on short notice gets a same-day update. Either ask Claude in a session to draft it, or edit the data yourself. It goes through the same pull request, check, preview, and merge path. Tips and corrections from readers come in through the contact form (`/contact`). They collect in the Netlify dashboard under Forms, or in your inbox if you turn on Netlify's email notifications. Anything you act on goes through that same path, and corrections are logged publicly.

**On a slower rhythm:**
- **Monthly:** a link check (`tools/check.py --links`) to replace dead sources, a pass at every ⚠ Verify item, and a look at the county meeting schedules.
- **Every quarter:** a full verification pass like the November one, including a People pass: confirm every role on `/people` still holds (titles change with elections and the January reorganization) and update each entry's `checked` date.
- **During the legislative session (Jan 13 – Mar 13, 2027):** bill tracking needs to be daily, which the weekly task doesn't cover. The proposed answer is a temporary daily task for those two months, drafted in [`docs/session-mode-2027.md`](session-mode-2027.md) and waiting on your approval.

**When something breaks, it fails loudly or harmlessly:**
- **A dead outlet feed** gets skipped; the news job keeps running.
- **A failed news run:** GitHub emails you, and the checker warns when headlines are more than a week old.
- **No Gmail or no Firecrawl credits:** the Monday task says so at the top of its pull request and does what it can without them. Each pull request reports "Firecrawl calls used: N of 50".
- **No pull request on a Monday** means either nothing changed (its summary says so) or the run failed.
- **An off-topic headline** goes on the `block` list in `data/news-sources.json` and never comes back.

---

## 1. Where updates come from

| Source | Feeds | How to get it | How often |
|---|---|---|---|
| **PSC Case Subscription emails** for 26-0075 (MARL), 26-0108 (Fort Martin), 25-0450 (FRR), 25-0857 (IRP), 26-0633 (capacity rule), 24-0611 (large-load tariff), FP Valley Link 26A | `docket.json` (stage, stamp, next), `events.json` (hearings, deadlines), `desk.json` | Gmail digests, already subscribed. See `research/psc-subscription-watchlist.md` for the full list and tiers | Weekly. Same day for an order or decision |
| **DEP public notices** (air permits R14-0042 Monarch, the Google Buffalo application, Ridgeline; stormwater; enforcement) | `docket.json`, `events.json` (hearings, comment deadlines), project `timeline` | DEP DAQ public notice page and DEP news releases | Weekly |
| **Legislature** (interim schedules and agendas; 2027 bills to repeal or amend HB 2014) | `events.json`, `docket.json` (legislature) | wvlegislature.gov interim schedule and bill status pages | Weekly. **Daily during the session, Jan 13–Mar 13, 2027** |
| **Courts** (Barks v. Silicon Foundation; Ridgeline appeals being refiled; new EPCRA suits in Mingo) | `docket.json`, project `timeline` | Court reporting by the reporters below, plus counsel's public updates (WVHC, Appalachian Mountain Advocates) | Every two weeks, or on news |
| **County commissions** (17 bodies in 14 counties) | `standing.json` (`next`), `events.json` (any data-center agenda item) | The agenda link stored on each record in `standing.json` | Weekly |
| **Governor / Commerce** (certifications, the Data Center Advisory Council) | New projects, `history`, `timeline` | governor.wv.gov releases | On news |
| **News aggregator** (`tools/fetch_news.py`): outlet feeds plus Google News and Bing News searches, filtered to this beat (data centers, and the energy side tagged Energy) and grouped by story | `news.json` (front page "In the news", `/news`, case files) | Automatic: just run the script | Each shift, or on a schedule (see section 5) |
| **Reporters and outlets**: Mike Tony (Gazette-Mail), Chris Schulz and Curtis Tate (WVPB), Brad McElhinny (MetroNews), Dan Parks (Country Roads News), Steve Pearson (Observer), WV Watch, Mountain State Spotlight, Valley North Record | `desk.json`, project `latest` and `timeline` | One Google Alert per project name and docket number, delivered as RSS | Weekly |
| **Community groups**: Tucker United, Mason WV United, Putnam United, WVDCAP, Stop Valley Link, WV CAG | `events.json` (town halls, protests) | Their sites and public event pages | Weekly |
| **Developers** (Valley Link open houses, Nscale) | `events.json`, labeled `developer` | Developer sites | Weekly |

### 1a. PSC case subscriptions: what's covered and what to add

The PSC emails are the backbone of the docket. Since Dec 6, 2026 runs can also read the PSC website directly (rule 11), but the emails are still how the site learns a case moved. Anything you are not subscribed to, the site may miss.

**Covered now.** As of Nov 3, 2026 there is one subscription, "Maidsville / Fort Martin CPCN". Its digests carry these cases:

| Case | What it is |
|---|---|
| 26-0075-E-CN | MARL 500 kV line (NextEra) |
| 26-0108-E-CN | Fort Martin / "Maidsville Energy Center" gas plant (Mon Power / Potomac Edison) |
| 25-0450-E-GI | PJM capacity market / AEP "FRR" investigation |
| 25-0857-E-IRP | Mon Power / Potomac Edison resource plan |

**Add, in this order.** Full reasoning and sources are in `research/psc-subscription-watchlist.md`. These case numbers come from legal notices and news reporting because the PSC site was blocked, so confirm each one in Case Information before subscribing.

| Priority | Case | Why |
|---|---|---|
| 1 | **26-0633-E-GI** · HB 2014 generating-capacity rules | The PSC's own HB 2014 rulemaking; already on the docket board, but only through news |
| 1 | **FP Valley Link 26A** · Valley Link comment file | Holding file for protests. When Valley Link files its formal application, subscribe to the new `E-CN` number the same day |
| 1 | **25-0859-E-IRP** and **25-0860-E-IRP** · Appalachian Power and Wheeling Power resource plans | Where ApCo's forecast of up to 8,000 MW of new large load gets tested |
| 1 | **Data-center special contracts** (not filed yet) | FirstEnergy says it will serve data centers through special contracts needing PSC approval. If the subscription system allows criteria, add Mon Power, Potomac Edison, Appalachian Power, and Wheeling Power with keywords such as *special contract*, *data center*, *large load*, *microgrid* |
| 2 | **26-0508-E-42T** · Mon Power / Potomac Edison base-rate increase | Household-bill context; second step Jun 1, 2027 |
| 2 | **Mon Power 2026 ENEC** (look up the `26-xxxx-E-ENEC` number) and the next **ApCo ENEC** | Where PJM capacity costs, pushed up by data-center demand, reach bills |
| 3 | **26-0130-E-CN** · Mitchell plant cooling tower (optional) | Coal-plant life extension under HB 2014's policy |

**How to add one:** on psc.state.wv.us, go to **Case Information**, search the case number, open the case, and choose **Subscribe to Case**. Or use the "Modify" link in any digest email to edit your subscription criteria.

**What happens after you subscribe.** Nothing else needs setting up. The new case starts appearing in the daily digests, and the Monday task reads every digest from `docketnotify@psc.state.wv.us`. The first time it sees activity in a case with no card on the docket board, it drafts one, with the case number, stage, stamp, next date, and the PSC document link. It lists that card under "Needs your call", and you approve it when you merge. Also move the case into the "Already in your digests" table in the watchlist, so the record of what you follow stays current.

---

## 2. The weekly desk shift (Mondays)

The checker's warnings are the shift's to-do list. Run it first:

```bash
python3 -I tools/check.py
```

1. **Pull and check.** Read every WARN line: a docket "next" date that has passed, a record not re-checked in 10+ days (90 for operating sites, 45 for companies), a record tied to a meeting or hearing in the next 3 days that has not been re-checked since the window opened, an open ⚠ Verify, a "next posted" county meeting date that needs confirming.
2. **PSC.** Work through new digests. Move docket cards (`stage`, `stamp`, `next`), add hearings and deadlines to `events.json`, and add one `desk.json` line per real development.
3. **DEP and Legislature.** Add hearings and comment deadlines. Update permit cards.
4. **Counties.** Open the agenda link for each of the 17 standing meetings. Update or clear `next`. Any data-center item becomes an event.
   **Water dashboard.** Run `python3 -I tools/water_watch.py --out /mnt/project-files/wvaihub/water` (the Project's private files; if they aren't mounted, use a temp folder and say so in the PR). It reads the public data layer behind the governor's Water and Wastewater Projects Dashboard (WV Water Development Authority), never the app page, and writes `latest.md`: new projects, projects dropped from the public view, status moves, money changes over 10%, and Planning/Design projects unchanged for 60+ days by our own clock. Put the short version in the PR under "Water dashboard". A project in a county we cover that moves, or one tied to a data-center or power site, can become a desk item with the dashboard as the source. **The public data has no 60-day review dates:** write "unchanged on the dashboard for N days", never "missed its review" or "stalled". A dropped project is listed, never explained without a source.
   **IJDC agenda.** Then run `python3 -I tools/ijdc_agenda.py --out /mnt/project-files/wvaihub/water/ijdc --dashboard-state /mnt/project-files/wvaihub/water/state.json`. The Infrastructure and Jobs Development Council (wvinfrastructure.com; the old wvijdc.org domain is dead) posts only its current monthly agenda, with no archive and no minutes online, so this saves every agenda it sees and pulls each project line: new applications, binding-commitment votes, contingency use, requests received. It marks which ones the dashboard doesn't show yet and counts days since each binding-commitment vote. This is the real record behind the dashboard. Add "IJDC agenda" to the PR's Water dashboard section when there's a new agenda. The agenda shows votes, not outcomes: write "came up for a binding-commitment vote on <date>", not "was approved", unless a later agenda or another source confirms it.
   **Lobbyist register.** On the first Monday after each WV Ethics Commission activity-report deadline (Jan 15, May 15, Sept 15), and on the first Monday of January in odd-numbered years (every registration expires Dec 31 of even-numbered years), refresh the lobbyist register in the Project's private files (`/mnt/project-files/wvaihub/stakeholders/money/lobbyist-register.md`; its "Refresh procedure" has the steps). Open the latest Registered Lobbyists directory and Employers list on ethics.wv.gov, move anyone no longer listed to "Lapsed", and update each active row's newest activity report (period and link). Record name, clients, reporting period and filing link only: never phone numbers, emails or addresses. Public copy names a lobbyist by role ("a registered lobbyist for <company>") and links to the register; any change that would touch a public page goes under "Needs your call". If the private files aren't mounted, say so in the PR and skip this step.
5. **News sweep.** Run `python3 -I tools/fetch_news.py`, then read the new headlines on `/news`. Promote what matters into 3–5 desk items (with the story itself as the source), and add any off-topic URL or phrase to `block` in `data/news-sources.json`. Update `latest` on the projects that moved. Add timeline items, each with its own `src`.
6. **Stamp what you re-checked.** Set `checked` to today on every record you confirmed against its source, and bump `meta.updated` Don't add an "updated" date: the site works out when a case card last changed from git history. Readers see "Not re-checked in N days" on a case card or project page after 20 days, so clear the 10-day warnings first, oldest first, and the "before the event" warnings before anything else. **A stamp means you opened the source today.** Never set `checked` on a record whose source you did not open in this run; if you could not reach it (cap, block, time), leave the date alone and list the record under "Still stale" in the pull request with the reason. **30 days is the ceiling for every kind of record.** A checker line ending `FLAG: EDITORIAL REVIEW` means the record has gone past it: re-check it this run if you can, and if you cannot, put it under "Needs your call" with the record id, the date it was last checked, its source links and what blocked you, flagged for editorial review. Group them (one line per file is fine when many share a date) and never stamp one to make the line go away.
7. **Check again** until it reports 0 errors.
8. **Build the published files:**
   ```bash
   python3 -I tools/build_feeds.py
   ```
   This writes `calendar.ics`, `feed.json`, the county QR codes, and the sitemap.
9. **Preview:**
   ```bash
   python3 -m http.server 8000
   ```
   Open `http://localhost:8000`. Check the front-page countdowns and every case file you touched. Add `?today=YYYY-MM-DD` to the URL to see the site as of another day.
10. **Commit and push.** List the sources in the commit message. Netlify deploys from `main`.
10b. **Mercer on background.** For every record you changed or re-checked, and the top stale ones the checker lists, Mercer checks for anything newer or contradicting, in any source rule 11 lets him read (including outlets not yet cleared). Flags go to the editor as background flags (rule 11, "Mercer on background"); never change a record on a background source alone. List the flags in the pull request under "Needs your call" by record id only, with no outlet text quoted.
11. **Run note.** Append a five-line run note (did, blocked, fetches of cap, open calls, lesson) to project file `wvaihub/aar/runs/<today ET>.md`, in the format in `.claude/skills/rooks-read/SKILL.md` step 7. No separate AAR file: the 6:47 AM content-suggestions run writes one daily AAR from all the day's notes.

### Same-day updates (don't wait for Monday)
A PSC order or decision, a DEP permit decision, a new state certification, a court ruling, a hearing announced less than 10 days out, or a correction.

### Monthly (first Monday)
- `python3 -I tools/check.py --links` finds dead sources. Replace each with an archived copy (web.archive.org) or a better source.
- Re-try every ⚠ Verify item. Clear the flag when a source confirms it, and log it.
- Re-confirm the meeting rules in `standing.json`.
- Review the status labels. They are editorial calls (see section 4).
- Sources and standards review (from Jan 2027): what each source gave us that month, where sites pushed back and why, who is worth contacting, and proposed changes to rule 11, the skills and the code. Everything stays "in progress" until the editor settles it.
- If the headline numbers changed, regenerate the social image with `assets/scripts/generate_og.py`.

### Session mode (Jan 13 – Mar 13, 2027)
The full plan, including the proposed daily task, is in [`docs/session-mode-2027.md`](session-mode-2027.md). In short: do a daily bill check. Each bill that touches HB 2014, data centers, microgrids, or local control gets a docket card (`body: legislature`). Committee hearings and floor votes become events.

---

## 3. Recipes: how to make each kind of edit

All data lives in `data/*.json`. The schema for each file is in `DOCS.md`. Times are 24-hour Eastern.

- **Add an event.** Copy an existing entry in `events.json`. You need `id` (unique, kebab-case), `type`, `title`, and `date` (or `tbd: true`). Add `county`, `project`, `venue`/`address`, `how` (how to take part), and `sources`. If anything is unconfirmed, put the reason in `flag`; that shows ⚠ Verify on the site and in the .ics file. Use `approx: true` when only the month is known.
- **Move a docket card.** Change `stage` (prefiling → open → briefing → awaiting → closed), `stamp`, and `next` (`{t, d}`). Add the event to the project's `timeline` with its `src`, and add a `desk.json` line.
- **Change a project's status.** Append a `history` entry (`{d, status, t}`) and set `status`. The map's time slider reads `history`, so the date matters.
- **Add a project.** Add it to `projects.json` with `history`, `timeline`, `sources`, `counties`, and a town-level `lat`/`lng`. The checker confirms the marker falls inside the listed county. Add people and `network.json` connections, each with a source. Add the county's standing meeting if it is missing, then rerun `build_feeds.py` for the QR code.
- **Update a person.** Change the `role` in `people.json`, keep a source that names that person in that role, and set `checked` to today. Roles say what someone did on the record, dated where they can go stale ("Called the plan rushed (Oct 2026)"), never a characterization. `role` is shown as HTML, so only the editor writes it; a scheduled task never copies scraped text into it. To add a private person, follow rule 4 below.
- **Add a connection.** In `network.json`, add `{a, b, label, src}`. The label must say only what the source says. The checker rejects a connection without a source.
- **Correct something.** Fix the data. Add a line under *Corrections* in the current verification log (`research/2026-11-verification-log.md`, or a new monthly log). If the error was material, add a desk item that starts with "Correction:". Corrections stay public.

---

## 4. Verification rules (the line we don't cross)

> **The rules now live in the [Newsdesk Rulebook](../newsdesk/README.md)** (Dec 20, 2026). Where this section and the rulebook differ, the rulebook wins. This section stays for its history and its links.

1. **No claim without a source the reader can open.** The checker enforces this for projects, docket cards, connections, the desk log, and hub stories.
2. **The source must actually say it.** Numbers, names, and dates have to appear in the linked source. The Nov 2026 pass checked 202 items this way. Repeat that pass every quarter.
3. **One weak source means ⚠ Verify,** with the reason written out. The flag stays visible until a better source confirms it.
4. **We only name people who are already named in public.** A private resident appears by name only with a source showing they chose to be public: they spoke to a reporter, are featured on a website, or are listed as a member or leader of a group. That source is cited on their entry. We are never the first to name someone. Someone who is only quoted, with no sign they chose to be public, is the editor's call, case by case. Otherwise residents appear only as counts (for example, "2,000+ protest signatures"). Individual PSC filers are never named. Public social-media posts follow rule 11: credit the account as it displays, or the poster's own signature, and never tie a private person's real name to a handle in either direction.
5. **Quotes are exact** and link to where they were said.
6. **Connections are documented relationships only.** Never infer one. The web's caveat stays on the page.
7. **Redaction bars only where the law or the filer actually withheld information.**
8. **Status labels are editorial** (Under construction, Contested, and so on). The dossier says so, and the label changes only with a dated, sourced event in `history`.
9. **The PSC website blocks plain automated requests.** The subscription emails stay the backbone (`psc-notice` in receipts), with the editor's hand pulls. Runs still try PSC case pages and documents each time (rule 11) and stop at the PSC's address-block notice; cite the PSC page itself.
10. **Nothing ships without an audit.** Every automated run that drafts site content ends with Mercer's makenomistakes audit (`.claude/skills/makenomistakes/SKILL.md`). The author never signs off on its own work, and a failed check must change the outcome: a CONTRADICTED fact is fixed or dropped before the pull request opens. Its footer goes in the pull request description. Run it yourself after hand edits: in Claude Code, type `/makenomistakes`.
11. **Public sources and news sites: full effort, fair use** (editor's rules, Dec 6, 2026). **Status: in progress.** Our sourcing standards, practices, defaults and code are a working draft (editor, Dec 7, 2026). We gather with our tools, keep track of where sites push back and why (a technical block, or what looks like a default setting), and review the standard every month before calling any part of it settled.
    - **Gather fully, grade every source before we use it** (editor, Dec 17, 2026: "assess our sources at the end of the run to mark if something is on background or can be used as a source"). During a run we don't stop to decide whether a source can be used. We read every public source the task needs with the lawful tools we have, and a robots.txt line, an old note that a site blocked us, or one refusal is not a reason to stop. **Only these stop a read:** a login we don't have, a paywall, a human-verification check (CAPTCHA or challenge), an outlet or person that told us no, a site telling us to slow down (a rate-limit or address-block notice), or a refusal from our own tools. At the end of every run, each source gets one grade: **on record** (we can cite it, link it and quote it briefly), **background** (it may guide our reporting, but we don't quote, link or rely on it alone), or **not usable**. Only on-record sources support anything we publish. Mercer checks the grades and fails a run that publishes from a background source or crosses one of the stops. The method lives in the editor's private access playbook.
    - **Public sources get full effort, tools and resources** (editor's ruling, Dec 6, 2026: "Any public source. Gov county psc etc etc should get full effort tools and resources."). That covers every government and public page we have the legal right to view: county commissions, state agencies, **the PSC (psc.state.wv.us)**, the Legislature, courts. A site's automated-access settings don't decide what public information we read; the law and the guardrails below do. Start with a plain request that names WV AI Hub in the user agent (for example `WVAIHub/1.0 (citizen journalism; +https://wvaihub.com/about)`). **How runs go further is in the editor's private access playbook**, `/mnt/project-files/wvaihub/charter/access-playbook.md` (editor, Dec 7, 2026: method details stay out of public copy). If your session can't reach it, use plain named requests only and list what you couldn't open under "Needs your call". Never log in. Be polite: one request per page, a pause between requests, no crawling beyond what the task needs. Still note a government site whose robots.txt bars AI bots in the data-access log, so outreach can ask them to update it.
    - **News sites: we read them with our tools and lean on fair use** (editor, Dec 6, 2026: "I think we should lean in the fair use in this case and use our tools"). Outlets, TV stations and newsletters, including the ones whose robots.txt bars AI crawlers, may be read the same way as public sources (named request first; the access playbook covers the rest). **How we use what we read does not change:** short quotes, outlet credit (footnotes and show notes; named aloud in audio), a link to the original, and Mercer's originality and plagiarism pass. Tag these sources `fair-use` (below). Log an outlet whose robots.txt bars AI bots in the data-access log, so the editor's outreach can still ask.
    - **Guardrails (editor confirmed, Dec 6, 2026: "Agree on all 3"):** (1) never get past a paywall or a login; (2) personal blogs and personal websites stay off unless we have the owner's permission; we honor their wishes, and a good one goes on the editor's contact list to ask (refined by the editor, Dec 7, 2026). **Public social-media posts are fair game** (editor, Dec 7, 2026: "a personal post on social media is fair game with credit, source and date posted. If someone is posting this publicly it is a good source"): cite the platform, the account, a link to the post and the date it was posted; never past a login, so posts that need one stay out. **Credit a poster the way they identify themselves** (editor, Dec 7, 2026: "we should quote their nym and not their name if we find that elsewhere. Internally we can know who the person is, but if they only identify using a username we will respect that as their wish"): a post under a handle is credited to the handle only, never to a real name we learn elsewhere, which stays internal (the private source ledger at most, never the page, audio or repo). **The other direction too** (editor, Dec 7, 2026: "if they are named elsewhere we will not triangulate their identity by naming their nym if their real name is used"): when a person appears under a real name (for example in a news report), we never tie that name to their handle. No page, audio, post or repo file puts a real name and a handle together for the same person, in either direction. **Public figures are the exception** (editor, Dec 7, 2026: "this does not apply to public figures. IE a state senator etc."): public figures may be named together with their accounts. Public figures are elected officials, anyone working for a federal, state or county government, and members and chairs of public boards and commissions (editor, Dec 7, 2026: "Any elected official, anyone working for the state/ county/ federal government or a board / chair"; public boards and commissions only). The handle and name rules protect private people only. A borderline case still goes under "Needs your call" (rule 4); (3) any outlet that tells us no directly is honored, and goes back to headline and link only.

    **When we still can't get in (a paywall, a login, a personal blog or website, an outlet that said no, or a page our tools can't open), we ask a person instead.** A robots.txt opt-out on its own is not a reason to stop: public sources and news sites get our tools (above). **A human-verification check (CAPTCHA or challenge), a rate-limit or address-block notice, or a refusal from our own tools stops a read** (editor, Dec 17, 2026): the page goes on this list. A page that is simply down for everyone is not a block; the next run tries again. But for a paywall, a login, a personal blog or website without permission, or an outlet that told us no directly, don't work around it with any tool. Use its official channel if it has one (email notices, a public feed it offers), or link to the page for readers and cite the editor's copy. Then append a row to the editor's data-access log, `/mnt/project-files/wvaihub/inbox/data-access-log.md` in the wvaihub Project's files (`date | site/office | what we need | why blocked | outreach status | next step`, with outreach status `not started`), if your session can reach it, and list the site under "Needs your call" in the pull request either way: the address, what blocked you and how you know, the date, and what data you were after. The editor reaches out to the office or outlet personally to ask for a better way in, and tracks that in the log. A plain rate limit (HTTP 429 from GitHub's servers) is not an opt-out, but list it the same way so the editor can ask.
    - **Outlets with published reuse terms: we follow their terms** (editor, Dec 7, 2026: "I see this as a green light, we can note their policy and say that we abide by it, adding the byline info that they request"). **West Virginia Watch** (States Newsroom) publishes [republishing guidelines](https://westvirginiawatch.com/republishing-guidelines/): credit West Virginia Watch, https://westvirginiawatch.com and the author; keep the story's links and link to WV Watch; edits only for style or length (bigger changes marked as ours); photos and graphics only with their original story; don't sell the story or put it behind a paywall. So every WV Watch source label names the reporter: `West Virginia Watch (Author Name), Mon D, YYYY` (the byline is in the page's "Written by" line). Their [AI policy](https://westvirginiawatch.com/ai-policy/) covers only their own newsroom. Voicing a whole WV Watch story as audio is not covered by the guidelines: quote it, don't narrate it, until we've asked them. The /desk page says publicly that we follow these terms. Check an outlet's own reuse page before asking it for permission; a published policy can answer the question.
    - **Mercer on background: corroborate everything, publish nothing from it** (editor, Dec 7, 2026: "Mercer can be on background only, if there is a contradiction or update, He can send me an article or a source on background, I will review manually, and correct the dispute"). While our source list is still being built, Mercer may read any source he can reach lawfully to check our facts, including outlets that haven't cleared our standards for reuse yet. The hard stops above still apply. What he reads this way is **background**: Rook never quotes, paraphrases or links it, and no run changes the site on its word. When it contradicts or updates something we've published or drafted, Mercer **first looks for a second source we can cite**: a public record, or an outlet that has cleared our standards (published reuse terms we follow, like WV Watch). If he finds one, the flag says **corroborated** and names that source, and the suggested fix cites it by name. If not, the flag says **single background source**. Either way, Mercer sends the editor a **background flag** (Review desk "Important updates", agent `mercer`, text starting `Background:`), with six things: the claim and where it lives, what the source says, the link and date, whether the outlet is cleared, the second source (or "none found"), and a suggested fix. The editor makes one of three calls:
      1. **Fix from a record we can cite.** Correct it, citing the record or the cleared second source by name. We may add "first reported by <outlet>" with a link. A change to published text goes on the Receipts page.
      2. **Run it as their report.** Say "<Outlet> reported on <date> that ...", with a link, and add "We haven't confirmed that independently" until a record or second source does. Their facts, never their words: no quotes, no close paraphrase, no photos or charts. Rook says it the same way on air. A link and a credit are not a repost. Once the outlet clears our standards (like WV Watch), short quotes open up.
      3. **Record stands.** Close the flag with the editor's note. Nothing is published.
      Every flag and every call is logged in the private file `wvaihub/sources/background-flags.md`. Each time we credit an outlet that hasn't cleared our standards, we add a ready-to-send ask for it to the "Held asks" table in `wvaihub/inbox/data-access-log.md` (the date and the story we credited). It goes out after the January review, while outreach is paused. The editor walks through the first flags by hand before this runs unattended.
    - **Public-record mirrors and organizations** (editor, Dec 7, 2026): Justia, CourtListener and NCSL republish public law and court records; read them like public sources and cite the official original when it can be opened. Organizations' and trade groups' public sites (they have press desks) are public sources too.
    - **Substacks and other one-person newsletters** (editor, Dec 7, 2026: "this is going to have to be case by case and permission would be needed"): they get the personal-blog bar, permission first, decided case by case. Their RSS headlines and links stay in the news job (Country Roads News, Valley North Record).
    - **RSS outlets with an AI-crawler opt-out** (WV Watch, WOWK, WTRF, WBOY, WSAZ, WDTV, WTAP, Virginia Mercury): from Dec 6, 2026 they fall under the news-site rule above. Their RSS feeds stay in the news job. Outreach to these outlets, and to every other source, is paused until after December 2026 (editor, Dec 7, 2026: "make an informed decision on all of our sources after December"); one that says no goes back to RSS items only (tracked in the data-access log).

---

## 5. Automation: what to automate and what stays human

| Tier | What | Status |
|---|---|---|
| **0. In the repo now** | `tools/check.py` (structure, references, dates, staleness, optional link check), `tools/build_feeds.py` (calendar.ics, feed.json, QR codes, sitemap), and `?today=` time travel for testing | Done |
| **1. Check every push** | A GitHub Action (`.github/workflows/check.yml`) runs `check.py` and `build_feeds.py` on every push and pull request and fails on errors. Netlify deploy previews show each pull request before merge. | Done. The first run passed on Nov 3, 2026 |
| **1b. News refresh on a schedule** | `.github/workflows/news.yml` runs `tools/fetch_news.py` on a cron of every 3 hours (at :17 past, UTC) and commits `data/news.json` when there are new headlines. GitHub delays and drops scheduled runs on busy hours, so it really fires two or three times a day (78 runs from Nov 3 to Dec 2, 2026, a median of about 9 hours apart, the longest gap about 21 hours). That is fine for headlines; if it ever matters, an outside trigger can call the workflow on time. It runs so the news section stays current between shifts. Headlines only; nothing else changes. No AI model is involved, and it is free on GitHub Actions for a public repository. Pause it from the Actions tab. | Done. Approved Nov 3, 2026 |
| **2. Weekly drafted shift** | A scheduled Claude task ("WV AI Watch: weekly desk shift (draft PR)"), **Mondays at 5:43 a.m. Eastern, on Opus 5.5** (the Project default, chosen Dec 2, 2026; it ran on Sonnet 5.5 before that). It reads new PSC digests in Gmail, the week's headlines in `news.json`, and the official pages; drafts the JSON edits and desk items on the branch its session is given (`claude/<name>`; `desk/<date>` only if the session assigns none); runs the checker; and opens a pull request whose description lists every source plus a "Needs your call" section for status changes, new connections, and anything about a named person. **It never merges or publishes.** You review and merge. | Scheduled. First run Nov 9, 2026. Moved into the wvaihub Project on Dec 2, 2026; each run opens a new Project thread and gets the Project's repository, Gmail, and Firecrawl |
| **1c. SEC and FRED data** | `tools/fetch_filings.py`, in the same news job. Needs the `SEC_USER_AGENT` secret. | Live. `data/filings.json` carries SEC entries as of Dec 2, 2026, so the secret is set (inferred from the data; the secrets list itself can't be read from here) |
| **2b. Daily Rook's Read** | A scheduled Claude task, **weekdays at 9:03 a.m. Eastern (6:17 until Dec 11, 2026; moved after the morning swarm), on Opus 5.5** (the Project default, chosen Dec 2, 2026; this plan used to say Sonnet 5.5, but the task had already run on Opus since Nov 6), following `.claude/skills/rooks-read/SKILL.md`. Opens a pull request on the branch its session is given (`claude/<name>`); never merges. Firecrawl capped at 50 calls a run (lowered from 150 by the editor, Dec 8, 2026, to cut cost; it was 5 until Dec 6 and 150 from Dec 7; if the scheduled prompt names a higher number, these rules win). | Scheduled Nov 3, 2026. Moved into the wvaihub Project on Dec 2, 2026; each run opens a new Project thread and gets the Project's repository and connectors |
| **2c. Audio** | `tools/voice_read.py` voices a cleared Read with ElevenLabs once `ELEVENLABS_API_KEY` and `ROOK_VOICE_ID` are in the cloud environment's secrets. | Built. Rook's voice designed and saved in ElevenLabs on Nov 3 ("ROOK CALLOWAY", voice ID `u1vKrnJxYEQ6x1XJDwJt`). Smoke test: `python3 -I tools/voice_read.py --test` |
| **3. Reach** | The contact form at `/contact` (question, tip, or correction) is live and handled by Netlify Forms. Every case file has a "Report an error" link. `calendar.ics` subscriptions and `feed.json` are live. An email digest built from `feed.json` can come later. | Contact form done; digest proposed |

The desk shift may also *propose* People page role updates (a new title, an election result, a deal that closed) under "Needs your call", each with a source. It never edits a role itself and never adds a person.

What stays human: status labels, any new connection in the web, anything about a named private person, every People page role, every Rook's Read, every health read on the Money tab, any change to the company roster, and the decision to publish.

**People page north star (editor, Dec 2, 2026).** We only name people who are already named in public, so we never out anyone. We can still put someone in the wrong group, and roles go stale after elections and job changes. When that happens, we fix it quickly and fairly, and we issue a public correction. Any borderline name or category question goes to the editor for review before it is published. The page carries a short public version of this as a footnote.

### The Money Desk rules
- **Roster** (`data/companies.json`): a company joins only with a sourced tie to a West Virginia project, or as a labeled industry indicator. Private companies get "what isn't public" instead of a guess. Facts typed from an S-1 carry `factsAsOf`.
- **Health reads** (Stable / Watch / Stressed) describe financial condition from filings, never motives. They start as "Health: pending" and change only when you approve one: set `health.status`, `health.why`, and `health.approved` (the checker refuses a published read without them).
- **Trends** are arithmetic, not opinion: an arrow appears on a company only when revenue or capital spending has been at least 10% above or below the same quarter a year earlier for two quarters in a row (`trendRule` in `data/companies.json`). One choppy quarter shows nothing.
- **Catalysts** cover anything that could move a company or its West Virginia projects, for better or worse: an IPO pricing, a financing, a permit or PSC decision, a lawsuit. Each needs a source; a date if one exists (dated ones go on the calendar too); and ⚠ Verify when only news reports it. Docket deadlines on a company's projects become catalysts automatically. When a catalyst's date passes, the checker warns, and the Monday shift records what happened and removes or updates it.
- **Rook's Read** must pass `tools/check.py`: 850 words at most, a source for every `[n]`, Mercer CLEARED, no em dashes, no buy/sell or price-target language.
- **Our words, their credit (editor's call, Dec 4, 2026).** Every Read keeps a private source ledger in the wvaihub Project's files (`ledger/<YYYY>/<id>.md`: each source, how it was accessed, what we took, the exact words we quoted), never in this public repository. Mercer runs an originality pass on the page and the spoken script (`tools/originality_check.py` plus a read-through): copied phrasing outside quotation marks fails the Read until it is rewritten. Every quote, and every fact another newsroom reported first (any length; public-record facts cite the record), is credited: in the footnote on the page, and aloud in the audio in Rook's own voice ("WOWK's Sarah Davis reported Wednesday that..."), with the newsrooms thanked in the outro. We promote the shoe-leather reporting we build on; we don't take it. See `.claude/skills/rooks-read/SKILL.md`, steps 2b, 4 and 6.
- **Permission tags, and no permission laundering (editor's call, Dec 4, 2026).** *Permission laundering* is when a source gives one outlet permission to use its work, and a bot, scraper, AI company or other site takes that work from the outlet instead of asking the source. Permission given to WV AI Hub stays with WV AI Hub. Every cited source carries one permission tag in the private ledger: `permission` (a written yes, logged with its date and scope in the data-access log), `rss-only` (an RSS outlet whose page we did not open or that said no, rule 11), `fair-use` (a news page read under the editor's Dec 6 fair-use rule: short quote, credit and link only), `social` (a public social-media post: platform, account as it displays, link, date posted; rule 11), `public-record`, `open-web` (any other public page), or `ours`. Mercer fails a Read when a tag is missing, an `rss-only` source was opened as a page or quoted beyond its feed text, or a `permission` tag has no logged yes behind it. We can't technically stop scraping, and we don't claim to: our protection is short quotes, a link every time, visible terms, a public request in llms.txt, and telling the source when we see it happen. See `.claude/skills/rooks-read/SKILL.md`, steps 2b and 4. Showing the tags as plain labels in the public footnotes is a later change.
- **The Anthropic conflict:** Rook and Mercer run on Claude, made by Anthropic, Monarch's anchor tenant. Anthropic is covered like every other company, with a standing disclosure on every Read and on the Money tab, a stronger one on its own page, and figures only from its own filings.
- **The editor's MARL stake (editor's call, Dec 9, 2026):** Rick Thomas owns land on the proposed MARL route and has filed a protest. The disclosure appears once per piece, at the top of a written piece or file, not on every MARL mention. Rook does not write it into a Read or say it in the audio: the site adds it to the footer of any Read that mentions MARL, and it is in the show notes of every podcast episode and in the show description (`STAKE_NOTE` in `tools/build_feeds.py`). It also stands on the About page, the podcast page and the README.
- **The weekly shift** also looks at `data/filings.json` for roster companies with a new S-1/A, final prospectus (424B4), or an 8-K with items 1.03, 2.03 to 2.06, 3.01, or 4.02, and proposes updates to the curated facts under "Needs your call".

### Tier 1 workflow (now in `.github/workflows/check.yml`)
```yaml
name: check-data
on: [push, pull_request]
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: '3.12' }
      - run: pip install segno
      - run: python3 -I tools/check.py
      - run: python3 -I tools/build_feeds.py
      - run: git diff --stat   # shows if published files were out of date
```

---

## 6. Known dates to staff (next ~4 months)
From `data/events.json` and `data/docket.json`. The checker warns after each one passes.

| Date | What | Note |
|---|---|---|
| Nov 4–19 | Valley Link open houses (9 towns) | Developer-run, not hearings |
| Nov 9–11 | Legislative interims | |
| Nov 10 | Rule-Making Review Committee: PSC capacity rule (150 CSR 41) | Update the 26-0633 card afterward |
| Nov 23 | MARL initial briefs ⚠ | Confirm against a PSC order |
| Dec 1 | Mon Power IRP data due (25-0857) | |
| Dec 4 | MARL reply briefs ⚠ | |
| Dec 6–8 | Legislative interims | |
| ~Dec 29 | PSC Staff recommendation on AEP's FRR status (25-0450) | |
| Jan 13, 2027 | Regular session convenes | Switch to session mode |
| Jan 26, 2027 | WV Rally for Affordable Energy | |
| Feb 2027 | Fort Martin decision deadline ⚠ | Reported, not yet confirmed |
| Mar 6, 2027 | PSC decision due on MARL | |
| Mar 13, 2027 | Session ends | |
| No date yet | Monarch air permit decision, Ridgeline appeals refiled, next Barks hearing, Valley Link formal application, Data Center Advisory Council launch | Watch weekly |

---

## 7. Blocks and assumptions

**Hard blocks**
- ~~**SEC contact secret**~~ Cleared: SEC filings have been arriving, so `SEC_USER_AGENT` is set. If SEC entries stop updating, check that secret first.
- **Rook's voice:** audio needs `ELEVENLABS_API_KEY` and `ROOK_VOICE_ID` as environment variables in the cloud environment (both runs share one environment). The key was added Nov 3; the voice was saved the same day. At the 850-word cap a Read is about 5,000 characters, so budget roughly 2,500 credits per full-length Read on the Flash model (about twice that on the multilingual model).
- **The PSC website blocks plain automated access** from this environment, and from Dec 17, 2026 tests it shows an address-block notice to our tools on document pages. Runs still try it (rule 11), but the subscription emails and the editor's hand pulls remain the main feed, so a missed email can still mean a missed update.
- **Some county sites don't publish schedules** (Mingo's is under construction; Grant and Mineral are inferred from agendas). Those stay ⚠ Verify until someone calls the clerk.

**Soft assumptions (overrule any of these)**
- Firecrawl runs on prepaid credits, capped per run: Rook's Read 50, the desk shift 50, the commission watch 50 (editor, Dec 8, 2026, lowered from 150, 100 and 100 to cut cost; compare calls with findings in the daily AARs). The cap is a ceiling, not a target: read with plain fetch first and stop when the facts are confirmed. The PSC filings diff (10) and content suggestions (5) keep their own lower caps. Keep the balance topped up; when it runs dry, the task falls back to plain fetching and pages that need JavaScript (many county agendas) get skipped.
- About 60–90 minutes a week, on Mondays, plus same-day updates.
- Netlify keeps auto-deploying `main`, as it has so far.
- All times are Eastern. Readers' "today" comes from their own clock.
- Netlify tells browsers to recheck every file on each visit (`max-age=0, must-revalidate`), so deploys show up right away. The `?v=` value in `index.html` only matters if that ever changes.

## 8. Decisions
**Made (Nov 3, 2026):** the Money Desk is on: four tranches (The Industry, The Companies, The Backers, The Shovel Sellers); SEC filings via EDGAR; Rook's Read every weekday as a pull request you approve; Mercer's Duty 4 (fair comment and libel) added; Anthropic covered in full with a conflict disclosure; Reads capped at 850 words. The weekly shift runs Mondays; the weekly drafted pull request is on (Sonnet 5.5 at the time, with the repository, Gmail, and Firecrawl attached; Firecrawl capped at 25 calls a run); headlines refresh automatically (scheduled every 3 hours, two or three runs a day in practice); tips and corrections come in through the contact form.

**Made (Dec 2, 2026):** both scheduled tasks moved into the wvaihub Project and run on its default model, Opus 5.5. Each run opens a new thread in the Project, which links its pull request.

**Made (Dec 2, 2026, notifications and sources):**
- **Corrections** get a public list on the Receipts page (`/receipts#corrections`), read from `data/corrections.json`: date, what was wrong and what it says now, a link to the page, and the log entry. The verification log stays as the method and full detail. Add a line whenever a published fact changes. Never name who reported it.
- **We protect our sources.** The contact page says we will not reveal a tipster and the editor will contest any demand to. Name and email stay optional. Practice to match: once a tip has been read and acted on, delete the submission in Netlify (Forms) and its email copy, so there is little to hand over. Scheduled tasks may flag a handled tip for deletion on the Review desk; they never delete anything themselves.
- **Get notifications box** on the front page: feeds that work today (site RSS, Rook's Read RSS, the calendar, Follow on each county and project page) plus an **email waitlist** (Netlify form `waitlist`). The waitlist keeps an address only to write once, when email starts, and ask the reader to confirm; nothing else is sent until they do. Delete an address on request. When a newsletter platform is picked, export the list from Netlify, import it, send one confirmation, then delete the Netlify submissions.

**Still open:** nothing right now.
