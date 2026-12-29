#!/usr/bin/env python3
"""Voice a cleared Rook's Read with ElevenLabs (phase 2 of the Money Desk).

The audio is made from a SPOKEN SCRIPT, not from the page text: audio/rook/<id>.script.md, written by
Rook for the ear and checked against the cleared Read (see .claude/skills/rooks-read/SKILL.md, step 6).
Each "## name" section is voiced as its own clip, with the sections on either side sent as context so
the delivery flows. The clips are joined with short pauses, the show's music is mixed under the intro and
outro (see MUSIC below), and the episode is normalized to -16 LUFS (two-pass) with ffmpeg.

Then every section is transcribed (ElevenLabs speech-to-text) and compared with the script:
  * every quotation in the script must be heard word for word;
  * the section's words must match the script closely (MIN_MATCH).
A section that fails is re-voiced only if retakes are allowed (MAX_RETAKES, default 0), and the best take is kept. If a quotation
still fails, the audio is written anyway but the receipt lists it under "needs_ear_check", the script
exits with status 3, and the pull request must say so. Nothing publishes until the editor merges.

Writes audio/rook/<id>.mp3, sets the Read's "audio" field, and writes a receipt to
audio/rook/<id>.voice.json (model, takes, match scores, credits used). Standard library plus ffmpeg.

Environment (never commit these; in the cloud they live in the environment's settings):
  ELEVENLABS_API_KEY   required
  ROOK_VOICE_ID        required: the saved voice for Rook (made once in ElevenLabs Voice Design)
  DECLAN_VOICE_ID, MERCER_VOICE_ID, PIPER_VOICE_ID
                       optional: override the saved desk voices in VOICES below. Voice IDs are not secrets.
                       The Road So Far is voiced by Rook alone (editor, Dec 7 2026); the desk voices are
                       kept for a later episode that calls for them.
  ELEVENLABS_MODEL     optional, default eleven_v4. On this account v4 billed about 0.45 credits per
                       character on Dec 10 2026 (CREDITS_PER_CHAR): a 3,900-character script is roughly 1,750 credits.

Usage:
  python3 -I tools/voice_read.py --dry-run [id]   # parse and check the script, print a credit estimate; no API calls
  python3 -I tools/voice_read.py [id]             # voice one Read (default: newest cleared Read with no audio)
  python3 -I tools/voice_read.py --test           # voice one short line to /tmp; touches nothing in the repo
  python3 -I tools/voice_read.py --episode SCRIPT.md OUT.mp3 [--dry-run]
  python3 -I tools/voice_read.py --episode SCRIPT.md OUT.mp3 --signoff "Editor, Dec 20 1:36 PM ET, about 5,600 credits"

Credits (rulebook A-03): a daily Read job stops taking retakes at 7,000 credits (newsdesk/checks.json) and prints what failed,
so the editor can be asked with a failure description (--limit N for that one run). Longer audio has no limit and is never
voiced without --signoff, which is written to the receipt beside the estimate and the credits used.
                                                   # voice a standalone Hubcast script (any path), e.g. a Road So Far
                                                   # piece; writes OUT.mp3 and OUT.voice.json, touches no Read.
                                                   # Rook reads every section unless a header names another voice

VOICES. A section header may name its speaker in brackets: "## card [Declan]". No bracket means Rook,
which is the house format for The Road So Far: Rook reads every section and credits the research team
(Declan, Mercer, Piper) by name in the script.
Every voice gets the same SAY list (MARL = "marl") and the same transcript check. The desk voices were
designed Dec 7, 2026 in Rook's family (mostly neutral American, faint West Virginia lilt): see VOICES.
  --no-music (or ROOK_MUSIC=off)                   # voice without the intro/outro music
  --retakes N (or ROOK_RETAKES=N)                  # allow N extra takes per failing section (default 0)

ROAD SO FAR FRAME (editor, Dec 10 2026; template in the project's series/script-template.md). --episode checks it:
  * the intro carries ONE AI line, "I'm Rook Calloway, an AI persona with a synthetic voice." (Apple 1.11), and no
    other disclosure; no section is named "disclosure";
  * the outro says the research team are AI personas and points to "the About page" for disclosures.

MUSIC (assets/audio/music/rook-bed.flac, the first 20 s of "Vibe Review General", made on Suno Pro;
license receipt in assets/audio/music/LICENSE.md). The bass drops at 11.05 s; bars are 2.75 s.
  * Intro: Rook's cold open, then "I'm Rook Calloway, ...". The music comes in under the cold open on a
    bar line, timed so the bass hits 0.15 s after the word "Calloway" ends (word times come from the
    speech-to-text check). Low under the voice, a short swell at the drop, then it fades out.
  * Outro: the music comes in 1 s before the outro's first word. Bars 1-3 repeat as needed so the bass
    drops 0.8 s after the last word, into silence; it rings for 3 s, then 2.2 s of silence ends the file.
  * If the music file is missing the Read is voiced without music, with a warning. Never a reason to fail.
Only Reads that Mercer has CLEARED are voiced.
"""
import json, os, re, sys, shutil, subprocess, tempfile, uuid, difflib, urllib.request, urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
READS = ROOT / 'data' / 'reads.json'
AUDIO = ROOT / 'audio' / 'rook'
API = 'https://api.elevenlabs.io/v1'
MIN_MATCH = 0.90          # word-level similarity a section's transcript must reach
MAX_RETAKES = int(os.environ.get('ROOK_RETAKES', '0'))   # extra takes per failing section. Default 0 (editor, Dec 10 2026:
                          # one take per section; mismatches go to the ear check). --retakes N or ROOK_RETAKES=N overrides.
