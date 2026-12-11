# Session mode, 2027: daily bill-tracking task and session play-by-play (draft)

> Iteration 2 · approved Dec 2, 2026 · The page and data file are built (this PR). The scheduled task is not created yet; it gets created in the wvaihub Project after this merges, with a dry run before Jan 6.
>
> **What changed since iteration 1 (your answers on Dec 2):**
> 1. Schedule approved, plus a **Monday "Week ahead" preview** run (new section below). Runs are now Monday to Saturday.
> 2. Watch terms approved, plus **tax credits and sales-tax exemptions** for data center equipment. You'll pass along bills you hear about.
> 3. The daily "what moved" line becomes an **election-night style play-by-play**: one running log for the whole session, newest at the top, that a reader can scroll all the way back to day one (new section below).

The regular session runs **Jan 13 to Mar 13, 2027** (section 6 of `update-plan.md`). The Monday desk shift is too slow for it: bills move committee to floor in a day or two, and hearings are often announced the afternoon before. This plan adds one temporary scheduled task for those nine weeks, then retires it. The play-by-play page stays up afterward as the record of the session.

## What the task does, every run (Tuesday to Saturday)

1. **Branch** from the latest `main` (the session's assigned `claude/<name>` branch).
2. **Run the checker** (`python3 -I tools/check.py`). Passed `next` dates on `body: legislature` docket cards are the first to-do items.
3. **Find new bills.** Read the Legislature's daily lists of introduced bills for both chambers and its bill search for the watch terms below. A bill qualifies when its text or title touches:
   - the code sections HB 2014 (2025) created or amended (take the list from the enrolled bill, linked on the `hb2014` docket card), or 145 CSR 20 (approved by HB 4983);
   - data centers, High Impact Data Centers, microgrid districts, certified sites, or the Office of Economic Development's certification process;
   - local control, zoning preemption, or county/municipal authority over these projects;
   - PSC capacity or rate rules aimed at large loads (150 CSR 41 and anything that amends it);
   - water withdrawal or notice requirements tied to large industrial users;
   - **new:** tax credits, property-tax treatment, or sales-and-use-tax exemptions for data center equipment, servers, or the power plants that serve them;
   - **new:** any bill number you pass along (tell the thread; it goes on the board in `data/session-2027.json`).
   - **added Dec 8, 2026:** large-load electric choice and utility-rate bills. Watch terms: "Energy Freedom and Fairness", "Electric Choice and Competition", "large load", "retail choice", "competitive supplier", "Stable Energy Rates", "Utility Charge Transparency", "interconnection" (with permit or deadline), retirement or sale of a "generating unit" or power plant, sunset of energy or solar/wind tax credits, and "judicial deference" (it changes how courts review PSC and DEP decisions). See "Bills likely to return" below.
4. **Draft a docket card** for each new qualifying bill: `id` (bill number, lowercase), `body: legislature`, `title` (the bill's own short title), `where` and `case` (bill number), `stage` (`prefiling` for introduced, `open` once in committee, `awaiting` on the governor, `closed` when passed or dead), `stamp`, `next`, a plain-language `summary` drawn only from the bill text or the Legislature's own summary, and `sources` (the bill status page first). New cards go under **Needs your call** in the PR, as the desk shift does for new PSC cases.
5. **Move existing cards.** For each tracked bill, compare the status page with the card: committee referrals, committee votes, readings, floor votes (with the tally, from the journal or the status page), amendments adopted, and the other chamber's action. Update `stage`, `stamp`, `next`.
6. **Write the play-by-play.** One entry per real movement into `data/session-2027.json` (format below), in the order it happened. This replaces the one-line `desk.json` entry per movement; the desk log gets one summary line per day instead ("Session day 12: 4 bills moved. Play-by-play →").
7. **Events.** Committee agendas that list a tracked bill, public hearings, and floor votes scheduled in advance go into `events.json` (`type: legislature`) with the agenda as the source. Same-day agendas still go in; the calendar feed is useful even after the fact.
8. **Checker and feeds** until 0 errors (`tools/check.py`, then `tools/build_feeds.py`).
9. **Mercer's audit** (makenomistakes, Heavy tier, independent subagent), same as the desk shift. Vote counts, bill numbers, committee names, and the time on each play-by-play entry are the load-bearing facts.
10. **Open a pull request** titled `Session desk: <date>`. Description: every change with its source, Needs your call, remaining checker warnings, Firecrawl calls used, the audit footer. Never merge. If nothing moved, open no PR and say "no movement" in the summary.

**Fenced in the same way as the desk shift:** no project status changes, no network connections, no named private people, no edits to `reads.json`. PSC pages follow rule 11 in `docs/update-plan.md`; the session desk rarely needs them. Quotes from floor debate only with a link to where they were said (the Legislature's video archive or a news report). Inform, don't accuse: the play-by-play reports what happened and who voted how, not motives.

## Bills likely to return (added Dec 8, 2026)

These died in committee in 2026 and are expected back under new numbers. Match them by short title and code section, not by number. The first Monday preview (Jan 11) lists any that were prefiled.

| 2026 bill | Short title | Lead sponsor | Last action (2026) | Code it would create |
|---|---|---|---|---|
| [SB 733](https://www.wvlegislature.gov/Bill_Status/Bills_history.cfm?input=733&year=2026&sessiontype=RS&btype=bill) | Energy Freedom and Fairness Act (nonresidential customers over 1 MW; PSC load allowance of at least 20%; itemized bills) | Sen. Rucker | To Energy, Industry and Mining, then Judiciary, Feb 3 | new §24-9-1 to -9 |
| [HB 5411](https://www.wvlegislature.gov/Bill_Status/Bills_history.cfm?input=5411&year=2026&sessiontype=RS&btype=bill) | Energy Freedom and Fairness Act (similar to SB 733) | Del. Leavitt | To Energy and Public Works, Feb 10 | new §24-9-1 to -9 |
| [HB 5657](https://www.wvlegislature.gov/Bill_Status/Bills_history.cfm?input=5657&year=2026&sessiontype=RS&btype=bill) | Electric Choice and Competition Act | Del. Anders | To Energy and Public Works, then Judiciary, Feb 17 | new §24-9-1 to -9 |
| [HB 4684](https://bills.wvlegislature.gov/bill/history/2026/RS/HB4684) | Ends corporate renewable credits (solar systems installed after Jul 1, 2025); also a one-mile setback and $400M liability cover per 100 acres for corporate renewable sites | Del. Anders | To Energy and Public Works, then Finance, Jan 21 | new §11-13NN |

Why: Americans for Prosperity-WV's 2027 agenda (released Dec 1, 2026) names the Energy Freedom and Fairness Act, a Stable Energy Rates Protection Act, a Utility Charge Transparency Act, permitting and interconnection deadlines, power-plant retirement reform and a sunset of green-energy credits. No 2026 bill was found for the last four under those titles, so the watch terms above carry them. Agenda PDF: https://americansforprosperity.org/wp-content/uploads/2026/11/2027_Pathway_to_Prosperity_Legislative_Agenda_AFP-WV-v7.pdf . Other groups' 2027 agendas go in this table the same way as they come out.

## New: Monday "Week ahead" preview

The Monday run (7:07 a.m. Eastern) does steps 1, 2, 8, 9 and 10 above, but instead of reporting the previous day it looks forward:

- **On the calendars:** tracked bills on the House and Senate floor calendars for the week, and their reading (first, second, third).
- **In committee:** posted committee agendas that list a tracked bill, with day, time, and room. Agendas posted later in the week get caught by the daily runs.
- **Hearings:** public hearings on tracked bills, with how to sign up to speak if the Legislature says.
- **Deadlines:** session milestones that fall that week (last day to introduce bills, the 50th day "crossover" deadline for bills to leave their house of origin, Sine Die). ⚠ Dates are taken from the Legislature's own session calendar each Monday, not from memory.
- **Bills to watch:** up to three tracked bills most likely to move this week, each with one sentence on why (it's on a calendar, a committee agenda, or a deadline is near). No predictions of outcomes.

It lands as a pinned **Week ahead** entry at the top of the play-by-play for that week, and the agenda items go into `events.json` so they show up in calendar feeds. Saturday's run covers Friday's floor action and anything Saturday morning, so the Monday preview starts the week fresh.

The first preview runs **Mon Jan 11, 2027**, two days before the session opens on Wednesday: what's prefiled, what's expected, and the 60-day calendar. It can feed newsletter Issue #2 (Jan 11 is also planned as the session preview issue, so the two line up). The Monday desk shift still runs at 5:43 a.m.; it skips the Legislature, so the two don't overlap.

## New: the session play-by-play

Think election night: a running log, newest at the top, timestamped, one line per thing that happened, and you can scroll all the way back to the gavel on Jan 13.

### Page

- **Address:** `/session/2027` (and `/session` redirects to the current one). Linked from the More menu now ("Legislature 2027"). Front-page, docket-card and county-page links are a follow-up before Jan 13.
- **Scoreboard at the top:** every tracked bill in one row each, with its stage as a progress bar (Introduced → Committee → Passed House → Passed Senate → Governor → Law / Vetoed / Died), and the latest move. Like race calls on election night, but for bills.
- **The log below it:** newest first, grouped under day headers ("Day 23 · Wed Feb 4"). Each entry shows the time, the chamber, the bill, what happened in one plain sentence, the tally on votes, and the source link. Pinned **Week ahead** entries open each week.
- **Getting back to the start:** a sticky "Jump to day" picker (Day 1 to 60 plus wind-down), a "Back to day one" link at the top, and a filter by bill so a reader can follow one bill's whole path. Every entry has its own link to share.
- **Following:** an RSS feed of the log (`/feeds/session/2027.xml`, built at deploy), in line with the per-county and per-project feeds you chose. Calendar items still go through the existing `.ics` feeds.
- Works on a phone first: the scoreboard collapses to the bills with movement today, and the log is a single column.

### Data

One append-only file, `data/session-2027.json`, written by the task and reviewed in its PR like everything else:

```json
{
  "session": "2027 regular session",
  "opens": "2027-01-13",
  "sine_die": "2027-03-13",
  "days": 60,
  "bills": [
    { "id": "hb1234", "num": "HB 1234", "title": "the bill's own short title", "about": "one plain line",
      "origin": "House", "stage": "passed-origin", "docket": "hb1234", "sources": [{ "label": "Bill status", "url": "https://www.wvlegislature.gov/..." }] }
  ],
  "log": [
    { "id": "2027-02-04-hb1234-floor", "at": "2027-02-04T11:42", "chamber": "House", "bill": "hb1234", "kind": "floor-vote",
      "t": "House passes HB 1234. It goes to the Senate.", "tally": "58-40, 2 absent", "src": "https://www.wvlegislature.gov/..." }
  ]
}
```

- `stage` is one of `introduced`, `committee`, `passed-origin`, `passed-both`, `governor`, `law`; add `"out": "died"` or `"out": "vetoed"` when a bill stops. The board draws a progress bar from it.
- `at` is the time the Legislature recorded, Eastern, as `YYYY-MM-DDTHH:MM`; just `YYYY-MM-DD` when the record has only a date (the page shows "During the day"). The session day ("Day 23 of 60") is worked out from the date, not stored.
- `week-ahead` entries carry a `list` of short lines; `note` entries fix an earlier one with `"corrects": "<id>"`.

`kind` is one of: `week-ahead`, `introduced`, `referred`, `hearing`, `committee-vote`, `reading`, `amended`, `floor-vote`, `to-governor`, `signed`, `vetoed`, `became-law`, `died`, `note`. The checker gets rules for it: every entry has a source, ids are unique, `log` stays in time order, floor votes carry a tally, every bill in the log is on the board, and nothing already on `main` is edited or removed: a mistake gets a correction entry (`kind: note`, `corrects` the original), the same way the Receipts page handles corrections.

### How "live" it can be (honest limits)

- **Hard:** every entry reaches the site only when you merge that day's PR. A morning run means the log trails real action by about a day. It reads as play-by-play when scrolled back, because each entry carries the time the Legislature recorded, not the time we posted.
- **Soft:** the Legislature's bill history often gives a date but not a time. When the time isn't known, the entry shows "during the day" and sorts after timed entries for that day. Floor vote times usually come from the journal or the video archive.
- **Approved Dec 2:** extra evening runs in the final week and several runs on the last night, which is the closest this gets to real election-night pacing. Those only show up as fast as you merge them.

## Schedule

| Setting | Proposal | Why |
|---|---|---|
| Days | **Monday to Saturday** | Monday is the Week ahead preview; Tuesday to Saturday each report the previous day's action. |
| Time | 7:07 a.m. Eastern | Before Rook's Read (9:03 since Dec 11, 2026) so the two rarely touch the same files at once, and before most committees meet. |
| First run | **Mon Jan 11, 2027** (preview) | The Monday before the session opens (Wed Jan 13). First daily report Thu Jan 14. |
| Last run | Sun Mar 14, 2027, 7:07 a.m. (one extra morning run) | The session ends at midnight Saturday Mar 13; this catches the final night's votes. |
| Wind-down | Tuesdays only, Mar 16 to Apr 6, 2027 | Bills waiting on the governor. The governor's deadline after adjournment is assumed to be 15 days (WV Constitution Art. VII, §14) ⚠ confirm before relying on it. |
| End | Disable the task after the last wind-down run | It is temporary by design. The page stays. |
| Final week | Extra 8:07 p.m. run Mon Mar 8 to Fri Mar 12, plus runs at about 10 p.m. Sat Mar 13 and 12:30 a.m. Sun Mar 14 | Election-night pacing for Sine Die, when most bills move. Approved Dec 2. |

## Overlap with the other runs

- **Monday desk shift:** during session mode it skips the Legislature source in step 5 (the session task owns it) but keeps reading the interim schedule after Mar 13.
- **Rook's Read:** unchanged. Rook can cite the play-by-play or a session-desk card once it is merged; he never reads an unmerged branch. He doesn't recap the log; at most he links it.
- **Merge conflicts:** the session task and the desk shift can both touch `docket.json`, `events.json` and `desk.json`. `session-2027.json` belongs to the session task alone. Merge the older PR first; the newer one rebases on its next run. If you skip a day's PR, the next run re-derives from the status pages, so nothing is lost; entries keep their real times, so the log still lands in order.

## Building it (after you approve this draft)

One PR, before Jan 6, so there's time for a dry run:

1. `data/session-2027.json` with the empty log and your watch list.
2. The `/session/2027` page (scoreboard, log, jump-to-day, bill filter), built at Netlify like the other pages, plus its RSS feed.
3. Checker rules for the new file.
4. A dry run on fake data from the 2026 session so you can see the page with a full log, then the fake data comes out before merge.
5. The scheduled task itself, created in the wvaihub Project once the page is merged.

## Costs and caps (soft assumptions, overrule any)

- Firecrawl cap: **10 calls a run.** Bill status and agenda pages usually load with plain fetch; bill text is often a PDF.
- Model: the wvaihub Project default (Opus 5.5), like the other tasks. Project tasks cannot pin a different model.
- Roughly 50 runs in session (Monday to Saturday for nine weeks) plus 4 wind-down runs, plus about 7 final-week evening and last-night runs.
- About 10 to 15 minutes of your review a day during session, more on the last night if you take the extra runs.

## Blocks

- **Hard:** the task needs your approval to be created, and it has to be created inside the wvaihub Project so each run's PR lands here.
- **Hard:** nothing reaches the site until you merge. The play-by-play can't be faster than your merges.
- **Hard:** if the Legislature's site blocks automated fetching during session (it has not so far), the task falls back to news reports and every item it adds carries ⚠ Verify.
- **Soft:** the watch terms in step 3 are a starting list. Bills that matter but use other words will be missed unless you add terms or bill numbers.
- **Soft:** the 2027 session dates come from section 6 of `update-plan.md`; re-confirm them on the Legislature's site in early January. Same for the crossover date and the governor's deadline.

## Decisions for you

1. ~~Approve the task as drafted~~ Approved Dec 2, with the Monday preview added.
2. ~~Confirm the watch terms~~ Approved Dec 2, with tax terms added; you'll send bills as you hear of them.
3. ~~Desk log or Rook's Read~~ Neither alone: an election-night play-by-play page (Dec 2).
4. ~~Final-week evening runs~~ Yes, final week plus last night (Dec 2).
5. **New:** approve this iteration, and I'll build the page and the data file as one PR before Jan 6.
