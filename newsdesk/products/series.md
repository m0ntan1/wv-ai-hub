# Series and long reads

Multi-part baseline reporting, each part a page and an episode.

| | |
|---|---|
| **When** | On the editor's word only |
| **Rules** | E-01 to E-08, S-01 to S-07, S-09, P-01 to P-06, A-01 to A-06 |
| **Checked by** | Voicing tool refuses to voice without the sign-off and refuses marker and gap wording. Checker: receipt, wording, quotes kept. |
| **How-to** | `tools/series_add.py`, `tools/voice_read.py --episode` |
| **Templates** | [series script frame](../templates/series-script.md), [run note](../templates/run-note.md) |
| **Ends with** | A run note, and one thing for the editor to decide |

## Steps

1. Outline, then draft from records opened in this run.
2. Independent audit.
3. Spoken script from the [series frame](../templates/series-script.md); dry-run the estimate.
4. The editor signs off on the estimate; then voice.
5. The editor listens and says it can ship; then a pull request.
