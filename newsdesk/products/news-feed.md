# News feed and filings

Headlines and company filings, collected by code. No drafting, no summaries of our own.

| | |
|---|---|
| **When** | Every three hours, automatic |
| **Rules** | D-08, E-02, S-06 |
| **Checked by** | Fetcher and checker read one block list (`data/news-sources.json`). |
| **How-to** | `tools/fetch_news.py`, `tools/fetch_filings.py` |
| **Templates** | none |
| **Ends with** | A run note, and one thing for the editor to decide |

## Steps

1. Read each outlet's feed and the filings index.
2. Keep on-beat items; block sections and patterns on the shared list.
3. Mark thin matches with the reason; they stay up and are raised to the editor as a question.
4. Commit to the site.