RULES = json.loads((ROOT / 'newsdesk' / 'checks.json').read_text())   # numbers and word lists shared with tools/check.py
CREDITS_PER_CHAR = RULES['audio']['creditsPerChar']   # what eleven_v4 billed on this account, Dec 10 2026 (first takes); for the estimate
CREDIT_LIMIT = RULES['audio']['creditLimitDailyRead']   # rulebook A-03: one daily Read job, retakes included. --limit N raises it
                          # for one run, only after the editor has seen what failed and said yes. Longer audio (--episode) has
                          # no limit; it needs the editor's sign-off on the estimate instead (--signoff).
PAUSE_AFTER_INTRO, PAUSE = 0.9, 0.8
MUSIC = ROOT / 'assets' / 'audio' / 'music' / 'rook-bed.flac'
DROP, BAR = 11.05, 2.75   # where the bass drops in the bed, and one bar, in seconds
UNDER, SWELL = 0.178, 0.355   # music gain under the voice (-15 dB) and at the intro drop (-9 dB)
OUTRO_DROP_GAIN = 0.63        # -4 dB: the outro drop plays alone
RING, RING_FADE, TAIL = 3.0, 1.3, 2.2
TEST_LINE = ("Up in Barbour County, folks spent Monday telling a transmission company what they think of a power line "
             "that doesn't have a route yet. I'm Rook Calloway, and this is a test of Rook's Read.")


# ------------------------------------------------------------------ script
# Who can speak. Rook's ID comes from the environment (required); the desk voices have saved defaults
# (ElevenLabs Voice Design, Dec 7 2026, picked by the editor) that an environment variable can override.
VOICES = {
    'rook':   ('ROOK_VOICE_ID', None),
    'declan': ('DECLAN_VOICE_ID', 'iA5o3PKmvt8mxjqQaWpZ'),   # "DECLAN CROSS"
    'mercer': ('MERCER_VOICE_ID', 'ipGFETLlkMlBoUcs5xO2'),   # "MERCER LANG"
    'piper':  ('PIPER_VOICE_ID', 'wx5S2arA8rcpsdTgp4UI'),    # "PIPER COMBS"
}

def voice_id(who):
    env, default = VOICES[who]
    v = os.environ.get(env) or default
    if not v: sys.exit(f'Set {env} first.')
    return v

def parse_script(path, with_voice=False):
    """Sections of a spoken script: [(name, text)], or [(name, text, voice)] with with_voice.
    Everything after a line '---' is notes, not spoken. "## name [Declan]" sets the speaker; default Rook."""
    txt = re.split(r'^---\s*$', path.read_text(), maxsplit=1, flags=re.M)[0]
    out = []
    for n, head, b in re.findall(r'^## (\S+)([^\n]*)\n(.*?)(?=^## |\Z)', txt, re.S | re.M):
        b = b.strip()
        if not b: continue
        m = re.search(r'\[(\w+)\]', head)
        who = m.group(1).lower() if m else 'rook'
        out.append((n, b, who) if with_voice else (n, b))
    return out

def quotes(text):
    return [q.strip() for q in re.findall(r'["“]([^"”]{3,})["”]', text)]

def words(t):
    return re.sub(r'[^a-z0-9 ]', ' ', t.lower().replace('-', ' ').replace('’', "'").replace("'", '')).split()

def squash(t):
    return ''.join(words(t))

