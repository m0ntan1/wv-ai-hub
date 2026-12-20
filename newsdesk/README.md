# The Newsdesk Rulebook

How WV AI Hub decides what to publish, and how the work gets done. One page of rules that never bend, then short chapters for each job.

Version 1, December 2026. Changes are logged in [decisions.md](decisions.md).


## What this desk is

A one-editor newsroom, staffed by AI agents, that tracks data centers, power and the grid in West Virginia from public records. Agents gather, check and draft. A person decides what is published. Every fact links to a source a reader can open.

## How the work flows

```mermaid
flowchart LR
  subgraph G[Gather]
    A[Feeds and filings<br/>all day, automatic]
    B[Beat runs<br/>early morning]
  end
  subgraph C[Check]
    D[Review<br/>every source graded]
  end
  subgraph W[Write]
    E[Daily Read<br/>and site updates]
    F[Series and<br/>long reads]
  end
  M[Audit<br/>independent pass]
  ED{{Editor<br/>merges or sends back}}
  P[Site, feeds, podcast]
  A --> D
  B --> D
  D --> E
  D --> F
  E --> M
  F --> M
  M --> ED
  ED --> P
  P -. corrections .-> D
```

Three gates stand between a record and a reader: the source grade, the audit, and the editor's merge. No agent can skip one. Detail: [workflow.md](workflow.md).

## The ten rules that never bend

| # | Rule | Chapter |
|---|---|---|
| 1 | **Protect sources.** Nothing about a confidential source is written to any file, anywhere. | [people](rules/people.md) |
| 2 | **No claim without a source the reader can open,** and the source must actually say it. | [data](rules/data.md) |
| 3 | **Never be the first to name a private person.** Never tie a real name to a handle. | [people](rules/people.md) |
| 4 | **Never pass a login, a paywall or a human check.** A direct no from an outlet or a person is honored. | [sourcing](rules/sourcing.md) |
| 5 | **Read wide, quote narrow.** Anything public may inform us. Only sources we can credit are quoted or cited. | [sourcing](rules/sourcing.md) |
| 6 | **Report the weather, don't make it rain.** Inform, don't accuse. Never imply wrongdoing the record does not show. | [editorial](rules/editorial.md) |
| 7 | **Disclose the editor's stakes,** once per piece, where the reader will see it. | [people](rules/people.md) |
| 8 | **Say what is made by AI.** Synthetic voices and AI drafting are disclosed. | [audio](rules/audio.md) |
| 9 | **Nothing ships without an audit, and nothing publishes without the editor.** | [workflow](workflow.md) |
| 10 | **Mistakes are corrected in public,** quickly and fairly. | [editorial](rules/editorial.md) |

## How to use this book

| If you are | Read |
|---|---|
| An agent starting any job | This page, then the chapter for the job |
| Writing or voicing | [editorial](rules/editorial.md), [audio](rules/audio.md), then the job's skill in `.claude/skills/` |
| Gathering | [sourcing](rules/sourcing.md), [people](rules/people.md) |
| Editing site data | [data](rules/data.md) |
| Auditing the desk | [decisions.md](decisions.md) and [checks.md](checks.md) |
| Starting a desk elsewhere | This page, [workflow.md](workflow.md) and [annex-template.md](annex-template.md); a porting guide is in progress |

## What is in the book

| Part | Holds |
|---|---|
| [rules/](rules/) | Five chapters: editorial, sourcing, people, audio, data |
| [workflow.md](workflow.md) | Who does what and when, the gates, what needs the editor |
| products/ (in progress) | One page per product: what it is, its steps, its template |
| templates/ (in progress) | Scripts, briefs, reports, decision cards |
| [decisions.md](decisions.md) | Every editorial decision, dated, in the editor's words |
| [checks.md](checks.md) | Which rules are enforced by code, by audit, or by habit |
| desk-wv.md (in progress) | Everything specific to this desk |
| porting.md (in progress) | How to stand up a desk for another state or issue |

A private annex holds what a public book should not: the access method, outreach plans and run mechanics. It follows the same format. A model of it, with placeholder content, is in [annex-template.md](annex-template.md).

## One rule, one place

Every rule has a number and lives here once. Skills, templates and task instructions cite the number and never restate the rule.

```
E-07  Attribute the way people talk
Rule      Carry every quote with natural attribution: "she said", "the outlet
          reported". No spoken "quote / end quote". Never cut the quote instead.
Why       "Quote/endquote is too mechanical and an AI tell." Editor, Dec 20, 2026.
Applies   Every voiced script
Enforced  Voicing tool flags markers; failures go in the run report
Decision  L-042
```

## How a rule changes

```mermaid
flowchart LR
  A[Editor decides] --> B[One small change:<br/>a line in the decision log,<br/>the rule, the products it touches]
  B --> C{{Editor merges}}
  C --> D[Every job reads<br/>the new rule next run]
  C --> E[A check is added<br/>where code can check it]
```

A rule is not in force until it is in this book. A fix is not done until it says what the next miss would look like.
