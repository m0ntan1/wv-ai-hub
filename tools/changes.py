"""Write data/changes.json: the date each case card's content last changed, for its "Updated" line.

Netlify runs this at deploy time (see netlify.toml), like tools/stamp.py. The file is not committed,
so nobody has to remember to bump a field, and the scheduled tasks never conflict with it.

How: walk the commits on main that touched data/docket.json, oldest first, and note the date (Eastern)
of the last commit that changed each record. A change to `checked` alone is a re-check, not an update,
so it is ignored. A record that has not changed since the oldest commit we can see gets no date (we
can't tell when it last changed), and the card then shows only "Checked". The same holds for every
record when the clone is shallow and the full history can't be fetched.

    python3 -I tools/changes.py
"""
import json
import subprocess
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
ET = ZoneInfo('America/New_York')
FILE = 'data/docket.json'


def git(*args):
    try:
        r = subprocess.run(['git', *args], cwd=ROOT, capture_output=True, text=True, timeout=60)
        return r.stdout if r.returncode == 0 else ''
    except (OSError, subprocess.SubprocessError):
        return ''


def records(sha):
    try:
        data = json.loads(git('show', f'{sha}:{FILE}') or 'null')
    except ValueError:
        return None
    items = data.get('docket', data.get('items')) if isinstance(data, dict) else data
    if not isinstance(items, list):
        return None
    out = {}
    for k in items:
        if isinstance(k, dict) and k.get('id'):
            body = {f: v for f, v in k.items() if f != 'checked'}
            out[k['id']] = json.dumps(body, sort_keys=True)
    return out


updated = {}
shallow = git('rev-parse', '--is-shallow-repository').strip() == 'true'
if shallow:  # some build hosts clone only the latest commits; try once to fetch the rest
    git('fetch', '--quiet', '--unshallow')
    shallow = git('rev-parse', '--is-shallow-repository').strip() == 'true'
log = [] if shallow else [l.split() for l in git('log', '--first-parent', '--reverse', '--format=%H %cI', '--', FILE).splitlines() if l.strip()]
prev = None
for sha, when in log:
    cur = records(sha)
    if cur is None:
        continue
    day = datetime.fromisoformat(when).astimezone(ET).date().isoformat()
    if prev is not None:  # the oldest visible commit tells us nothing about when a record changed
        for rid, body in cur.items():
            if prev.get(rid) != body:
                updated[rid] = day
    prev = cur

(ROOT / 'data' / 'changes.json').write_text(json.dumps({'docket': updated}, sort_keys=True) + '\n')
print(f'data/changes.json: {len(updated)} case dates from {len(log)} commits' + (' (shallow clone: none)' if shallow else ''))