def wording(text, where='the script'):
    """Rulebook E-07 and E-08: no spoken quote markers, and gaps are "what we're looking into"."""
    probs = []
    for key, fix in (('quoteMarkers', 'attribute it the way people talk ("she said", "the outlet reported"); never drop the quote'),
                     ('gapWording', 'say what we are looking into instead')):
        rule = RULES[key]
        for pat in rule['patterns']:
            for m in re.finditer(pat, text, re.I):
                around = ' '.join(text[max(0, m.start() - 40):m.end() + 40].split())
                probs.append(f'{rule["rule"]}: {where} says "{m.group(0).strip()}" (…{around}…); {fix}')
    return probs

def cost(text):
    return len(text) * CREDITS_PER_CHAR

def check_script(r, secs):
    """Problems that stop a run before any credits are spent."""
    probs = []
    names = [n for n, _ in secs]
    if not secs: probs.append('the script has no "## name" sections')
    if names and names[-1] != 'outro': probs.append('the last section must be "outro" (the spoken disclaimer)')
    spoken = ' '.join(b for _, b in secs)
    if 'not investment advice' not in spoken.lower(): probs.append('the outro must say "not investment advice"')
    if 'synthetic voice' not in spoken.lower(): probs.append('the script must say Rook has a synthetic voice')
    intro = secs[0][1].lower() if secs else ''
    if 'rook calloway' not in intro or 'synthetic voice' not in intro:
        probs.append('the intro must give the cold open, then "I\'m Rook Calloway, an AI persona with a synthetic voice." '
                     '(Apple asks for the AI disclosure up front, and the music\'s bass lands on his name)')
    if r.get('anthropic') and 'anthropic' not in spoken.lower(): probs.append('anthropic is true: the spoken script must disclose the conflict')
    page = ' '.join(r['body'])
    for q in quotes(page):
        if squash(q) not in squash(spoken): probs.append(f'quotation from the page is not verbatim in the script: "{q}"')
    for n, b in secs:
        if len(b) > 4500: probs.append(f'section {n} is {len(b)} characters; split it (limit 4,500)')
        probs += wording(b, f'section {n}')
    return probs


# ------------------------------------------------------------------ ElevenLabs
def key():
    k, v = os.environ.get('ELEVENLABS_API_KEY'), os.environ.get('ROOK_VOICE_ID')
    if not k or not v: sys.exit('Set ELEVENLABS_API_KEY and ROOK_VOICE_ID first.')
    return k, v

def call(req, what):
    try:
        with urllib.request.urlopen(req, timeout=300) as resp: return resp.read()
    except urllib.error.HTTPError as e:
        sys.exit(f'ElevenLabs {what} returned {e.code}: {e.read()[:300]!r}')
    except urllib.error.URLError as e:
        sys.exit(f'ElevenLabs {what} failed: {e.reason}')

# How Rook says local names. Applied to the text sent to text-to-speech only; the script, the page and the
# transcript check keep the written form. Lowercase on purpose: eleven_v4 reads "MARL" as letters and "Marl" as
# "marrow", but "marl" as the one-syllable word (tested 2026-12-04: heard "Marl", 0.28 s).
SAY = [
    (r'\bM-?A-?R-?L\b', 'marl'),   # the Mid-Atlantic Resiliency Link: locals say "marl" (rhymes with snarl), never M-A-R-L
    # Appalachia and Appalachian: locals say app-uh-LATCH-uh and app-uh-LATCH-un, never LAY (editor, Dec 28, 2026:
    # "fix all versions of the word"; decision L-047). The written form is hit or miss on eleven_v4 (Dec 28 test: 1 of 4
    # takes of "Appalachian Power" said LAY, as did the Dec 28 Read's first one); the respellings measured LATCH every take.
    # Speech-to-text still hears "Appalachia(n)", so the transcript check is unchanged. Covers -n, -ns, 's, any case.
    (r'(?i)\bappalachian(s?)\b', r'Appalatchin\1'),
    (r'(?i)\bappalachia\b', 'Appalatcha'),
    # Giga and every word built on it (Mountaineer GigaSystem, gigawatt, gigabit): a hard G and a short i, GIG-uh, like
    # "gig" (editor, Dec 29, 2026: "Giga is mispronounced"; decision L-048). The written form is hit or miss on eleven_v4:
    # in the Dec 29 Read two of three "Gigasystem"s measured GEE-ga and one GUY-ga. Speech-to-text hears every version
    # as "GigaSystem", so the transcript check can't tell them apart; check by ear or with a first-vowel formant measure.
    (r'(?i)\bgiga[- ]?system\b', 'Gigga-System'),
    (r'\b[Gg]iga(?=watt|bit|byte|hertz|joule|ton|flop|scale|factory|\b)', lambda m: m.group()[0] + 'igga'),   # not "gigantic"
    (r'\bGIGA([A-Z]*)\b', lambda m: 'Gigga' + m.group(1).lower()),
]

