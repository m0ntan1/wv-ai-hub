# Rook's Read promo: how it is made

A ~2:20 promo for Rook's Read. Rook (an AI persona, synthetic voice) walks through how a Read gets made: the site, a real
Read and its sources, Mercer's check, the public pull requests on GitHub, the map, Cases, calendar and Money, and who
makes it. One voicing serves three outputs: the 16:9 video, the Hubcast trailer (`rook-promo-audio.mp3`, -16 LUFS), and
later a 9:16 cut for Shorts and Reels.

It reuses the tour video's build (`video/build.py --cut promo`). Plan and decisions: project file
`wvaihub/promo-video/plan.md`.

| File | What it does |
|---|---|
| `script.json` | The narration, one entry per scene. Audited by Mercer (makenomistakes, Heavy, independent subagent) on 2026-12-04; nine wording fixes applied. |
| `plan.json` | Shots, callouts, end card and music levels, pinned to sentences of the narration. |
| `capture.js` | Shoots the live site on its real paths (`/reads/<date>`, `/cases`, ...), the public repo and that day's Read pull request (Mercer's review), and phone-size stills. |

## Run it

```bash
node video/promo/capture.js <footage>                                  # PIN_DATE, READ, READ_PR, SITE as in the file header
python3 video/build.py --cut promo --footage <footage> --voice <voice> --song <song.wav> --work <work> --out <out> --placeholder --draft
python3 video/build.py --cut promo --footage <footage> --voice <voice> --song <song.wav> --work <work> --out <out>
```

- `--song` is the full WAV of "Vibe Review General" (Suno Pro; receipt in `assets/audio/music/LICENSE.md`; check its
  SHA-256 against the receipt). `rook-bed.flac` is only the first 20 s and is too short for the bed.
- `--voice` holds one clip per scene: `1a 1b 2 3 4 5 6 7`, voiced from `script.json` with Rook's ElevenLabs voice.

## Rules on top of the tour's

- **Rook appears as his illustrated portrait** (the site's `assets/rook-avatar.webp`) with a ring that moves with his
  actual voice. A drawing, never a realistic or lip-synced face. (Editor's choice, 2026-12-04.)
- **Music:** the song from its first note, so the bass drops right after "I'm Rook Calloway"; a low bed (-22 dB) under
  the walkthrough, lower (-26 dB) under the disclosures; for the close a second copy drops 0.8 s after the last word,
  rings 3 s, then silence. Same cue as the Hubcast intro and outro.
- **Named people stay off screen.** No People page, no case-file People rows (the case file is framed on its top half).
- **Disclosures spoken:** AI persona and synthetic voice (scene 1), runs on Claude by Anthropic and the Monarch
  anchor-tenant conflict, and the editor's MARL stake (scene 6).
- **Posting:** YouTube "altered or synthetic content" on; Meta "AI info" label on; description says Rook is an AI persona.
