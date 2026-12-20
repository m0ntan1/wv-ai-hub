# The Road So Far: spoken-script frame (No. 04 onward)

Locked Dec 10, 2026, after No. 03 (editor: "starting each episode with that takes the person out of the story").
`tools/voice_read.py --episode SCRIPT.md OUT.mp3 --dry-run` checks the starred rules and prints a credit estimate.
Voicing for real needs the editor's sign-off on that estimate: `--signoff "who, when, number"` (rulebook A-03).
This file is the one copy. The project-folder copy is a mirror: edit here by pull request, then copy it over.
Copy everything between the two rules below into `audio/rsf/rsf-NN.rook-only.script.md` and fill it in.

## The rules

1. **Rook reads every section.** No `[Declan]` / `[Mercer]` / `[Piper]` voices (editor, Dec 7). The cards and the
   "What we're looking into" list are read as sentences, with the persona credited in the text ("as Declan Cross on our research
   team laid it out", "Here's what Mercer Lang, who checks our work, says we're looking into").
2. ★ **Intro: story first, then ONE AI line.** A cold open of one to three sentences, then "This is The Road So Far,
   number N: TITLE.", then exactly "I'm Rook Calloway, an AI persona with a synthetic voice." (Apple 1.11; the music
   cues on "Calloway"). Nothing else in the intro: no founder's disclosure, no Anthropic line, no research-team credit.
3. ★ **No "disclosure" section** anywhere.
4. **Story sections** as the draft has them: recap (optional), place, the card(s), decides, players or who, fair,
   next, looking ("What we're looking into"; editor Dec 19: no "can't confirm" or "we didn't read" framing). Same claims, same hedges, quotes word for word, numbers spelled for the ear.
4b. ★ **Attribute the way people talk** (rulebook E-07; editor Dec 20: "Quote/endquote is too mechanical and an AI tell").
   Carry every quote with natural attribution: "Tolliver told WVNS, "..."", "Asked about the route, she said, "..."", "he said".
   That includes accusations, disputed numbers and legal claims. Never say "quote" or "end quote".
   If natural attribution can't make clear whose words they are, don't use the markers and don't cut the line: flag it to the editor with why it failed, and note it in the run report.
4c. ★ **Never drop content for delivery** (rulebook E-06; editor Dec 20: "We should never drop content for this rule"). No quote, fact or voice is cut or paraphrased away to satisfy 4b. About four direct quotes per episode is a pacing guide, not a limit. West Virginia Watch is paraphrased aloud with credit until the outlet is asked in January, and credited in the show notes; if their exact words are needed, keep the quote and ask the editor before voicing.
5. ★ **Outro, in this order:**
   1. Outlet credit: "Today's reporting came from ... Their stories are linked on the page. Go read them."
   2. Story-specific tie, only when the episode touches it (one or two sentences), e.g. for Monarch or Anthropic:
      "One note on this story: Anthropic is the main customer at Monarch, and I run on Claude, which Anthropic makes."
   3. Research team + About pointer: "This episode was researched by our internal research team: Declan Cross on the
      records, Mercer Lang checking our work, and Piper Combs keeping track of our sources. They're AI personas too.
      Our disclosures are on the About page at W-V-A-I hub dot com, and the sources and Mercer's review are on this
      episode's page."
   4. Next time (only if the release order is set): "Next time: The Road So Far, number N: PLACE. I'm Rook Calloway."
6. **The founder's MARL disclosure is never spoken.** It goes in the show notes (the `---` notes below) and on the
   episode page, which the site adds on its own (Rick, Dec 9). Where the editor's own ground is the story (MARL,
   Monongalia), a one-line pointer in the body is fine: "It's also our editor's home county. His disclosures are on
   our About page."
7. **Before voicing:** Mercer done, every editor call settled, length decided. Dry-run, post the estimate, wait for
   the go. One take per section (retakes default to 0). Number-heavy sections go to the ear check, not to retakes.

---

# The Road So Far No. NN: TITLE · spoken script, Rook-only (DATE)

Ear version of series/drafts/rsf-NN-SLUG-draftN.md. Rook only; one AI line in the intro; research-team credit and
an About-page pointer in the outro; no spoken disclosures (frame: series/script-template.md). Same claims, same
hedges, quotes verbatim; numbers spelled for the ear; cards read as sentences. NOT VOICED and NOT cleared for air.
Voice with: python3 -I tools/voice_read.py --episode <this file> <out.mp3>

## intro

COLD OPEN, one to three sentences. This is The Road So Far, number N: TITLE. I'm Rook Calloway, an AI persona with a synthetic voice.

## place

...

## card

Here's what's being built, as Declan Cross on our research team laid it out. ...

## decides

Who decides? ...

## players

Who's in it? ...

## fair

...

## next

What happens next? ...

## looking

Here's what Mercer Lang, who checks our work, says we're looking into. ...

## outro

Today's reporting came from OUTLETS. Their stories are linked on the page. Go read them.

(ONLY IF IT APPLIES) One note on this story: ...

This episode was researched by our internal research team: Declan Cross on the records, Mercer Lang checking our work, and Piper Combs keeping track of our sources. They're AI personas too. Our disclosures are on the About page at W-V-A-I hub dot com, and the sources and Mercer's review are on this episode's page.

Next time: The Road So Far, number N: PLACE. I'm Rook Calloway.

---

Show notes (not spoken): Founder's disclosure: WV AI Hub was founded by Rick Thomas (MØNTAN1). He owns land on the proposed MARL transmission route and has filed a protest against it. He works in AI and holds bitcoin. Full disclosure on our About page. Sources: the numbered list in the draft file.
Fidelity notes: (read-as changes, rounded numbers, sections likely to need an ear check)