def spoken(text):
    for pat, say in SAY:
        text = re.sub(pat, say, text)
    return text

def tts(text, model, prev=None, nxt=None, who='rook'):
    k, _ = key()
    v = voice_id(who)
    text, prev, nxt = spoken(text), prev and spoken(prev), nxt and spoken(nxt)
    body = {'text': text, 'model_id': model}
    if prev: body['previous_text'] = prev
    if nxt: body['next_text'] = nxt
    req = urllib.request.Request(f'{API}/text-to-speech/{v}?output_format=mp3_44100_128', data=json.dumps(body).encode(),
                                 headers={'xi-api-key': k, 'Content-Type': 'application/json', 'Accept': 'audio/mpeg'}, method='POST')
    return call(req, 'text-to-speech')

def stt(mp3):
    k, _ = key()
    b = uuid.uuid4().hex
    body = (f'--{b}\r\nContent-Disposition: form-data; name="model_id"\r\n\r\nscribe_v1\r\n'
            f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="clip.mp3"\r\nContent-Type: audio/mpeg\r\n\r\n').encode() \
           + mp3 + f'\r\n--{b}--\r\n'.encode()
    req = urllib.request.Request(f'{API}/speech-to-text', data=body, method='POST',
                                 headers={'xi-api-key': k, 'Content-Type': f'multipart/form-data; boundary={b}'})
    d = json.loads(call(req, 'speech-to-text'))
    ws = [(w['text'], w['start'], w['end']) for w in d.get('words', []) if w.get('type', 'word') == 'word']
    return d.get('text', ''), ws

def credits_used():
    try:
        k, _ = key()
        req = urllib.request.Request(f'{API}/user/subscription', headers={'xi-api-key': k})
        return json.loads(urllib.request.urlopen(req, timeout=60).read())['character_count']
    except Exception:
        return None


# ------------------------------------------------------------------ checking a take
def score(text, heard):
    a, b = words(text), words(heard)
    ratio = difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()
    missed = [q for q in quotes(text) if squash(q) not in squash(heard)]
    return ratio, missed

def good(ratio, missed):
    return ratio >= MIN_MATCH and not missed


# ------------------------------------------------------------------ audio assembly
def ff(*a):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *a], check=True)

def seconds(f):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(f)],
                                capture_output=True, text=True, check=True).stdout.strip())

def word_end(ws, word=None, last=False):
    """End time of the last word matching `word` (or of the last word), from speech-to-text word times."""
    alts = {'calloway': ('calloway', 'callaway', 'caloway', 'kalloway')}.get(word, (word,))   # speech-to-text spells it several ways
    hits = [w for w in ws if word is None or any(x in squash(w[0]) for x in alts)]
    return (hits[-1][2] if last or word else hits[0][2]) if hits else None

def music_plan(intro_dur, intro_words, outro_at, outro_dur, outro_words):
    """Where the music goes, in seconds on the voice track. Pure arithmetic, so it can be checked without audio."""
    mono = 'aresample=44100,aformat=channel_layouts=mono'
    name_end = word_end(intro_words, 'calloway')
    cue = 'Calloway' if name_end is not None else 'end of intro (no "Calloway" in the transcript)'
    t_drop1 = (name_end if name_end is not None else intro_dur) + 0.15
    offs = [round(DROP - BAR * k, 2) for k in (4, 3, 2, 1)]          # bar lines 0.05, 2.80, 5.55, 8.30
    song_off = next((o for o in offs if t_drop1 - (DROP - o) >= 0.8), offs[-1])
    t_in1 = t_drop1 - (DROP - song_off)
    lead = max(0.0, -t_in1)                                             # very short cold open: music starts first
    first = outro_words[0][1] if outro_words else 0.0
    last = word_end(outro_words, last=True) or outro_dur
    t_in2, t_drop2 = outro_at + first - 1.0, outro_at + last + 0.8
    A, F = (0.05, BAR * 3 + 0.05), (0.05, DROP)                         # bars 1-3 (loop), bars 1-4 (run-in with the fill)
    segs, tot = [F], F[1] - F[0]
    while tot < t_drop2 - t_in2:
        segs.insert(0, A); tot += A[1] - A[0]
    return {'lead': lead, 'intro_cue': cue, 'intro_music_in': round(t_in1 + lead, 2), 'intro_bass': round(t_drop1 + lead, 2),
            'song_offset': song_off, 'outro_music_in': round(t_in2 + lead, 2), 'outro_bass': round(t_drop2 + lead, 2),
            'outro_loops': len(segs) - 1, '_segs': segs, '_trim': tot - (t_drop2 - t_in2),
            'length': round(t_drop2 + lead + RING + TAIL, 2), '_mono': mono}

