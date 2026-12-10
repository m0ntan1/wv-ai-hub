#!/usr/bin/env python3
"""Add or replace one series episode in data/series.json from an approved draft (Markdown).

    python3 -I tools/series_add.py DRAFT.md --id rsf-01 --n 1 --d 2026-12-10 --title "HB 2014, the beginning" \
        --summary "..." [--part "Part I, The Law (1 of 2)"] [--audio audio/rsf/rsf-01.mp3] [--hour 12] \
        [--drop "How we got it"] [--keep-sources 10,27] [--projects monarch,marl] [--counties Mason] [--companies nscale] \
        [--credits "..."] [--next "..."] [--review-status "PASS WITH FIXES"] [--review-d 2026-12-09] [--review "..."]

The draft's shape (the series drafting brief): sections start "### [Persona] Heading"; paragraphs are separated by blank
lines; "- " lines are list items; the numbered source list sits under "## Sources". Text before the first section and
after the source list (change logs, audits, length notes) is not published. Persona tags are dropped: who voiced what
is in the audio. **bold** and [n] source marks are kept; the site draws them.

An episode publishes only with "approved": the date the editor said it can ship. This tool sets it to --d; it is the
editor's call, so run it only after that call. Nothing here voices audio (tools/voice_read.py does).
"""
import argparse, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument('draft'); ap.add_argument('--id', required=True); ap.add_argument('--n', type=int, required=True)
ap.add_argument('--d', required=True); ap.add_argument('--title', required=True); ap.add_argument('--summary', required=True)
for k in ('part', 'audio', 'credits', 'next', 'review', 'review-status', 'review-d'): ap.add_argument('--' + k, default='')
ap.add_argument('--hour', type=int, default=12)
ap.add_argument('--drop', action='append', default=[]); ap.add_argument('--keep-sources', default='')
for k in ('projects', 'counties', 'companies'): ap.add_argument('--' + k, default='')
a = ap.parse_args()
csv = lambda s: [x.strip() for x in s.split(',') if x.strip()]

text = Path(a.draft).read_text()
main, _, tail = text.partition('\n## Sources')
blocks, nxt = [], ''
for m in re.finditer(r'^### (?:\[[^\]]+\] )?(.+?)\n(.*?)(?=^### |^---\s*$|\Z)', main, re.S | re.M):
    h, body = m.group(1).strip(), []
    if h in a.drop: continue
    for para in re.split(r'\n\s*\n', m.group(2).strip()):
        lines = [x.strip() for x in para.strip().split('\n') if x.strip()]
        if lines and all(x.startswith('- ') for x in lines): body += lines
        elif lines and lines[0].startswith('Next:'): nxt = re.sub(r'\*\*', '', ' '.join(lines)[5:]).strip()  # shown as the "Next" line
        elif lines: body.append(' '.join(lines))
    blocks.append({'h': h, 'body': body})
cited = {int(n) for b in blocks for p in b['body'] for n in re.findall(r'\[(\d+)\]', p)} | {int(x) for x in csv(a.keep_sources)}
sources = []
for m in re.finditer(r'^(\d+)\. (.+)$', tail.split('\n## ')[0], re.M):
    n, line = int(m.group(1)), m.group(2).strip()
    if n not in cited: continue
    urls = re.findall(r'https://\S+', line)
    label = re.sub(r'\s*;\s*$', '', re.split(r':?\s*https://', line)[0]).strip()
    s = {'n': n, 'label': label, 'url': urls[0] if urls else ''}
    if len(urls) > 1: s['more'] = urls[1:]
    sources.append(s)
missing = cited - {s['n'] for s in sources}
if missing: raise SystemExit(f'cited but not in the source list: {sorted(missing)}')

ep = {'id': a.id, 'n': a.n, 'd': a.d, 'hour': a.hour, 'title': a.title, 'summary': a.summary}
if a.part: ep['part'] = a.part
for k in ('projects', 'counties', 'companies'):
    if csv(getattr(a, k)): ep[k] = csv(getattr(a, k))
if a.audio: ep['audio'] = a.audio
ep['blocks'], ep['sources'] = blocks, sources
if a.credits: ep['credits'] = a.credits
if a.next or nxt: ep['next'] = a.next or nxt
if a.review: ep['review'] = {'status': a.review_status, 'd': a.review_d or a.d, 'text': a.review}
ep['approved'] = a.d

p = ROOT / 'data' / 'series.json'
doc = json.loads(p.read_text()) if p.exists() else {'series': {'id': 'road-so-far', 'title': 'The Road So Far'}, 'episodes': []}
doc['episodes'] = sorted([e for e in doc['episodes'] if e['id'] != a.id] + [ep], key=lambda e: e['n'])
p.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + '\n')
print(f"{a.id}: {len(blocks)} sections, {sum(len(b['body']) for b in blocks)} paragraphs and list items, {len(sources)} sources")
