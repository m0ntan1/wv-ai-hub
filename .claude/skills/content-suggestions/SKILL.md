---
name: content-suggestions
description: The daily content-suggestions check for WV AI Hub. Finds events in the 10-day, 3-day, 1-day and after-event windows, drafts social posts and pitches, and puts them on the editor's Review desk with Approve and Skip buttons; builds what the editor approved (catch-up article PRs, episode hand-offs to Rook). Use when the scheduled suggestions task fires, or on /content-suggestions.
---

# Content suggestions: the daily check

> **Rules:** the [Newsdesk Rulebook](../../../newsdesk/README.md) holds the rules and wins over this skill. For this job read `newsdesk/rules/sourcing.md`, `people.md` and `editorial.md`, cite rules by number in cards and reports, and list any place this skill disagrees with the book in your summary.

The editor (Rick Thomas) decided on Dec 2, 2026: no fixed cadence for county rundowns. Claude suggests, the editor chooses. This check runs every morning, reads the calendar, and puts suggestions on the Review desk. **It never posts to social media, never merges, and never publishes.** Social posts are the editor's, by hand.

Spec: the "Content suggestions tied to dates and events" draft (project files, `wvaihub/backlog/content-suggestions-workflow.md`). The editor chose all the recommended options on Dec 2, 2026: suggestions on the Review desk, a small daily task, windows of 10, 3 to 5, and 1 day before plus up to 7 days after, and catch-up articles as news-feed items that also show on the county page.

## 0. Set up

1. `git fetch origin main` and work from `origin/main` on the branch this session gives you.
2. Review desk: `https://claude.ai/artifact/TzpA7EWqCmkBSeefhJmDb2`. You read and write its database with the ArtifactData tool, collection `suggestions`. If you cannot reach it, do the work anyway and post the suggestions as one message in this run's thread instead (same fields, plain text). Say at the top that the desk was unreachable.
3. Read `docs/update-plan.md` section 4 (the rules). They apply to everything you draft here.

## 1. Find what is due

```
python3 -I tools/suggest_content.py            # JSON; add --text for a quick look
```