def mix_music(voice, plan, out):
    """Render the intro music and the outro music as their own files, then lay them under the voice."""
    m, mono, work = plan, plan['_mono'], Path(out).parent
    pre = DROP - m['song_offset']
    vol = f"volume='if(lt(t,{pre}),{UNDER},if(lt(t,{pre + 2}),{SWELL},{SWELL}*max(0,1-(t-{pre + 2})/3.5)))':eval=frame"
    intro = work / 'm-intro.wav'
    ff('-ss', str(m['song_offset']), '-t', str(pre + 6), '-i', str(MUSIC), '-af', f'{mono},afade=t=in:d=0.8,{vol}', str(intro))
    pieces = []                                    # outro: looped bars, the run-in with the fill, then the drop ringing out
    for i, (a, b) in enumerate(m['_segs']):
        a = a + m['_trim'] if i == 0 else a
        f = work / f'm-seg{i}.wav'
        ff('-ss', f'{a:.3f}', '-t', f'{b - a:.3f}', '-i', str(MUSIC), '-af', f'{mono},afade=t=in:d=0.02,afade=t=out:st={b - a - 0.02:.3f}:d=0.02', str(f))
        pieces.append(f)
    drop = work / 'm-drop.wav'
    ff('-ss', str(DROP), '-t', str(RING), '-i', str(MUSIC), '-af', f'{mono},afade=t=out:st={RING - RING_FADE}:d={RING_FADE},volume={OUTRO_DROP_GAIN / UNDER}', str(drop))
    pieces.append(drop)
    outro = work / 'm-outro.wav'
    ins = sum((['-i', str(f)] for f in pieces), [])
    ff(*ins, '-filter_complex', ''.join(f'[{i}:a]' for i in range(len(pieces))) + f'concat=n={len(pieces)}:v=0:a=1,afade=t=in:d=1.0,volume={UNDER}[o]',
       '-map', '[o]', str(outro))
    ms = lambda t: int(round(t * 1000))
    fc = (f"[0:a]{mono},adelay={ms(m['lead'])},apad=pad_dur={RING + TAIL + 2}[v];"
          f"[1:a]adelay={ms(m['intro_music_in'])}[m1];[2:a]adelay={ms(m['outro_music_in'])}[m2];"
          f"[v][m1][m2]amix=inputs=3:duration=first:normalize=0,atrim=0:{m['length']}[out]")
    ff('-i', str(voice), '-i', str(intro), '-i', str(outro), '-filter_complex', fc, '-map', '[out]', str(out))

