# Checks

Which rules are enforced by code, which by the audit, and which only by habit. Verified against the tools on Dec 20, 2026.


## At a glance

| Enforced by | Count |
|---|---|
| Code, today | 15 rules |
| Audit only | 16 rules |
| Habit only | 5 rules |
| To build | 3 checks |

Rules enforced by code have not slipped. Rules held by habit are where every repeat problem came from.

## Enforced by code today

| Rule | Check | Tool | Fails or warns |
|---|---|---|---|
| D-01 No claim without a source | Every project, case, connection, desk line and story needs a source link | Site checker | Fails |
| D-04 One weak source means a flag | Open verification flags are listed on every run | Site checker | Warns |
| D-06 Status labels | A project needs a dated status history | Site checker | Fails |
| D-07 Stale is wrong | Records past their re-check window (10 days active, 30 people) | Site checker | Warns |
| D-07 | A forward-looking line past its review date | Site checker | Warns |
| D-08 Off-beat items | Section labels and death-notice patterns, one shared list | News fetcher and site checker | Blocks, then fails |
| D-03 Leads live in the data | Lists tracker rows whose next-check date has come | Follow-ups script | Lists |
| A-01 Say it is synthetic | First spoken section must say so | Voicing tool and site checker | Refuses to voice; fails |
| A-03 Estimate first | Dry run prints a credit estimate and spends nothing | Voicing tool | n/a |
| A-03 Credit limit, daily Read | First takes must fit in 7,000 credits; a retake that would pass the limit is not taken, and the run prints what failed so the editor can be asked | Voicing tool | Refuses before spending; stops retakes |
| A-03 Sign-off, longer audio | Will not voice without the editor's recorded sign-off on the estimate; the sign-off, estimate and credits used go in the receipt | Voicing tool | Refuses to voice |
| E-07 Attribute the way people talk | Spoken "quote" markers in a script (dated Dec 20, 2026 on); a quote the transcript misses is named as a failed attribution | Voicing tool and site checker | Refuses to voice; fails |
| E-08 "What we're looking into" | "We can't confirm" and "we didn't read" wording in pages and scripts (dated Dec 19, 2026 on) | Voicing tool and site checker | Refuses to voice; fails |
| A-04 Local names | Say-list applied before voicing | Voicing tool | n/a |
| A-05, E-05 Spoken matches written | Each take is transcribed and compared; every page quote must be heard | Voicing tool | Flags for the editor's ear |
| P-05 Disclose once | Disclosure added to every episode's show notes | Feed builder | Automatic |
| S-02 Originality | Overlap with source text | Originality tool | Reports to the audit |
| Workflow gate | A Read needs an audit record | Site checker | Fails |

## To build

Built Dec 20, 2026: B1, B2, B4, B5 (now in the table above). The limit and the word lists live in [`checks.json`](checks.json), which both tools read.

| # | Rule | Check | Where |
|---|---|---|---|
| B3 | A-06 | A release with audio needs an after-action report with estimate against actual | Site checker |
| B6 | E-06 | Every quote on the page is in the script: nothing dropped | Voicing tool (already checks spoken against page; extend to script against draft) |
| B7 | The book itself | Every rule has all five lines; every rule number cited anywhere exists; no rule text duplicated outside the book | Site checker |

## Held by the audit

E-01, E-02 (outside the feed), E-03, E-06, S-01, S-03, S-04, S-05, S-06, P-01, P-02, P-03, P-04, P-06, D-02, D-05. The audit lists the rule numbers it checked in every report.

## Held by habit

| Rule | Why no check | Plan |
|---|---|---|
| E-04 Corrections are public | Nothing detects a missed correction | Audit question on every data fix: "does this need a correction line?" |
| S-08 Reference lists as a map | A research habit | Leave |
| P-00 Protect sources | By design there is nothing to check | Leave |
| A-03 The editor's go | A person's decision | B2 records it |
| W-01 Decision format | A chat habit | Template |