It lists every suggestion whose window is open today (Eastern), with a stable `id` (`<event id>--<stage>`), the county page, the county calendar feed, the last episode (the newest CLEARED Rook's Read tagged to the county, or to one of its projects), the desk-log items since that episode (catch-up), and headlines since the event (after). The script only reads `data/`.

**Before a meeting, the page has to be right.** Also run `python3 -I tools/check.py` and collect every WARN line ending `Re-check it before the event`. For each `catchup` or `reminder` card you write, add to its note the records that line names ("Page check due before this event: projects/google, docket/google-air"), so the editor sees it beside the post. You do not edit those records; Rook's morning shift re-checks and stamps them (rooks-read step 1b).

Then list the desk's `suggestions` collection. **Skip any id that is already there**, whatever its status. A window stays open for several days so a missed morning is caught the next day; it must not make a second card.

## 2. Decide and draft (one card per new suggestion)

For each new id, check the event first: open its sources. If the date, place or time changed, say so on the card and add it to the "Important updates" list (`updates/<id>` on the desk) so the next desk shift fixes `data/events.json`. Do not edit data in this run.

| Stage | Card | Draft |
|---|---|---|
| `promo` (10 to 6 days out) | "Boone town hall Dec 3. Last Boone episode: Nov 14." | A social post for the editor to post as himself: Facebook length (60 to 120 words) plus a short version (under 280 characters). It links the county page and, if there is one, the last episode. |
| `catchup` (5 to 3 days out) | "4 things happened since Nov 14. Want a catch-up article?" | The list of what happened, each with its source, and a two-line pitch. The article itself is written only after the editor approves (step 3). |
| `reminder` (2 to 1 days out) | "Reminder post for tomorrow." | A short post: what, when, where, how to take part (the event's `how`), the county page link. |
| `after` (up to 7 days after) | "WTRF and the Gazette covered it. New episode or skip?" | A 3-line outline from the coverage you opened, and your recommendation. |

Rules for the `after` stage: write the card when coverage appears. If none appears, write one card on the window's last day ("No coverage found. Skip or add a note?") and recommend skip. Headlines in `coverage` are leads; open each one before you say what it reported.

**Blocked sites:** gather fully, grade at the end (rule 11, editor, Dec 17, 2026). Government and public sources, the PSC and news sites included: try a plain request that names WV AI Hub first; for anything it can't read, work the ladder in the editor's private access playbook (`/mnt/project-files/wvaihub/charter/access-playbook.md`; counts toward your Firecrawl cap; mark it `direct` in the ledger). Only rule 11's stops end a read: a login, a paywall, a CAPTCHA or challenge, a direct no, a rate-limit or address-block notice, or a refusal from your own tools. If you can't reach the playbook, use plain requests only and list what you couldn't open. Grade every source you used (on record / background / not usable) in your report; cards and drafts cite only on-record sources. If a coverage link sits behind a paywall or login, is a personal blog or website, or belongs to an outlet that told us no (rule 11 in `docs/update-plan.md`), don't work around it. Append a row to the data-access log at `/mnt/project-files/wvaihub/inbox/data-access-log.md` (`date | site/office | what we need | why blocked | outreach status | next step`, with outreach status `not started`) if you can reach it, and say so in your report (and under "Needs your call" in any pull request).

**News sites (incl. RSS outlets with an AI-crawler opt-out):** from Dec 6, 2026 (editor's fair-use rule, rule 11) read them with our tools: a named request first, then the access playbook. Use stays the same: short quotes, credit, link, Mercer's originality pass; tag the source `fair-use`. Guardrails (editor confirmed Dec 6): never past a paywall or login, personal blogs and websites stay off without permission, and an outlet that told us no (see the data-access log) is headline and link only. **Public social-media posts are fair game** (editor, Dec 7): credit the platform and account, link the post, give the date posted; nothing behind a login; credit the poster as they identify themselves: a handle-only poster gets the handle, never a real name found elsewhere (that stays internal), and a person named elsewhere by real name is never tied to their handle: no real name and handle together for one private person, either direction (public figures, meaning elected officials, government staff and public board members and chairs, may be named with their accounts); borderline cases go under "Needs your call" (rule 4).

Statewide events get no `promo` or `reminder` (the script leaves them out). Standing meetings (`needsAgendaCheck: true`) become a card only if the posted agenda has a data-center, zoning, utility or tax item; cite the agenda.

**You may recommend skipping.** A routine meeting with no data-center item, an event the last episode already covered, a third card about the same county in a week: write the card with `recommend: "skip"` and one line on why. The editor decides.

### Writing the drafts

- Inform, don't accuse. Report the heat, don't add to it. Neutral wording about every side; say who hosts an event, plainly, and don't endorse a side. A partisan host is named as the host, nothing more.
- Every fact in a draft comes from the event's sources, the site's data, or an article you opened. No new claims.
- Link `https://wvaihub.com/counties/<slug>` (never the old `/#/county/` links). Add the county calendar feed (`countyFeed`) as "Add the dates to your calendar" on promo posts.
- If the event has a `verify` note, the post says so ("Organizers' listing; confirm before you go.").
- Naming rule: no private residents unless they spoke publicly in published reporting.
- **MARL disclosure (once per piece; editor's call, Dec 9, 2026):** a draft that mentions MARL carries "Disclosure: I own land on the proposed MARL route and filed a protest." one time: as the last line of a social post, or at the top of an article or pitch. Never repeat it on later MARL mentions in the same piece. Episode hand-offs to Rook leave it out: it is in every episode's show notes, not in the audio.
- The editor posts these as himself. Write in plain first person plural or neutral voice ("Here's what's coming up in Boone County"), not as Rook. Rook's voice is for episodes.
- No em dashes.

### The card (ArtifactData `set`, collection `suggestions`, doc id = the suggestion id)

```
{ "stage": "promo"|"catchup"|"reminder"|"after", "event": "<event id>", "county": "Boone", "date": "2026-12-03",
  "title": "Boone town hall on data center development, Dec 3",
  "why": "One or two lines: what is due and why now.",
  "draft": "The post, or the catch-up list and pitch, or the after-event outline.",
  "short": "Short post version (promo and reminder only)",
  "links": [{"label": "County page", "url": "https://wvaihub.com/counties/boone"}, {"label": "Last episode", "url": "..."}],
  "verify": "optional ⚠ note", "recommend": "do"|"skip", "windowCloses": "2026-11-27",
  "status": "new", "createdAt": <epoch ms>, "agent": "declan" }
```

Use one batch write for all of today's cards.

## 3. Build what the editor approved

List cards whose status the editor changed since the last run:

- `posted` or `skipped`: nothing to do.
- `approved` on a **catchup** card: write the article (step 4), open its pull request, then update the card with `status: "built"` and `result: {label: "PR #NN", url}`. Add the PR to the desk's queue (`queue/pr<NN>`, read first, never a duplicate row).
- `approved` with `choice: "episode"` or `choice: "fold"` on an **after** card: leave it as is. The next Rook's Read picks it up (`.claude/skills/rooks-read/SKILL.md`, section 1) and marks it built.
- An approved catchup card whose event has already passed: build it anyway only if the editor added a note asking for it; otherwise set `status: "expired"`.

## 4. The catch-up article (only after approval)

- 150 to 400 words, plain and sourced: what happened since the last episode, and what the upcoming event is. Same writing rules as above, and as `docs/update-plan.md` section 4. Every factual sentence carries a `[n]` marker.
- Add it to `data/articles.json` (create the file as `[]` if it does not exist), newest first:
  `{id: "<YYYY-MM-DD>-<county slug>-catchup", d, kind: "catchup", title, counties: ["Boone"], projects: [...], event: "<event id>", body: ["paragraph", ...], sources: [{n, label, url}], checked: "<YYYY-MM-DD of the audit>", audit: "makenomistakes Standard: n/n claims confirmed"}`.
- Audit it with `.claude/skills/makenomistakes/SKILL.md` at the **Standard** tier before you open the PR; put the audit date in `checked` (a plain date; `tools/check.py` rejects anything else) and the result line in `audit`.
- Run `python3 -I tools/check.py`. Fix every error.
- Open the pull request titled `Catch-up: <County> before <event short name>`, with the sources listed and the audit line. It says the site lists these articles in the news feed and on the county page once the news-feed change is merged; until then the article is data only.

## 5. Desk sync (every run, last step before Finish)

The Review desk hides done things by itself 24 hours after their timestamp, and its report blocks read report files from project files. This step keeps the PR queue true to GitHub. Full notes: project files `wvaihub/dashboard/desk-sync.md`.

1. `gh api "repos/m0ntan1/wv-ai-hub/pulls?state=all&per_page=50&sort=updated&direction=desc"`.
2. For each PR that is open, or merged or closed in the last 24 hours, `set` `queue/pr<N>` = `{num, title, url, state: "open"|"merged"|"closed", mergedAt, closedAt, agent, note, tags}`. Read the row first and keep its `note`, `tags`, `reviewedAt` and `thread`. `agent`: `"rook"` for daily Read PRs, `"declan"` for desk shift and catch-up PRs, else `""`.
3. Prune: delete `queue` rows merged or closed more than 7 days ago, `updates` with `done: true` and `doneAt` more than 7 days ago, and `suggestions` decided (`decidedAt`) or past `windowCloses` by more than 7 days, except cards still `approved` and not yet built: keep those until they are built or the editor skips them. Leave `todos`, `clips` and `outreach_contacts` alone (never delete them).
4. Outreach contacts: for each `outreach_contacts` row with no `syncedAt`, copy it into the "Contact log" table of project file `wvaihub/inbox/outreach/<source>.md` (first blank row, or append), move that source's status in `wvaihub/inbox/data-access-log.md` from `not started` to `reached out` (never backward), then set `syncedAt` = now. Never copy anything said off the record: write "off-record part not logged" instead and add an update row asking the editor to edit the desk entry. Details in `desk-sync.md` step 5.
5. Merge `meta/desk` with `refreshedAt` = now (ISO). If GitHub or the desk can't be reached, say so in the Finish message; the desk header turns red after 24 hours on its own.
6. Daily AAR digest (yesterday's runs): if project file `wvaihub/aar/<yesterday ET>-daily.md` does not exist, write it from yesterday's run notes in `wvaihub/aar/runs/<yesterday ET>.md` (and, for any scheduled run that left no note, its thread's finish message, if you can read it; otherwise list it as "no note"). Sections: runs (one line each: solid yes/no, output, fetches used of cap); patterns across runs (repeat blockers, permission refusals, fetches vs findings for the 100-call trial); open calls for the editor; lessons; growth notes for Noor (one line per agent, only if something went wrong). Add anything a run missed to `wvaihub/inbox/coverage-gaps.md`. Keep it under one page. One-off runs (source runs, drafting batches) still get their own full AAR from the thread that ran them; just link those.
7. Daily work log: if project file `wvaihub/log/<yesterday ET>.md` does not exist, write it, and add its line at the top of the Index table in `wvaihub/log/README.md` (read the README first; it has the format). Sources: PRs merged or opened yesterday (the list from step 1), yesterday's daily AAR (step 6) and any one-off AARs in `wvaihub/aar/`, and files changed yesterday in project files. Sections: the day in one paragraph, PRs, the editor's decisions (only ones already written down in AARs or PR text), runs, still open, receipts. Private file: no confidential sources, no private residents' names. If the file already exists, leave it alone.

Cards and update rows you write carry `agent: "declan"` and `thread`: this run's own project thread id (`cmsg_...`), so the editor can open the thread from the card and comment. Also merge `meta/desk.threads.sugg` = that id.

## 6. Finish

Append this run's own run note to `wvaihub/aar/runs/<today ET>.md` (format in `.claude/skills/rooks-read/SKILL.md` step 7; run name "Content suggestions"). Then post one short message in this run's thread: how many cards you added (by county), what you built, and anything you could not check. If nothing was due and nothing was approved, say so in one line. Never post to social media, never merge, never edit `data/` except `data/articles.json` in a catch-up PR.
