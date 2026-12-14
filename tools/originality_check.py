#!/usr/bin/env python3
"""Mercer's originality pass for a Rook's Read: copied phrasing, quote limits, and spoken attribution.

    python3 -I tools/originality_check.py 2026-12-04 --source 3=/tmp/ledger-2026-12-04/src-3.txt --json /tmp/orig.json

What it checks, for the page text (data/reads.json) and the spoken script (audio/rook/<id>.script.md):

1. Copied phrasing. Text inside quotation marks is set aside. Any run of the Read's own words that
   matches a source text word for word is reported: FAIL at --fail words or more (default 12), FLAG
   from --min words (default 8). Mercer rules on each FLAG (a proper name or an official title is fine;
   a reporter's sentence is not).
2. Quotes on the page: 15 words at most (FAIL), and found word for word in the source text when the
   source was compared in full (FLAG when not found; "not checkable" against a feed summary).
3. Spoken attribution. Every quote said aloud must name, in the same section and shortly before
   the quote (within 400 characters; "quote," is optional since Dec 14, 2026), the outlet or record it came from (the cited source's label, up to its first comma or
   parenthesis). Letters said as "W-O-W-K" count. If the script says it another way ("in its
   eight-K"), add a notes line after the script's '---':  Attribution: <first words of quote> | <words
   the script uses>. Missing attribution is a FAIL.
4. Credit for reporting. An outlet whose own reporting the page cites (a source found in data/news.json)
   must be named aloud by the end of the script section for the first paragraph that uses it (FLAG), and
   thanked in the outro (FLAG). The same notes line maps a spoken short name to an outlet:
   Attribution: Mountain State Spotlight | the Spotlight.

Source texts come from --source N=path (a page, PDF text, email or caption file Mercer saved for this
run). Without one, a source whose URL is in data/news.json is compared against the feed summary only,
and anything else is "not compared". The basis of every comparison is in the report, because a check
against a two-line feed summary is not a check against the article.

The source texts are never stored here. The report records each one's word count and SHA-256 so the
ledger can show what was compared without keeping a copy.

Exit 0: no FAIL (FLAGs may remain for Mercer). Exit 1: at least one FAIL. Exit 2: usage or missing Read.
"""
import argparse, hashlib, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
QUOTE_RE = re.compile(r'["“]([^"”]{3,})["”]')
MARK_RE = re.compile(r'\[(\d+)\]')
QUOTE_CAP = 15


def words(t):
    t = t.lower().replace('’', "'").replace("'", '')
    return re.sub(r'[^a-z0-9]+', ' ', t).split()

def squash(t):
    return ''.join(words(t))

def strip_quotes(t):
    """Our own words only: quoted spans become a break so a run can't cross them."""
    return QUOTE_RE.sub(' \x00 ', MARK_RE.sub(' ', t))

def segments(t):
    return [words(s) for s in strip_quotes(t).split('\x00')]

def shared_runs(ours, src_words, min_n):
    """Maximal runs of >= min_n consecutive words in `ours` that also appear contiguously in the source."""
    if len(src_words) < min_n: return []
    src_join = ' ' + ' '.join(src_words) + ' '
    grams = {tuple(src_words[i:i + min_n]) for i in range(len(src_words) - min_n + 1)}
    runs = []
    for seg in ours:
        i = 0
        while i <= len(seg) - min_n:
            if tuple(seg[i:i + min_n]) not in grams:
                i += 1; continue
            j = i + min_n  # grow while the longer run still appears contiguously in the source
            while j < len(seg) and (' ' + ' '.join(seg[i:j + 1]) + ' ') in src_join:
                j += 1
            runs.append(' '.join(seg[i:j]))
            i = j
    return runs

def parse_script(path):
    txt = path.read_text()
    spoken, _, notes = txt.partition('\n---')
    secs = [(n, b.strip()) for n, b in re.findall(r'^## (\S+)[^\n]*\n(.*?)(?=^## |\Z)', spoken, re.S | re.M)]
    aliases = [tuple(x.strip() for x in m.split('|', 1))
               for m in re.findall(r'^\s*[-*]?\s*Attribution:\s*(.+\|.+)$', notes, re.M)]
    return [(n, b) for n, b in secs if b], aliases

def outlet(label):
    name = re.split(r'[,(]', label, maxsplit=1)[0]
    return re.sub(r'\d+', '', name).strip()

