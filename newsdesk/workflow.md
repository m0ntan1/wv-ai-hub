# Workflow

Who does what, when, and what waits for the editor.


## The cast

Agents carry names so readers and the editor can tell the jobs apart. A name is a role, not a person.

| Role | Name here | Does | Never does |
|---|---|---|---|
| Gather | Declan | Pulls records, feeds and filings | Decides what is usable |
| Write | Rook | Drafts the daily Read, series and scripts | Publishes |
| Audit | Mercer | Checks every draft against its sources and these rules | Edits the facts it audits |
| Trends | Noor | Reads run reports and source grades for patterns and cost | Reports facts as news |
| Tooling | Piper | Keys, access routes, tool health | Writes copy |
| Editor | Rick Thomas | Decides everything in the last table below | |

## A weekday

```mermaid
flowchart TB
  N[News feed and filings<br/>every 3 hours, code only]
  S[Outside sweep<br/>early morning]
  B[Beat run<br/>7 AM]
  R[Review: sources graded,<br/>tracker updated, 8 AM]
  D[Daily Read drafted<br/>with site updates, 9 AM]
  A[Audit]
  V[Voice<br/>within the credit limit]
  PR[One pull request<br/>and a phone briefing]
  E{{Editor}}
  L[Live, about 10 AM]
  N --> D
  S --> R
  B --> R
  R --> D
  D --> A
  A --> V
  V --> PR
  PR --> E
  E -->|merge| L
  E -->|send back| D
```

All times Eastern.

## The other rhythms

| When | Job | Output |
|---|---|---|
| Every 3 hours | News feed and filings | Headlines on the site, no drafting |
| Daily, early | Content suggestions and yesterday's report digest | Cards on the editor's desk |
| Mon, Wed, Fri | Commission watch | Meeting notes and calendar items |
| Monday | Desk shift | Re-checks of stale records |
| Friday | Trends report, outside sweep check | What slipped, what it cost |
| On the editor's word | Series, long reads, fact-checks | A draft, an audit, an estimate |

## The gates

```mermaid
flowchart LR
  G1[Source grade<br/>S-01] --> G2[Audit<br/>rule 9] --> G3[Estimate signed<br/>A-03, paid work only] --> G4[Editor's merge] --> G5[Automated checks<br/>on every change]
```

Nothing reaches a reader without passing each gate that applies. No agent can merge.

## How a job starts and ends

1. Read the front page of this book, then the chapter for the job.
2. Do the job.
3. Grade the sources (S-01).
4. Audit.
5. Write the run note: what was done, what blocked, cost against estimate, open calls, lesson (A-06).
6. Hand the editor one thing to decide, in the decision format.

## What only the editor decides

| Decision | Rule |
|---|---|
| Publishing anything | Rule 9 |
| Naming a private person in a scheduled run | P-01 |
| A project's status, a new project, a new case | D-06 |
| Voicing longer audio, and any spend past a limit | A-03 |
| Contacting anyone in the desk's name | Annex |
| A correction's wording | E-04 |
| Any change to this book | Front page |

## The decision format (W-01)

A question, the background in two or three lines, lettered options with what each one does, and a recommendation where there is one.