def loudnorm(src, out):
    """Two-pass loudness normalization to -16 LUFS, true peak -1.5 dB, then MP3."""
    meas = subprocess.run(['ffmpeg', '-nostats', '-i', str(src), '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json',
                           '-f', 'null', '-'], capture_output=True, text=True).stderr
    j = json.loads(meas[meas.rindex('{'):])
    af = (f"loudnorm=I=-16:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
          f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    ff('-i', str(src), '-af', af, '-ac', '1', '-ar', '44100', '-c:a', 'libmp3lame', '-b:a', '96k', str(out))

def join(clips, out, words=None, music=True):
    """Join the section clips with pauses, add the music (unless off or missing), normalize. Returns (duration, music receipt)."""
    if not shutil.which('ffmpeg'): sys.exit('ffmpeg is not installed.')
    work = Path(tempfile.mkdtemp(prefix='rook-join-'))
    ins, fc, cat, at, starts = [], '', '', 0.0, []
    for j, c in enumerate(clips):
        pad = PAUSE_AFTER_INTRO if j == 0 else (0.3 if j == len(clips) - 1 else PAUSE)
        ins += ['-i', str(c)]
        fc += f'[{j}:a]aresample=44100,aformat=channel_layouts=mono,apad=pad_dur={pad}[a{j}];'
        cat += f'[a{j}]'
        starts.append(at); at += seconds(c) + pad
    fc += f'{cat}concat=n={len(clips)}:v=0:a=1[out]'
    voice = work / 'voice.wav'
    ff(*ins, '-filter_complex', fc, '-map', '[out]', str(voice))
    receipt, mixed = None, voice
    if music and not MUSIC.exists():
        print(f'WARNING: {MUSIC.relative_to(ROOT)} is missing; voicing without music.', file=sys.stderr)
    elif music and words is not None and len(clips) > 1:
        plan = music_plan(seconds(clips[0]), words[0], starts[-1], seconds(clips[-1]), words[-1])
        mixed = work / 'mixed.wav'
        mix_music(voice, plan, mixed)
        receipt = {k: v for k, v in plan.items() if not k.startswith('_')}
        receipt['file'] = str(MUSIC.relative_to(ROOT))
    loudnorm(mixed, out)
    shutil.rmtree(work, ignore_errors=True)
    return round(seconds(out), 1), receipt


# ------------------------------------------------------------------ main
def check_episode(secs):
    """Checks for a standalone Hubcast script (no Read behind it). Problems stop the run before credits."""
    probs, names = [], [n for n, _, _ in secs]
    if not secs: probs.append('the script has no "## name" sections')
    if names and names[-1] != 'outro': probs.append('the last section must be "outro"')
    for n, b, who in secs:
        if who not in VOICES: probs.append(f'section {n} names an unknown voice [{who}]; use one of {", ".join(VOICES)}')
        if len(b) > 4500: probs.append(f'section {n} is {len(b)} characters; split it (limit 4,500)')
        probs += wording(b, f'section {n}')
    intro = secs[0][1].lower() if secs else ''
    if 'rook calloway' not in intro or 'synthetic voice' not in intro:
        probs.append('the intro must say "I\'m Rook Calloway, an AI persona with a synthetic voice." (Apple AI disclosure; the music cues on his name)')
    others = sorted({who for _, _, who in secs if who != 'rook'})
    if others and not all(w in intro for w in others):
        probs.append(f'the intro must name the other AI voices in this episode ({", ".join(o.title() for o in others)}) so the AI disclosure covers them')
    if secs and 'synthetic voice' not in ' '.join(b for _, b, _ in secs).lower():
        probs.append('the script must say the voices are synthetic')
    if any(n.lower().startswith('disclos') for n in names):
        probs.append('no "disclosure" section: disclosures go to the About page pointer in the outro (editor, Dec 10 2026)')
    # The episode title may name MARL ("number ten: The MARL counties."); only the rest of the intro is checked.
    intro_body = re.sub(r'number [a-z -]+:[^.]*\.', '', intro)
    if 'disclos' in intro_body or 'anthropic' in intro_body or 'marl' in intro_body.replace('marlinton', ''):
        probs.append('the intro must not carry disclosures beyond the one AI line; move them to the outro (editor, Dec 10 2026)')
    outro = secs[-1][1].lower() if secs else ''
    if 'about page' not in outro:
        probs.append('the outro must point listeners to the About page for our disclosures (editor, Dec 10 2026)')
    if 'ai persona' not in outro:
        probs.append('the outro must say the research team are AI personas')
    return probs

def episode(path, out, model, dry, music, signoff=None):
    """Voice a standalone multi-voice script to OUT, with a receipt beside it. Touches no Read."""
    log = lambda *m: print(*m, file=sys.stderr)
    secs = parse_script(Path(path), with_voice=True)
    probs = check_episode(secs)
    chars = sum(len(b) for _, b, _ in secs)
    log(f'Episode {Path(path).name}: {len(secs)} sections, {chars} characters, model {model}.')
    if probs:
        for p in probs: log('  SCRIPT: ' + p)
        sys.exit('Fix the script before voicing it. No credits spent.')
    if dry:
        for n, b, who in secs: log(f'  {n:10} {who:7} {len(b):5} chars  {len(quotes(b))} quote(s)')
        log(f'  Estimate: about {round(chars * CREDITS_PER_CHAR):,} credits for one take of every section ({CREDITS_PER_CHAR}/char); '
            f'retakes allowed: {MAX_RETAKES}. Post this to the editor and wait for the go.')
        return
    estimate = round(chars * CREDITS_PER_CHAR)
    if not signoff:
        sys.exit(f'Longer audio is never voiced without the editor\'s sign-off on the estimate (rulebook A-03). Estimate: about '
                 f'{estimate:,} credits. Post it, wait for the go, then run again with --signoff "who said yes, when, to what number". '
                 'No credits spent.')
    before = credits_used()
    work = Path(tempfile.mkdtemp(prefix='hubcast-voice-'))
    clips, receipt, ear, heard_words = [], [], [], []
    for i, (n, b, who) in enumerate(secs):
        # Context only from the same speaker, so one voice's delivery doesn't bleed into another's.
        prev = secs[i - 1][1] if i and secs[i - 1][2] == who else None
        nxt = secs[i + 1][1] if i + 1 < len(secs) and secs[i + 1][2] == who else None
        takes = []
        for t in range(1 + MAX_RETAKES):
            mp3 = tts(b, model, prev, nxt, who)
            heard, ws = stt(mp3)
            ratio, missed = score(b, heard)
            takes.append((ratio, missed, mp3, ws))
            log(f'  {n:10} {who:7} take {t + 1}: match {ratio:.3f}' + (f', MISSED QUOTE {missed}' if missed else ''))
            if good(ratio, missed): break
        best = max(takes, key=lambda x: (not x[1], x[0]))
        p = work / f'{i:02d}-{n}.mp3'; p.write_bytes(best[2]); clips.append(p); heard_words.append(best[3])
        receipt.append({'section': n, 'voice': who, 'chars': len(b), 'takes': len(takes), 'match': round(best[0], 3), 'missed_quotes': best[1]})
        if not good(best[0], best[1]): ear.append({'section': n, 'match': round(best[0], 3), 'missed_quotes': best[1]})
    out = Path(out); out.parent.mkdir(parents=True, exist_ok=True)
    dur, music_rec = join(clips, out, heard_words, music)
    shutil.rmtree(work, ignore_errors=True)
    after = credits_used()
    rec = {'script': str(path), 'model': model, 'voices': {w: voice_id(w) for w in sorted({w for _, _, w in secs})},
           'characters': chars, 'duration_s': dur, 'sections': receipt, 'needs_ear_check': ear, 'music': music_rec,
           'estimate': estimate, 'signoff': signoff, 'retakes_allowed': MAX_RETAKES,
           'credits_used': (after - before) if before is not None and after is not None else None,
           'note': 'credits_used is the account counter before and after; it can lag by a minute.'}
    out.with_suffix('.voice.json').write_text(json.dumps(rec, indent=1) + '\n')
    m, s = divmod(int(dur), 60)
    log(f'Wrote {out} ({m}:{s:02d}, {out.stat().st_size // 1024} KB) and its receipt. Credits used: {rec["credits_used"]}.')
    if ear:
        log('NEEDS EAR CHECK (a missed quote is a failed attribution: put it in the run report, rulebook E-07): ' + '; '.join(f'{e["section"]} (match {e["match"]}, missed {e["missed_quotes"]})' for e in ear))
        sys.exit(3)

def main():
    global MAX_RETAKES
    if '--retakes' in sys.argv:
        i = sys.argv.index('--retakes'); MAX_RETAKES = int(sys.argv[i + 1]); del sys.argv[i:i + 2]
    limit, signoff = CREDIT_LIMIT, None
    if '--limit' in sys.argv:
        i = sys.argv.index('--limit'); limit = int(sys.argv[i + 1]); del sys.argv[i:i + 2]
    if '--signoff' in sys.argv:
        i = sys.argv.index('--signoff'); signoff = sys.argv[i + 1].strip(); del sys.argv[i:i + 2]
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    dry = '--dry-run' in sys.argv
    model = os.environ.get('ELEVENLABS_MODEL', 'eleven_v4')
    log = lambda *m: print(*m, file=sys.stderr)

    if '--episode' in sys.argv:
        if len(args) != 2: sys.exit('Usage: voice_read.py --episode SCRIPT.md OUT.mp3 [--dry-run] [--no-music] [--signoff "who, when, estimate"]')
        music = '--no-music' not in sys.argv and os.environ.get('ROOK_MUSIC', 'on').lower() != 'off'
        return episode(args[0], args[1], model, dry, music, signoff)

    if '--test' in sys.argv:
        out = Path(tempfile.gettempdir()) / 'rook-voice-test.mp3'
        out.write_bytes(tts(TEST_LINE, model))
        log(f'Wrote {out} ({out.stat().st_size // 1024} KB, {len(TEST_LINE)} characters, model {model}).')
        return

    data = json.loads(READS.read_text())
    cleared = [r for r in data['reads'] if r.get('mercer', {}).get('status') == 'CLEARED']
    if args: r = next((x for x in cleared if x['id'] == args[0]), None)
    else: r = next((x for x in sorted(cleared, key=lambda x: x['d'], reverse=True) if not x.get('audio')), None)
    if not r: sys.exit('No cleared Read to voice (check the id, or every cleared Read already has audio).')

    sp = AUDIO / f'{r["id"]}.script.md'
    if not sp.exists(): sys.exit(f'No spoken script at {sp.relative_to(ROOT)}. Write it first (rooks-read skill, step 6).')
    secs = parse_script(sp)
    probs = check_script(r, secs)
    chars = sum(len(b) for _, b in secs)
    log(f'Read {r["id"]}: {len(secs)} sections, {chars} characters, model {model}.')
    if probs:
        for p in probs: log('  SCRIPT: ' + p)
        sys.exit('Fix the spoken script before voicing it. No credits spent.')
    if dry:
        for n, b in secs: log(f'  {n:8} {len(b):5} chars  {len(quotes(b))} quote(s)')
        log(f'  Estimate: about {round(chars * CREDITS_PER_CHAR):,} credits ({CREDITS_PER_CHAR}/char); retakes allowed: {MAX_RETAKES}; '
            f'limit for this job: {limit:,}.')
    estimate = round(chars * CREDITS_PER_CHAR)
    if estimate > limit:
        sys.exit(f'One take of this script is about {estimate:,} credits, over the {limit:,} limit for a daily Read job (rulebook A-03). '
                 'Shorten the script, or ask the editor with this message and run again with --limit N. No credits spent.')
    if dry: return

    before = credits_used()
    spent, stops = 0.0, []
    work = Path(tempfile.mkdtemp(prefix='rook-voice-'))
    clips, receipt, ear, heard_words = [], [], [], []
    for i, (n, b) in enumerate(secs):
        prev = secs[i - 1][1] if i else None
        nxt = secs[i + 1][1] if i + 1 < len(secs) else None
        takes = []
        later = sum(cost(x) for _, x in secs[i + 1:])   # first takes still owed; a retake may never eat into them
        for t in range(1 + MAX_RETAKES):
            if t and spent + cost(b) + later > limit:
                stops.append({'section': n, 'match': round(takes[-1][0], 3), 'missed_quotes': takes[-1][1],
                              'why': f'a retake would pass the {limit:,}-credit limit (about {round(spent + later):,} already committed)'})
                log(f'  {n:8} NO RETAKE: {stops[-1]["why"]}')
                break
            mp3 = tts(b, model, prev, nxt); spent += cost(b)
            heard, ws = stt(mp3)
            ratio, missed = score(b, heard)
            takes.append((ratio, missed, mp3, ws))
            log(f'  {n:8} take {t + 1}: match {ratio:.3f}' + (f', MISSED QUOTE {missed}' if missed else ''))
            if good(ratio, missed): break
        best = max(takes, key=lambda x: (not x[1], x[0]))
        p = work / f'{i:02d}-{n}.mp3'; p.write_bytes(best[2]); clips.append(p); heard_words.append(best[3])
        receipt.append({'section': n, 'chars': len(b), 'takes': len(takes), 'match': round(best[0], 3), 'missed_quotes': best[1]})
        if not good(best[0], best[1]): ear.append({'section': n, 'match': round(best[0], 3), 'missed_quotes': best[1]})

    out = AUDIO / f'{r["id"]}.mp3'
    out.parent.mkdir(parents=True, exist_ok=True)
    music = '--no-music' not in sys.argv and os.environ.get('ROOK_MUSIC', 'on').lower() != 'off'
    dur, music_rec = join(clips, out, heard_words, music)
    shutil.rmtree(work, ignore_errors=True)
    after = credits_used()
    r['audio'] = f'audio/rook/{r["id"]}.mp3'
    READS.write_text(json.dumps(data, indent=1, ensure_ascii=False) + '\n')
    rec = {'id': r['id'], 'model': model, 'voice_id': os.environ['ROOK_VOICE_ID'], 'script': f'audio/rook/{r["id"]}.script.md',
           'characters': chars, 'duration_s': dur, 'sections': receipt, 'needs_ear_check': ear, 'music': music_rec,
           'estimate': estimate, 'credit_limit': limit, 'retakes_allowed': MAX_RETAKES, 'limit_stops': stops,
           'credits_used': (after - before) if before is not None and after is not None else None,
           'note': 'credits_used is the account counter before and after; it can lag by a minute.'}
    (AUDIO / f'{r["id"]}.voice.json').write_text(json.dumps(rec, indent=1) + '\n')
    m, s = divmod(int(dur), 60)
    log(f'Wrote {out.relative_to(ROOT)} ({m}:{s:02d}, {out.stat().st_size // 1024} KB), set the Read\'s audio field, '
        f'and wrote the receipt. Credits used: {rec["credits_used"]} (estimate {estimate:,}, limit {limit:,}).')
    if stops:
        log('CREDIT LIMIT REACHED (rulebook A-03). To go past it, send the editor this: ' +
            '; '.join(f'{x["section"]}: match {x["match"]}, missed {x["missed_quotes"]}, {x["why"]}' for x in stops))
    if ear:
        log('NEEDS EAR CHECK (a missed quote is a failed attribution: put it in the run report, rulebook E-07): ' + '; '.join(f'{e["section"]} (match {e["match"]}, missed {e["missed_quotes"]})' for e in ear))
        sys.exit(3)

if __name__ == '__main__':
    main()
