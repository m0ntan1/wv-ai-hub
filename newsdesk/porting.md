# Starting a desk somewhere else

The rulebook is built to be copied. Another state, or another issue, keeps the rules and replaces the local parts.

```mermaid
flowchart LR
  K[Keep<br/>front page, rules,<br/>workflow, checks] --> R[Rewrite<br/>desk page, products,<br/>source lists]
  R --> N[Start new<br/>decision log,<br/>private annex]
  N --> T[Test<br/>run the checker,<br/>one dry run per product]
```

## Keep, rewrite, start new

| Part | Do | Why |
|---|---|---|
| [Front page](README.md) and its ten rules | Keep | They are not about West Virginia |
| [Rules chapters](rules/) | Keep the rules. Replace each "Why" with your own editor's words as you adopt it | A rule you cannot explain is a rule that slips |
| [Workflow](workflow.md) | Keep the gates. Rename the cast, reset the clock | The three gates are the design |
| [Checks](checks.md), `checks.json` | Keep. Set your own limits and dates | Code holds the rules that people forget |
| [Desk page](desk-wv.md) | Rewrite | Beat, agencies, stakes, settings |
| [Products](products/) | Keep what you will run; delete the rest | Start with site data and one written product |
| [Decision log](decisions.md) | Start new at L-001. Keep ours only as a reference | Your log is your history |
| [Annex model](annex-template.md) | Fill in privately, in a separate private repository | Access routes and outreach do not belong in public |

## First week

1. Write the desk page: beat, scope test, editor, stakes, the bodies that hold your records.
2. List your sources and grade each one before the first run (S-01).
3. Fill the private annex: access routes, the stops (S-03), who may be contacted and when.
4. Run the site checker on an empty data set; fix what it asks for.
5. Do one dry run of each product, audit it, and log every call the editor makes as a decision.
6. Publish nothing until an editor has merged it (rule 9).

## What we learned the hard way

- A rule said once in a chat is gone by the next run. Put it in the book the same day, by a small change, with its decision line.
- One copy of every rule. Skills, prompts and templates cite numbers.
- Test a fix against history and against the next likely miss, not only the example that was reported.
- If code can check a rule, write the check. Every repeat problem here came from a rule held only by habit.
- Estimates before spending, and a note after, or costs drift.
