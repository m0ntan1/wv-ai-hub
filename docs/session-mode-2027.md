# Session mode, 2027: daily bill-tracking task (draft)

> Draft · Dec 2, 2026 · Not scheduled. Nothing here runs until you approve it. Edit freely; this is the Markdown iteration before the task is created.

The regular session runs **Jan 13 to Mar 13, 2027** (section 6 of `update-plan.md`). The Monday desk shift is too slow for it: bills move committee to floor in a day or two, and hearings are often announced the afternoon before. This plan adds one temporary scheduled task for those nine weeks, then retires it.

## What the task does, every run

1. **Branch** from the latest `main` (the session's assigned `claude/<name>` branch).
2. **Run the checker** (`python3 -I tools/check.py`). Passed `next` dates on `body: legislature` docket cards are the first to-do items.
3. **Find new bills.** Read the Legislature's daily lists of introduced bills for both chambers and its bill search for the watch terms below. A bill qualifies when its text or title touches:
   - the code sections HB 2014 (2025) created or amended (take the list from the enrolled bill, linked on the `hb2014` docket card), or 145 CSR 20 (approved by HB 4983);
   - data centers, High Impact Data Centers, microgrid districts, certified sites, or the Office of Economic Development's certification process;
   - local control, zoning preemption, or county/municipal authority over these projects;
   - PSC capacity or rate rules aimed at large loads (150 CSR 41 and anything that amends it);
   - water withdrawal or notice requirements tied to large industrial users.
4. **Draft a docket card** for each new qualifying bill: `id` (bill number, lowercase), `body: legislature`, `title` (the bill's own short title), `where` and `case` (bill number), `stage` (`prefiling` for introduced, `open` once in committee, `awaiting` on the governor, `closed` when passed or dead), `stamp`, `next`, a plain-language `summary` drawn only from the bill text or the Legislature's own summary, and `sources` (the bill status page first). New cards go under **Needs your call** in the PR, as the desk shift does for new PSC cases.
5. **Move existing cards.** For each tracked bill, compare the status page with the card: committee referrals, committee votes, readings, floor votes (with the tally, from the journal or the status page), amendments adopted, and the other chamber's action. Update `stage`, `stamp`, `next`, and add a `desk.json` line per real movement.
6. **Events.** Committee agendas that list a tracked bill, public hearings, and floor votes scheduled in advance go into `events.json` (`type: legislature`) with the agenda as the source. Same-day agendas still go in; the calendar feed is useful even after the fact.
7. **Checker and feeds** until 0 errors (`tools/check.py`, then `tools/build_feeds.py`).
8. **Mercer's audit** (makenomistakes, Heavy tier, independent subagent), same as the desk shift. Vote counts, bill numbers, and committee names are the load-bearing facts.
9. **Open a pull request** titled `Session desk: <date>`. Description: every change with its source, Needs your call, remaining checker warnings, Firecrawl calls used, the audit footer. Never merge. If nothing moved, open no PR and say "no movement" in the summary.

**Fenced in the same way as the desk shift:** no project status changes, no network connections, no named private people, no edits to `reads.json`. Never fetch `psc.state.wv.us`. Quotes from floor debate only with a link to where they were said (the Legislature's video archive or a news report).

## Schedule

| Setting | Proposal | Why |
|---|---|---|
| Days | Tuesday to Saturday | Each run reports the previous day's floor and committee action; Monday's action lands Tuesday. The Monday desk shift already runs Mondays. |
| Time | 7:07 a.m. Eastern | After Rook's Read (6:17) so the two rarely touch the same files at once, and before most committees meet. |
| First run | Wed Jan 14, 2027 | Day one is mostly organizational; the first bill lists post that day. |
| Last run | Sat Mar 14, 2027 | Catches the final night's votes. |
| Wind-down | Tuesdays only, Mar 17 to about Apr 7, 2027 | Bills waiting on the governor. The governor's deadline after adjournment is assumed to be 15 days (WV Constitution Art. VII, §14) ⚠ confirm before relying on it. |
| End | Disable the task after the last wind-down run | It is temporary by design. |

## Overlap with the other runs

- **Monday desk shift:** during session mode it skips the Legislature source in step 5 (the session task owns it) but keeps reading the interim schedule after Mar 13.
- **Rook's Read:** unchanged. Rook can cite a session-desk card once it is merged; he never reads an unmerged branch.
- **Merge conflicts:** the session task and the desk shift can both touch `docket.json`, `events.json` and `desk.json`. Merge the older PR first; the newer one rebases on its next run. If you skip a day's PR, the next run re-derives from the status pages, so nothing is lost.

## Costs and caps (soft assumptions, overrule any)

- Firecrawl cap: **10 calls a run.** Bill status and agenda pages usually load with plain fetch; bill text is often a PDF.
- Model: the wvaihub Project default (Opus 5.5), like the other two tasks. Project tasks cannot pin a different model, so a cheaper model would mean running it outside the Project.
- Roughly 40 runs in session plus 4 wind-down runs.
- About 10 to 15 minutes of your review a day during session.

## Blocks

- **Hard:** the task needs your approval to be created, and it has to be created inside the wvaihub Project so each run's PR lands here.
- **Hard:** if the Legislature's site blocks automated fetching during session (it has not so far), the task falls back to news reports and every item it adds carries ⚠ Verify.
- **Soft:** the watch terms in step 3 are a starting list. Bills that matter but use other words (tax credits, sales-tax exemptions for equipment) will be missed unless you add terms.
- **Soft:** the 2027 session dates come from section 6 of `update-plan.md`; re-confirm them on the Legislature's site in early January.

## Decisions for you

1. Approve the task as drafted, or change the days, time, or cap.
2. Confirm the watch terms, and add any bills you already know will be filed.
3. Should the session task also post a short daily "what moved" line to the site's desk log only, or should Rook's Read pick that up?