def spoken_forms(name):
    """Ways a listener hears an outlet's name: 'WV MetroNews' -> wvmetronews, westvirginiametronews, metronews."""
    base = squash(re.sub(r'\s+on MSN$', '', name))
    forms = {base, base.replace('wv', 'westvirginia', 1) if base.startswith('wv') else base}
    for pre in ('the', 'wv', 'westvirginia'):
        if base.startswith(pre) and len(base) - len(pre) >= 4: forms.add(base[len(pre):])
    return {f for f in forms if f}

def named(name, window, aliases=()):
    w = squash(window)
    return any(f in w for f in spoken_forms(name)) or any(squash(a) in w for a in aliases)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('id')
    ap.add_argument('--source', action='append', default=[], metavar='N=PATH', help='saved text of source N')
    ap.add_argument('--min', type=int, default=8, help='shortest shared run to report (FLAG)')
    ap.add_argument('--fail', type=int, default=12, help='shared run length that FAILs')
    ap.add_argument('--json', help='write the receipt here (put it in the ledger, not the repo)')
    a = ap.parse_args()

    reads = json.loads((ROOT / 'data/reads.json').read_text())['reads']
    r = next((x for x in reads if x.get('id') == a.id), None)
    if not r: sys.exit(f'No Read with id {a.id} in data/reads.json')
    srcs = {s['n']: s for s in r.get('sources', [])}
    news, outlets = {}, set()
    try:
        for it in json.loads((ROOT / 'data/news.json').read_text()).get('items', []):
            if it.get('url'): news[it['url'].rstrip('/')] = it
            if it.get('source'): outlets.add(squash(re.sub(r'\s+on MSN$', '', it['source'])))
    except FileNotFoundError:
        pass
    def is_news(n):
        """An outlet's own reporting (credit it aloud), as opposed to a public record (cite the record)."""
        s = srcs.get(n, {})
        return s.get('url', '').rstrip('/') in news or squash(outlet(s.get('label', ''))) in outlets
    given = {}
    for spec in a.source:
        n, _, p = spec.partition('=')
        try: given[int(n)] = pathlib.Path(p)
        except ValueError: sys.exit(f'--source wants N=PATH, got {spec!r}')

    compared = {}
    for n, s in sorted(srcs.items()):
        if n in given:
            text, basis = given[n].read_text(errors='replace'), 'saved text'
        elif s.get('url', '').rstrip('/') in news and news[s['url'].rstrip('/')].get('summary'):
            it = news[s['url'].rstrip('/')]
            text, basis = it.get('title', '') + '. ' + it['summary'], 'feed summary only'
        else:
            compared[n] = {'label': s.get('label'), 'url': s.get('url'), 'basis': 'not compared'}
            continue
        compared[n] = {'label': s.get('label'), 'url': s.get('url'), 'basis': basis, 'words': len(words(text)),
                       'sha256': hashlib.sha256(text.encode()).hexdigest(), '_w': words(text)}

    script_path = ROOT / f'audio/rook/{a.id}.script.md'
    secs, aliases = parse_script(script_path) if script_path.exists() else ([], [])
    texts = [('page p%d' % i, p) for i, p in enumerate(r.get('body', []))] + [('script ' + n, b) for n, b in secs]

    fails, flags, notes = [], [], []

    # 1. copied phrasing
    for where, t in texts:
        segs = segments(t)
        for n, c in compared.items():
            if '_w' not in c: continue
            for run in shared_runs(segs, c['_w'], a.min):
                k = len(run.split())
                item = f'{where}: {k} words match source [{n}] ({c["basis"]}): "{run}"'
                (fails if k >= a.fail else flags).append(item)

    # 2. quotes on the page
    page_quotes = []
    for i, p in enumerate(r.get('body', [])):
        for sent in re.split(r'(?<=[.!?])\s+(?=[A-Z"“])', p):
            for q in QUOTE_RE.findall(sent):
                ns = [int(x) for x in MARK_RE.findall(sent)] or [int(x) for x in MARK_RE.findall(p)]
                page_quotes.append({'q': q.strip(), 'para': i, 'sources': ns})
    for pq in page_quotes:
        k = len(words(pq['q']))
        if k > QUOTE_CAP: fails.append(f'page p{pq["para"]}: quote is {k} words (cap {QUOTE_CAP}): "{pq["q"]}"')
        if not pq['sources']: fails.append(f'page p{pq["para"]}: quote has no source marker: "{pq["q"]}"')
        for n in pq['sources']:
            c = compared.get(n, {})
            if '_w' not in c:
                notes.append(f'quote "{pq["q"]}" vs [{n}]: not checkable ({c.get("basis", "no such source")})')
            elif squash(pq['q']) not in ''.join(c['_w']) and not any(
                    squash(pq['q']) in ''.join(compared.get(m, {}).get('_w', [])) for m in pq['sources']):
                (flags if c['basis'] == 'saved text' else notes).append(
                    f'quote "{pq["q"]}" not found word for word in [{n}] ({c["basis"]})')

    # 3. spoken attribution
    by_quote = {squash(pq['q']): pq for pq in page_quotes}
    for name, body in secs:
        for m in QUOTE_RE.finditer(body):
            q = m.group(1).strip()
            pq = by_quote.get(squash(q))
            if not pq:
                continue  # voice_read.py --dry-run already refuses quotes that aren't on the page
            window = body[max(0, m.start() - 400):m.start()]
            names = list(dict.fromkeys(outlet(srcs[n].get('label', '')) for n in pq['sources'] if n in srcs))
            ok = any(named(o, window) for o in names if o)
            if not ok:
                for start, said in aliases:
                    if squash(q).startswith(squash(start)) and squash(said) in squash(window):
                        ok = True; break
            if not ok:
                fails.append(f'script {name}: quote "{q}" is said without naming its source aloud '
                             f'(expected {" or ".join(names) or "a source"} shortly before the quote; '
                             f'or add a notes line "Attribution: <first words> | <words used>")')

    # 4. credit aloud for an outlet's own reporting, and the thank-you in the outro
    credit = {}
    for start, said in aliases: credit.setdefault(squash(start), []).append(said)
    news_cited, uncredited = [], []
    for i, p in enumerate(r.get('body', [])):
        ns = [int(x) for x in MARK_RE.findall(p)]
        # credit once, the first time an outlet's reporting is used: anywhere in the script up to this paragraph
        upto = [k for k, (n, _) in enumerate(secs) if re.fullmatch(rf'p{i}[a-z]?', n)]
        spoken_p = ' '.join(b for _, b in secs[:upto[-1] + 1]) if upto else ''
        for n in dict.fromkeys(ns):
            if n not in srcs or not is_news(n): continue
            o = outlet(srcs[n].get('label', ''))
            if o not in news_cited: news_cited.append(o)
            if secs and spoken_p and o not in uncredited and not named(o, spoken_p, credit.get(squash(o), [])):
                uncredited.append(o)
                flags.append(f'script p{i}: page paragraph {i} uses {o}\'s reporting [{n}] but the script has not '
                             f'said so yet ("{o} reported..."). Credit it aloud, or Mercer notes why not '
                             f'(the fact rests on a public record and {o} only pointed to it)')
    outro = next((b for n, b in secs if n == 'outro'), '')
    if secs and news_cited:
        missing = [o for o in news_cited if not named(o, outro, credit.get(squash(o), []))]
        if missing:
            flags.append('script outro: thank the newsrooms whose reporting the Read used and point listeners '
                         'to their stories; not named: ' + ', '.join(missing))

    report = {'id': a.id, 'min': a.min, 'fail': a.fail,
              'sources': {n: {k: v for k, v in c.items() if k != '_w'} for n, c in compared.items()},
              'quotes': page_quotes, 'fail_items': fails, 'flag_items': flags, 'notes': notes,
              'script_checked': bool(secs)}
    by_basis = {}
    for c in compared.values(): by_basis[c['basis']] = by_basis.get(c['basis'], 0) + 1
    print(f'Originality check, Read {a.id}: {len(texts)} passages ({"page + spoken script" if secs else "page only, no script yet"}).')
    print('Sources: ' + ', '.join(f'{v} {k}' for k, v in sorted(by_basis.items())))
    for n, c in compared.items():
        print(f'  [{n}] {c["basis"]:18} {c.get("words", "-"):>6} words  {c.get("label")}')
    longest = max([len(x.split(': "', 1)[-1].split()) for x in fails + flags if 'match source' in x] or [0])
    print(f'Quotes on the page: {len(page_quotes)}. Longest unquoted shared run: {longest} words.')
    for x in fails: print('FAIL  ' + x)
    for x in flags: print('FLAG  ' + x)
    for x in notes: print('NOTE  ' + x)
    print(f'Result: {"FAIL" if fails else "PASS"} ({len(fails)} fail, {len(flags)} flag for Mercer, {len(notes)} note).')
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(report, indent=1))
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
