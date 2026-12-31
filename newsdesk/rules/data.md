# Data rules

For every fact held in the site's data.


Rule numbers match the [decision log](../decisions.md). "To build" marks a check that does not exist yet; see [checks](../checks.md).

| # | Rule | Enforced by |
|---|---|---|
| D-01 | No claim without a source | Checker |
| D-02 | Observed means we opened it | Audit |
| D-03 | Leads live in the data | Follow-ups script lists what is due |
| D-04 | One weak source means a flag | Checker warns on open flags |
| D-05 | Connections are documented | Checker requires a source on each; audit |
| D-06 | Status labels are ours | Checker; audit |
| D-07 | Stale is wrong | Checker ages every record |
| D-08 | Off-beat items stay off | Fetcher and checker share one block list; thin matches are raised to the editor |

### D-01  No claim without a source

| | |
|---|---|
| **Rule** | Every fact links to a source the reader can open, and the source must actually say it: the number, the name, the date. |
| **Why** | The whole site rests on it. |
| **Applies** | All site data |
| **Enforced** | Checker |
| **Decision** | house rule |

### D-02  Observed means we opened it

| | |
|---|---|
| **Rule** | An item is "observed" only when the primary record was opened. News, search results and third-party copies are leads. |
| **Why** | A lead reported as a fact is how errors start. |
| **Applies** | Tracker, site data |
| **Enforced** | Audit |
| **Decision** | L-026 |

### D-03  Leads live in the data

| | |
|---|---|
| **Rule** | A lead is a tracked row with a next-check date, not a note. |
| **Why** | Notes get lost; rows come due. |
| **Applies** | Tracker |
| **Enforced** | Follow-ups script lists what is due |
| **Decision** | L-029 |

### D-04  One weak source means a flag

| | |
|---|---|
| **Rule** | A fact resting on one weak source is marked for verification, with the reason written out, until a better source confirms it. |
| **Why** | Readers should see our doubt. |
| **Applies** | All site data |
| **Enforced** | Checker warns on open flags |
| **Decision** | house rule |

### D-05  Connections are documented

| | |
|---|---|
| **Rule** | A link between people or companies is shown only when a record documents it. Never inferred. |
| **Why** | An inferred tie is an accusation. |
| **Applies** | Network and people data |
| **Enforced** | Checker requires a source on each; audit |
| **Decision** | house rule |

### D-06  Status labels are ours

| | |
|---|---|
| **Rule** | Labels like "contested" are editorial and say so. A label changes only with a dated, sourced event. A status field in an agency's document database or index is metadata, not that event: a permit decision comes only from the agency's notice or the signed permit. |
| **Why** | Keeps judgment visible. |
| **Applies** | Projects, cases |
| **Enforced** | Checker; audit |
| **Decision** | house rule; L-049 |

### D-07  Stale is wrong

| | |
|---|---|
| **Rule** | Records carry the date they were last checked. Past its window, a record is re-checked or flagged. |
| **Why** | A true fact goes false by sitting. |
| **Applies** | All site data |
| **Enforced** | Checker ages every record |
| **Decision** | house rule |

### D-08  Off-beat items stay off

| | |
|---|---|
| **Rule** | Obituaries and other items that only match a keyword are blocked by the outlet's own section label and by shape. An item that passes on a thin match is kept, marked, and raised to the editor after it posts. |
| **Why** | Private people, off the beat. |
| **Applies** | News feed |
| **Enforced** | Fetcher and checker share one block list. The fetcher marks thin matches; the checker lists them for 14 days until the editor keeps or removes each |
| **Decision** | fix, Dec 19, 2026; L-044 |
