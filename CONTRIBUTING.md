# Reviewing and contributing

Thanks for taking a look. WV AI Hub is a public record of West Virginia's data center and power buildout, with a source on every line. Sharp eyes make it better.

## Before anything else: tips never go in an issue

Issues and pull requests on GitHub are **public**, forever. If you have a tip, a document, or anything that could identify you or someone else, use the private form at **[wvaihub.com/contact](https://wvaihub.com/contact)**. Name and email are optional. We protect our sources.

## What helps most

1. **Corrections.** A fact is wrong, out of date, or the source doesn't say what we say it does. Open a [Correction](https://github.com/m0ntan1/wv-ai-hub/issues/new?template=correction.yml) issue with the page, the line, and a public source. Fixes are listed on the [Receipts page](https://wvaihub.com/receipts#corrections).
2. **Missing records.** A project, hearing, filing, court case or meeting we don't have. Link the public record.
3. **Sources and feeds.** A newsroom, agency page or open-data feed we should read. We read public records, public pages and the news, quote briefly, credit by name and link every time. We never get around a paywall or a login.
4. **Code and data review.** Bugs, accessibility, performance, security (security goes through [private reporting](SECURITY.md), not an issue), and anything that would make the repo easier to fork for another state.
5. **Fairness.** If a page reads as one-sided, tell us where. Every side should get its strongest version.

## House rules (short version)

Try to stay calm. Facts first, opinion labelled. No accusations without an official finding. Every side gets its strongest version. Disclose your stake. We name private people only when they've already been named in public, and never first. Full list on the [About page](https://wvaihub.com/about#house-rules).

## How changes land

- The site is static: HTML, CSS, JavaScript modules, and JSON in `data/`. See [README](README.md) and [DOCS.md](DOCS.md).
- Run `python3 -I tools/check.py` before a pull request. Errors must be fixed. Warnings are the to-do list.
- Every entry in `data/` needs a public source URL. Unconfirmed items are marked ⚠ Verify.
- Much of the site is drafted by AI agents (see [How a Read gets made](https://wvaihub.com/desk)). Every change, ours and yours, is a pull request that the editor reviews before it goes live.

## About the editor

The editor, Rick Thomas, works in AI, is a bitcoiner, and owns land on the proposed MARL power line route, where he has filed a protest. That stake is disclosed once on every piece it touches (rulebook P-05). Judge the work by its sources.
