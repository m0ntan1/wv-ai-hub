# The private annex: a model

Every desk keeps some things out of its public book: how it reaches records, who it has asked for what, and what a run costs. This page shows the shape of that private annex with placeholder content, so an auditor can see what exists and a new desk can copy the structure.


## Why an annex at all

| Kept private | Reason |
|---|---|
| Access method | Publishing it invites blocking and misreading |
| Outreach plans and contact notes | People spoke to us, not to the public |
| Run mechanics and costs | Operational, and changes weekly |
| Anything about confidential sources | **Not kept anywhere.** See rule 1. The annex has no section for it. |

The annex follows the same format as the public book: numbered rules, a decision log, one rule in one place. It lives in a private repository with history.

## Layout

```
annex/
  README.md        What is here and who may read it
  access.md        How the desk reaches public records
  grades.md        Every source and its current grade
  outreach.md      Who we have asked, for what, and what they said
  friction.md      Sources that are hard to reach, and why
  runs.md          Scheduled jobs, limits and budgets
  conflicts.md     The editor's stakes, and how each is handled
  decisions.md     Decisions that belong to the sections above
```

## access.md

The steps a run takes to open a public page, in order, and the points where it must stop.

| Step | What the run tries | Moves on when |
|---|---|---|
| 1 | `<plain request that names the desk>` | `<condition>` |
| 2 | `<second method>` | `<condition>` |
| 3 | `<third method>` | `<condition>` |
| 4 | `<another route to the same record>` | Nothing is left to try |

| Stop | What it is | What the run does |
|---|---|---|
| H1 | A login we do not have | Stops. Logs it. |
| H2 | A paywall | Stops. Uses only what is shown before it. |
| H3 | A human check | Stops. Logs it. |
| H4 | A direct no from the owner | Stops for good. Logs who and when. |
| H5 | A notice to slow down | Stops that site for the run. |
| H6 | A refusal from our own tools | Stops. Does not look for a way around. |

Site-specific routes go below the tables, one short entry each: `<site>`, `<what works>`, `<date tested>`.

## grades.md

One row per source. Set at the end of a run, confirmed by the auditor.

| Source | Kind | Grade | May we quote it | Basis | Last checked |
|---|---|---|---|---|---|
| `<State regulator docket>` | Public record | On record | Yes | Public filing | `<date>` |
| `<Regional daily>` | News | On record | Short quotes, with credit | Fair use | `<date>` |
| `<Subscriber outlet>` | News | Background | Headline and link only | Paywall past the summary | `<date>` |
| `<One-person newsletter>` | Personal site | Not usable | No | Needs the owner's permission | `<date>` |

## outreach.md

| Who | Asked for | Date | Channel | Answer | On record | Next step |
|---|---|---|---|---|---|---|
| `<Agency records office>` | `<Bulk access to filings>` | `<date>` | `<email>` | `<pending>` | `<yes or no>` | `<follow up on date>` |

A hold on outreach, if one is in force, is stated at the top with its end date and the decision number.

## friction.md

| Source | What happens | Since | Stop | Worked around by | Ask planned |
|---|---|---|---|---|---|
| `<County site>` | `<Refuses automated readers>` | `<date>` | `<none, H3...>` | `<Step 3>` | `<yes, after review>` |

## runs.md

| Job | When | Reads | Writes | Limit per run | Budget |
|---|---|---|---|---|---|
| `<Beat run>` | `<weekdays, 7 AM>` | `<source sheet>` | `<run report>` | `<N page reads>` | `<cost>` |
| `<Review>` | `<weekdays, 8 AM>` | `<run report>` | `<graded report>` | `<N>` | `<cost>` |
| `<Daily brief>` | `<weekdays, 9 AM>` | `<graded report>` | `<draft for the editor>` | `<N>` | `<cost>` |

Each job's instruction is one line: read the rulebook, then do the job. The job's own steps live in its product page.

## conflicts.md

| Stake | Stories it touches | Handling | Decision |
|---|---|---|---|
| `<Editor owns land on a proposed route>` | `<That project>` | Disclosed once per piece | `<L-000>` |
| `<Editor has a past tie to a party>` | `<That case>` | Disclose or recuse | `<L-000>` |

The public book carries the disclosure itself. This file carries the reasoning.

## decisions.md

Same columns as the public log: number, date, decision, the editor's words, what it replaced, the rule. Numbers carry a prefix so the two logs never collide: `<A-001>`.

## What an auditor can ask for

The annex is private, not secret from oversight. On request the editor can show the layout above filled in, with names in outreach.md withheld. The grades file and the stop list are the two most useful for judging how the desk treats sources.
