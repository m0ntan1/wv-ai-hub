"""Check data/*.json before publishing. Run after every edit:

    python3 -I tools/check.py              # structure, references, dates, staleness
    python3 -I tools/check.py --links      # also fetch every source URL (slow; a few minutes)
    python3 -I tools/check.py --today 2026-11-10   # pretend it's another day

ERRORS (exit 1) break the site or the rules: missing fields, bad dates, broken
references, a claim without a source.
WARNINGS (exit 0) are a to-do list for the next update shift: past "next" dates,
stale checks, markers outside their county, ⚠ Verify items still open.
"""
import argparse, datetime, json, re, sys, pathlib, urllib.request, concurrent.futures
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument('--links', action='store_true', help='fetch every source URL and report failures')
ap.add_argument('--today', default=datetime.date.today().isoformat())
ap.add_argument('--stale-days', type=int, default=10, help='warn when an active project or an open case card was last checked longer ago than this (readers see it at twice this)')
ap.add_argument('--event-window', type=int, default=3, help='days before a dated event in which its project and case cards must have been re-checked')
ap.add_argument('--quiet-stale-days', type=int, default=30, help='same, for sites already operating (they change slowly, but nothing waits longer than 30 days)')
ap.add_argument('--company-stale-days', type=int, default=30, help='same, for Money roster companies')
ap.add_argument('--people-stale-days', type=int, default=30, help='same, for People page entries (roles go stale after elections and job changes)')
ap.add_argument('--max-stale-days', type=int, default=30, help='the ceiling: a record of any kind not re-checked in this long is flagged for editorial review')
a = ap.parse_args()
TODAY = a.today
errors, warnings = [], []
err = lambda m: errors.append(m)
warn = lambda m: warnings.append(m)

def load(n):
    try:
        return json.loads((ROOT / 'data' / f'{n}.json').read_text())
    except Exception as e:
        err(f'data/{n}.json: cannot parse ({e})'); return None
P, LINES, DK, EV, ST, PPL, NET, HUBS, DESK, META, GEO = (load(n) for n in ['projects', 'lines', 'docket', 'events', 'standing', 'people', 'network', 'hubs', 'desk', 'meta', 'geo'])
if errors:
    print('\n'.join('ERROR ' + e for e in errors)); sys.exit(1)

DATE = re.compile(r'^\d{4}(-\d{2}(-\d{2})?)?$')
TIME = re.compile(r'^\d{2}:\d{2}$')
STATUSES = {'construction', 'paused', 'certified', 'contested', 'proposed', 'rumored', 'grid', 'operating'}
STAGES = {'prefiling', 'open', 'briefing', 'awaiting', 'closed'}
EVTYPES = {'hearing', 'psc', 'court', 'legislature', 'protest', 'community', 'government', 'developer'}
COUNTIES = {c['name'] for c in GEO['counties']}
PIDS = {p['id'] for p in P}
EXTRA = {'marl', 'valleylink', 'hb2014'}
def is_date(s, where):
    if s in ('', None): return True
    if not isinstance(s, str) or not DATE.match(s): err(f'{where}: bad date {s!r} (use YYYY, YYYY-MM or YYYY-MM-DD)'); return False
    try: datetime.date.fromisoformat((s + '-01-01')[:10] if len(s) < 10 else s)
    except ValueError: err(f'{where}: impossible date {s!r}'); return False
    return True
def date_passed(s):
    """A YYYY-MM-DD date passes the next day; a month (YYYY-MM) or year passes when it ends."""
    return bool(s) and DATE.match(s) is not None and s < TODAY[:len(s)]
def as_day(s): return (s + '-01-01')[:10] if s and len(s) == 4 else (s + '-01')[:10] if s and len(s) == 7 else s
def sources_ok(lst, where, required=True):
    if not lst:
        (err if required else warn)(f'{where}: no sources'); return
    for s in lst:
        if not isinstance(s, dict) or not s.get('url', '').startswith(('https://', 'http://')) or not s.get('label'):
            err(f'{where}: bad source {s!r}')
def stale_msg(where, c, days):
    """One line for a stale record. Past --max-stale-days the runs stop trying quietly and hand it to the editor."""
    n = (datetime.date.fromisoformat(TODAY) - datetime.date.fromisoformat(c)).days
    if n > a.max_stale_days:
        return f'{where}: last checked {c}, {n} days ago, past the {a.max_stale_days}-day limit. FLAG: EDITORIAL REVIEW: list it under "Needs your call" with its source links'
    if n > days:
        return f'{where}: last checked {c}, more than {days} days ago. Open its source before you re-stamp it'
    return ''
def stale(rec, where, days=None):
    days = min(a.stale_days if days is None else days, a.max_stale_days)
    c = rec.get('checked')
    m = stale_msg(where, c, days) if c else ''
    if m: warn(m)
def ids_unique(lst, name):
    seen = set()
    for x in lst:
        if x['id'] in seen: err(f'{name}: duplicate id {x["id"]!r}')
        seen.add(x['id'])

# ---------------------------------------------------------------- polygon test for markers
def inside(x, y, ring):
    c = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
    return c
def county_of(lng, lat):
    return [c['name'] for c in GEO['counties'] if any(inside(lng, lat, r) for r in c['rings'])]

# ---------------------------------------------------------------- projects
ids_unique(P, 'projects')
for p in P:
    w = f"projects/{p.get('id')}"
    for k in ['id', 'short', 'name', 'status', 'place', 'counties', 'lat', 'lng', 'developer', 'facts', 'latest', 'history', 'timeline', 'sources', 'checked']:
        if k not in p: err(f'{w}: missing {k}')
    if p.get('status') not in STATUSES: err(f'{w}: unknown status {p.get("status")!r}')
    for c in p.get('counties', []):
        if c not in COUNTIES: err(f'{w}: unknown county {c!r}')
    hit = county_of(p['lng'], p['lat'])
    if not hit: err(f'{w}: marker {p["lat"]},{p["lng"]} is outside West Virginia')
    elif not set(hit) & set(p['counties']): warn(f'{w}: marker falls in {hit[0]} County but counties = {p["counties"]}')
    sources_ok(p.get('sources'), w)
    stale(p, w, a.quiet_stale_days if p.get('status') == 'operating' else None)
    if not p.get('history'): err(f'{w}: empty history (the map needs at least one dated status)')
    for h in p.get('history', []):
        is_date(h.get('d'), w + '/history')
        if h.get('status') not in STATUSES: err(f'{w}/history: unknown status {h.get("status")!r}')
    if p.get('history') and p['history'][-1]['status'] != p['status']:
        warn(f'{w}: current status {p["status"]!r} differs from the last history entry {p["history"][-1]["status"]!r}')
    for t in p.get('timeline', []):
        is_date(t.get('d'), w + '/timeline')
        if t.get('next') and t.get('d') and len(t['d']) == 10 and t['d'] < TODAY:
            warn(f'{w}: timeline "next" item dated {t["d"]} is in the past: {t["t"][:60]}')
        if not t.get('next') and not t.get('src'):
            warn(f'{w}: timeline item without its own source (falls back to the project sources): {t["t"][:60]}')
    for f in p.get('facts', []):
        if not f.get('k') or not f.get('v'): err(f'{w}: bad fact {f!r}')
    if p.get('verify'): warn(f'{w}: ⚠ Verify still open: {p["verify"][:80]}')

for l in LINES:
    w = f"lines/{l.get('id')}"
    is_date(l.get('appears'), w); sources_ok(l.get('sources'), w)
    for c in l.get('counties', []):
        if c not in COUNTIES: err(f'{w}: unknown county {c!r}')

# ---------------------------------------------------------------- docket
ids_unique(DK, 'docket')
for k in DK:
    w = f"docket/{k.get('id')}"
    for f in ['id', 'body', 'title', 'stage', 'stamp', 'summary', 'projects', 'sources', 'checked']:
        if f not in k: err(f'{w}: missing {f}')
    if k.get('stage') not in STAGES: err(f'{w}: unknown stage {k.get("stage")!r}')
    if k.get('body') not in {'courts', 'psc', 'dep', 'legislature'}: err(f'{w}: unknown body {k.get("body")!r}')
    if k.get('body') == 'psc' and re.match(r'^Case \d{2}-\d{4}-', str(k.get('case', ''))) and not k.get('pscCaseId'):
        warn(f'{w}: PSC case with no pscCaseId, so the card has no PSC case-page or activity-list links (find the CaseID= in the case page address)')
    for pid in k.get('projects', []):
        if pid not in PIDS | EXTRA: err(f'{w}: unknown project {pid!r}')
    # Same rules as needsUpdate() in assets/js/lib.js (readers see "Not re-checked" at 20 days; we warn at --stale-days, 10).
    # Decided cases don't need periodic re-checks.
    sources_ok(k.get('sources'), w)
    if k.get('stage') != 'closed': stale(k, w)
    n = k.get('next')
    if k.get('stage') != 'closed' and not (n and n.get('t')):
        warn(f'{w}: a {k.get("stage")} case needs a "next" step (leave d blank when no date is set)')
    if n and n.get('d'):
        is_date(n['d'], w + '/next')
        if k.get('stage') != 'closed' and date_passed(n['d']):
            warn(f'{w}: next date {n["d"]} ({n["t"]}) has passed. Update the stage, stamp, and next step.')
    if k.get('verify'): warn(f'{w}: ⚠ Verify still open: {k["verify"][:80]}')

# ---------------------------------------------------------------- events + standing
ids_unique(EV, 'events')
# Before a meeting, hearing or deadline, the records readers will look up must be fresh:
# anything tied to an event in the next --event-window days should have been re-checked inside that window.
_today = datetime.date.fromisoformat(TODAY)
_soon = {}
for e in EV:
    d = e.get('date') or ''
    if len(d) == 10 and DATE.match(d):
        n = (datetime.date.fromisoformat(d) - _today).days
        # An event with no project (a county commission meeting) stands for every project in that county.
        pids = [e['project']] if e.get('project') else [p['id'] for p in P if e.get('county') in p.get('counties', []) and p.get('status') != 'operating']
        if 0 <= n <= a.event_window:
            for pid in pids: _soon.setdefault(pid, []).append((d, e['id']))
for pid, evs in sorted(_soon.items()):
    d, eid = min(evs)
    recs = [('projects/' + p['id'], p) for p in P if p['id'] == pid] + [('docket/' + k['id'], k) for k in DK if pid in k.get('projects', []) and k.get('stage') != 'closed']
    for w, r in recs:
        c = r.get('checked')
        if c and (_today - datetime.date.fromisoformat(c)).days > a.event_window:
            warn(f'{w}: event {eid} is on {d} and this record was last checked {c}. Re-check it before the event')
for e in EV:
    w = f"events/{e.get('id')}"
    for f in ['id', 'type', 'title']:
        if not e.get(f): err(f'{w}: missing {f}')
    if e.get('type') not in EVTYPES: err(f'{w}: unknown type {e.get("type")!r}')
    if not e.get('tbd'):
        if not e.get('date'): err(f'{w}: no date and not marked tbd')
        is_date(e.get('date'), w); is_date(e.get('end'), w)
    for t in ('start', 'endt'):
        if e.get(t) and not TIME.match(e[t]): err(f'{w}: bad {t} {e[t]!r} (use HH:MM, 24-hour, Eastern)')
    if e.get('county') and e['county'] != 'Statewide' and e['county'] not in COUNTIES: err(f'{w}: unknown county {e["county"]!r}')
    if e.get('project') and e['project'] not in PIDS | EXTRA: err(f'{w}: unknown project {e["project"]!r}')
    sources_ok(e.get('sources'), w, required=False)
    if e.get('flag'): warn(f'{w}: ⚠ Verify still open: {e["flag"][:80]}')
    if e.get('tbd') and e.get('date') and e['date'] < TODAY: warn(f'{w}: marked TBD but has a past date')
    # An approximate date ("Jan 2027", "~Dec 29") is stored as a full date for sorting. Without a label
    # the pages would print that placeholder day as if it were the real one.
    if e.get('approx') and not e.get('label'): err(f'{w}: approx date needs a label (what readers see instead of {e.get("date")})')
for s in ST:
    w = f"standing/{s.get('body')}"
    if s.get('county') not in COUNTIES: err(f'{w}: unknown county {s.get("county")!r}')
    for pid in s.get('projects', []):
        if pid not in PIDS | EXTRA: err(f'{w}: unknown project {pid!r}')
    if not s.get('url', '').startswith('http'): err(f'{w}: missing agenda URL')
    if s.get('verify'): warn(f'{w}: ⚠ Verify still open: {s["verify"][:80]}')
    if s.get('video') and not s['video'].startswith('http'): err(f'{w}: bad video URL')
    for k, u in (s.get('links') or {}).items():
        if k not in {'site', 'youtube', 'facebook', 'x', 'instagram', 'linkedin', 'live', 'minutes'}: err(f'{w}: unknown link kind {k!r}')
        if not str(u).startswith('http'): err(f'{w}: bad {k} link {u!r}')
    if s.get('next'): warn(f'{w}: "next posted: {s["next"]}" is a one-off date; confirm or clear it each shift')
    # Meeting schedules change with each new commission; nothing waits past the 30-day ceiling.
    if not s.get('checked'): warn(f"{w}: no 'checked' date")
    else: stale(s, w, a.max_stale_days)
# A county commission's card lists the projects and lines in its county. The list is typed by hand,
# so a project added later (Mt. Storm in Grant, the federal sites) was missing from its commission's card.
_in_county = {}
for _x in list(P) + list(LINES):
    for _c in _x.get('counties', []): _in_county.setdefault(_c, set()).add(_x.get('id'))
for s in ST:
    if str(s.get('body', '')).endswith('County Commission'):
        _miss = sorted(_in_county.get(s.get('county'), set()) - set(s.get('projects', [])))
        if _miss: err(f"standing/{s['body']}: projects list is missing {', '.join(_miss)} (in {s['county']} County per projects.json / lines.json)")
_met = {s.get('county') for s in ST}
for _c in sorted({c for p in P if p.get('status') != 'operating' for c in p.get('counties', [])} - _met):
    warn(f'standing: {_c} County has a tracked project but no standing meeting listed; its county sheet and project page show none')

# ---------------------------------------------------------------- people + network + hubs + desk
for x in PPL:
    for pid in x.get('projects', []):
        if pid not in PIDS | EXTRA: err(f"people/{x['name']}: unknown project {pid!r}")
    sources_ok(x.get('sources'), f"people/{x['name']}")
    c = x.get('checked')
    if not c: warn(f"people/{x['name']}: no 'checked' date")
    else:
        m = stale_msg(f"people/{x['name']}", c, min(a.people_stale_days, a.max_stale_days))
        if m: warn(m + ('' if 'EDITORIAL REVIEW' in m else '; confirm the role still holds'))
if not NET.get('checked'): warn("network: no 'checked' date")
else: stale(NET, 'network', a.max_stale_days)
nids = {n['id'] for n in NET['nodes']}
if len(nids) != len(NET['nodes']): err('network: duplicate node ids')
for n in NET['nodes']:
    if n.get('project') and n['project'] not in PIDS: err(f"network/{n['id']}: unknown project {n['project']!r}")
for e in NET['edges']:
    w = f"network/{e.get('a')}->{e.get('b')}"
    if e.get('a') not in nids or e.get('b') not in nids: err(f'{w}: unknown node')
    if not e.get('src', '').startswith('http'): err(f'{w}: every connection needs a source URL')
    if not e.get('label'): err(f'{w}: missing label')
deg = {n: 0 for n in nids}
for e in NET['edges']: deg[e['a']] += 1; deg[e['b']] += 1
for n, d in deg.items():
    if d == 0: warn(f'network/{n}: node has no connections')
# Hubs feed: every story carries a date (or says why not), a place, a county where there is one, a region, and topics from the published list.
TOPIC_IDS = {t['id'] for t in META.get('hubTopics', [])}
REGIONS = set(META.get('hubRegions', [])) | {'Statewide'}
if not TOPIC_IDS or len(REGIONS) < 2: err('meta.json: hubTopics and hubRegions are required for the Hubs feed')
HUB_IDS = {h['id'] for h in HUBS}
try:
    RECEIPTS = json.loads((ROOT / 'data' / 'receipts.json').read_text())
    RECEIPT_HUB_TITLES = {r['title'] for r in RECEIPTS['rows'] if r['sec'].startswith('hub:')}
except Exception as ex: RECEIPTS = RECEIPT_HUB_TITLES = None; err(f'data/receipts.json: cannot parse ({ex})')
# The Receipts page prints summary.* as its headline counts, so they must match the rows the table lists.
if RECEIPTS is not None:
    counted = Counter(r.get('status') for r in RECEIPTS['rows'])
    summ = RECEIPTS.get('summary', {})
    for k in sorted(set(counted) | set(summ)):
        if summ.get(k, 0) != counted.get(k, 0):
            err(f"receipts.json: summary.{k} is {summ.get(k, 0)} but {counted.get(k, 0)} rows have status {k!r}; recompute the summary from the rows")
    # Two byte-identical rows read as one item counted twice. Same-titled events need their dates in the row title.
    for row, n in Counter(json.dumps(r, sort_keys=True) for r in RECEIPTS['rows']).items():
        if n > 1: err(f"receipts.json: {n} identical rows ({json.loads(row).get('sec')}: {json.loads(row).get('title')!r}); if they are different items, make the titles say which")
    # Every calendar entry needs a Receipts row. Two entries with one title carry their dates in the row title ("Title, Nov 9-11").
    _ev_rows = {r['title'] for r in RECEIPTS['rows'] if r['sec'] == 'event'}
    for e in EV:
        if e.get('title') and not any(t == e['title'] or t.startswith(e['title'] + ',') for t in _ev_rows):
            warn(f"events/{e.get('id')}: no Receipts row titled {e['title']!r}. Open its source, then add the row (sec \"event\") to data/receipts.json")
hub_titles = set()
for h in HUBS:
    hw = f"hubs/{h['id']}"
    for k in ('label', 'region', 'county'):
        if not h.get(k): err(f'{hw}: missing {k}')
    if h.get('region') not in REGIONS: err(f"{hw}: unknown region {h.get('region')!r}")
    if h.get('county') not in COUNTIES: err(f"{hw}: unknown county {h.get('county')!r}")
    for s in h['stories']:
        w = f"{hw}/{s['title'][:40]}"
        sources_ok(s.get('sources'), w)
        if s['title'] in hub_titles: err(f'{w}: duplicate story title (Receipts rows are matched by title)')
        hub_titles.add(s['title'])
        if RECEIPT_HUB_TITLES is not None and s['title'] not in RECEIPT_HUB_TITLES: err(f'{w}: no Receipts row with this title (a story without a check is not allowed; if you changed a title, change the row)')
        d = s.get('d')
        if d:
            if is_date(d, w) and as_day(d) > TODAY: err(f'{w}: date {d} is in the future')
        elif not s.get('dnote'): err(f'{w}: no date and no dnote (say why the story is undated, for example an organization profile)')
        pl, co, rg, tp = s.get('place'), s.get('county'), s.get('region'), s.get('topics') or []
        if pl is not None and pl != 'statewide' and pl not in HUB_IDS: err(f'{w}: unknown place {pl!r} (a hub id, "statewide", or null)')
        if co is not None and co not in COUNTIES: err(f'{w}: unknown county {co!r}')
        if rg not in REGIONS: err(f'{w}: unknown region {rg!r}')
        if pl == 'statewide' and (rg != 'Statewide' or co): err(f'{w}: a statewide story has region "Statewide" and no county')
        elif pl in HUB_IDS and rg != next(x['region'] for x in HUBS if x['id'] == pl): err(f'{w}: region {rg!r} does not match the hub {pl!r}')
        elif pl is None and not co: err(f'{w}: a story with no place needs a county')
        elif pl in HUB_IDS and co and co != next(x['county'] for x in HUBS if x['id'] == pl): warn(f"{w}: county {co} differs from hub {pl}'s county; fine if the story is about that county")
        if not tp: err(f'{w}: no topics')
        for x in tp:
            if x not in TOPIC_IDS: err(f'{w}: unknown topic {x!r} (see meta.json hubTopics)')
        if len(set(tp)) != len(tp): err(f'{w}: duplicate topics')
for x in DESK:
    is_date(x.get('d'), 'desk')
    if not x.get('src', '').startswith('http'): err(f"desk/{x.get('d')}: missing source")
    if x.get('project') and x['project'] not in PIDS | EXTRA: err(f"desk/{x.get('d')}: unknown project {x['project']!r}")
if META.get('updated', '') < max(x['d'] for x in DESK): warn('meta.updated is older than the newest desk item; bump meta.updated')
# County sheets print meta.updated as "DATA CHECKED", and build_pages.py judges "upcoming" against it.
_newest = max([c for c in [r.get('checked') for r in list(P) + list(DK)] if isinstance(c, str) and re.match(r'^\d{4}-\d{2}-\d{2}$', c)] or [''])
if _newest and _newest <= TODAY and META.get('updated', '') < _newest: warn(f'meta.updated ({META.get("updated")}) is older than the newest project or case stamp ({_newest}); county sheets show it as "Data checked". Bump meta.updated')

# ---------------------------------------------------------------- news (optional; built by tools/fetch_news.py)
news_path = ROOT / 'data' / 'news.json'
if news_path.exists():
    try:
        NEWS = json.loads(news_path.read_text())
        ids_unique(NEWS.get('items', []), 'news')  # ids key story grouping (story = lead item's id)
        # A project under projectNeeds (data/news-sources.json) is tagged only when the text also names its place:
        # an Ohio story about a Google data center was tagged to Google's Buffalo, W.Va. project.
        _needs = {}
        _block, _block_pats = [], []
        try:
            _src = json.loads((ROOT / 'data' / 'news-sources.json').read_text())
            _needs, _block, _block_pats = _src.get('projectNeeds', {}), _src.get('block', []), _src.get('blockPatterns', [])
        except Exception as ex: err(f'data/news-sources.json: cannot parse ({ex})')
        for i in NEWS.get('items', []):
            w = f"news/{i.get('id')}"
            if not i.get('title') or not str(i.get('url', '')).startswith(('https://', 'http://')) or not i.get('source'): err(f'{w}: needs title, url, and source')
            if not re.match(r'^\d{4}-\d{2}-\d{2}T', str(i.get('d', ''))): err(f'{w}: bad timestamp {i.get("d")!r}')
            for pid in i.get('projects', []):
                if pid not in PIDS | EXTRA: err(f'{w}: unknown project tag {pid!r}')
                if pid in _needs and not any(n.lower() in (i.get('title', '') + ' ' + i.get('summary', '')).lower() for n in _needs[pid]):
                    warn(f'{w}: tagged {pid!r} but the title and summary name none of {_needs[pid]}; is it about another state? ("{i.get("title", "")[:60]}")')
            # Obituaries matched the energy keywords ("retired coal miner") and reached the News page. Private people, off the beat.
            # Same lists the fetcher uses (data/news-sources.json), so the two cannot drift apart.
            _blob = i.get('title', '') + ' ' + i.get('summary', '')
            if any(b.lower() in (i.get('url', '') + ' ' + _blob).lower() for b in _block) or any(re.search(p, i.get('summary', '')) or re.search(p, _blob) for p in _block_pats):
                err(f'{w}: matches the news block list, likely an obituary or other off-beat item ("{i.get("title", "")[:50]}"); remove it (block, blockSections and blockPatterns in data/news-sources.json keep new ones out)')
            if i.get('q') and not i.get('qOk') and str(i.get('d', ''))[:10] >= (datetime.date.fromisoformat(TODAY) - datetime.timedelta(days=_src.get('question', {}).get('days', 14))).isoformat():
                warn(f'{w}: is this on the beat? {i["q"]}: "{i.get("title", "")[:70]}" ({i.get("source")}). Editor: keep it (set "qOk": true) or remove it (add part of its URL to "block" in data/news-sources.json). Rulebook D-08.')
            if str(i.get('title', '')).rstrip().endswith(':'): warn(f'{w}: headline is only a label ("{i["title"]}"); fetch_news.py should have joined its subtitle')
        upd = NEWS.get('updated', '')[:10]
        if upd and upd <= TODAY and (datetime.date.fromisoformat(TODAY) - datetime.date.fromisoformat(upd)).days > 7:
            warn(f'news: last gathered {upd}. Run python3 -I tools/fetch_news.py to refresh the headlines.')
    except Exception as ex:
        err(f'data/news.json: cannot parse ({ex})')

# ---------------------------------------------------------------- Money Desk: companies, filings, Rook's Reads
CO = load('companies') if (ROOT / 'data' / 'companies.json').exists() else None
CIDS = set()
if CO:
    TR = {t['id'] for t in CO.get('tranches', [])}
    LISTINGS = {'public', 'ipo', 'private', 'foreign', 'public-body'}
    HEALTH = {'pending', 'stable', 'watch', 'stressed', 'nodata', 'na'}
    ids_unique(CO['companies'], 'companies')
    CIDS = {c['id'] for c in CO['companies']}
    for c in CO['companies']:
        w = f"companies/{c.get('id')}"
        for f in ['id', 'name', 'tranche', 'listing', 'tie', 'health', 'checked']:
            if f not in c: err(f'{w}: missing {f}')
        for t in [c.get('tranche'), *c.get('also', [])]:
            if t not in TR: err(f'{w}: unknown tranche {t!r}')
        if c.get('listing') not in LISTINGS: err(f'{w}: unknown listing {c.get("listing")!r}')
        if c.get('listing') in ('public', 'ipo') and not (c.get('sec') or {}).get('cik'): warn(f'{w}: a US-listed company with no SEC CIK, so no filings will be collected')
        cik = (c.get('sec') or {}).get('cik')
        if cik and not re.match(r'^\d{10}$', cik): err(f'{w}: CIK must be 10 digits with leading zeros, got {cik!r}')
        for pid in c.get('projects', []):
            if pid not in PIDS | EXTRA: err(f'{w}: unknown project {pid!r}')
        if c.get('node') and c['node'] not in nids: err(f'{w}: unknown network node {c["node"]!r}')
        if c.get('parent') and c['parent'] not in CIDS: err(f'{w}: unknown parent {c["parent"]!r}')
        h = c.get('health', {})
        if h.get('status') not in HEALTH: err(f'{w}: unknown health status {h.get("status")!r}')
        if h.get('status') in ('stable', 'watch', 'stressed'):
            if not h.get('why') or not h.get('approved'): err(f'{w}: a published health read needs "why" and the editor\'s "approved" date')
            else: is_date(h['approved'], w + '/health')
        # Every West Virginia tie needs a source (indicator-only companies are exempt).
        if c.get('projects'): sources_ok(c.get('sources'), w)
        else: sources_ok(c.get('sources'), w, required=False) if c.get('sources') else None
        for f in c.get('facts', []):
            if not f.get('k') or not f.get('v'): err(f'{w}: bad fact {f!r}')
        if c.get('facts') and not c.get('factsAsOf'): err(f'{w}: curated facts need factsAsOf (which filing, which period)')
        if 'watch' in c: err(f'{w}: "watch" was replaced by "catalysts" (each with t, src, and an optional date)')
        for x in c.get('catalysts', []):
            if not x.get('t'): err(f'{w}: catalyst without text')
            sources_ok([x.get('src')] if x.get('src') else [], f"{w}/catalyst {x.get('t', '')[:40]}")
            if x.get('d'):
                is_date(x['d'], f'{w}/catalyst')
                if len(x['d']) == 10 and x['d'] < TODAY:
                    warn(f"{w}: catalyst date {x['d']} has passed ({x['t'][:50]}). Record what happened and remove or update it.")
            if x.get('verify'): warn(f"{w}: ⚠ Verify still open on a catalyst: {x['verify'][:70]}")
        for kid in c.get('docket', []):
            if kid not in {k['id'] for k in DK}: err(f'{w}: unknown docket id {kid!r}')
        if '—' in json.dumps(c, ensure_ascii=False): err(f'{w}: em dash in site text')
        stale(c, w, a.company_stale_days)
        if c.get('verify'): warn(f'{w}: ⚠ Verify still open: {c["verify"][:80]}')
    for s in CO.get('signals', []):
        if not s.get('source', {}).get('url', '').startswith('https://'): err(f"companies/signals/{s.get('id')}: needs a source URL")
        for cid in s.get('companies', []):
            if cid not in CIDS: err(f"companies/signals/{s.get('id')}: unknown company {cid!r}")
    tr = CO.get('trendRule', {})
    if tr and not (isinstance(tr.get('pct'), (int, float)) and tr['pct'] > 0 and isinstance(tr.get('quarters'), int) and 1 <= tr['quarters'] <= 4):
        err('companies.trendRule: pct must be a positive number and quarters 1 to 4')

fp = ROOT / 'data' / 'filings.json'
if fp.exists():
    try:
        FIL = json.loads(fp.read_text())
        for cid in FIL.get('sec', {}):
            if CO and cid not in CIDS: warn(f'filings: data for {cid!r}, which is no longer on the roster (the next collector run drops it)')
        upd = FIL.get('updated', '')[:10]
        if upd and upd <= TODAY and (datetime.date.fromisoformat(TODAY) - datetime.date.fromisoformat(upd)).days > 7:
            warn(f'filings: last collected {upd}. Check the update-news workflow and the SEC_USER_AGENT secret.')
        if re.search(r'[\w.+-]+@[\w-]+\.[\w.]+', fp.read_text()): err('filings.json contains an email address. The SEC contact must never be written to disk.')
    except Exception as ex:
        err(f'data/filings.json: cannot parse ({ex})')

# ---------------------------------------------------------------- rulebook wording (newsdesk/checks.json, shared with the voicing tool)
try: RULES = json.loads((ROOT / 'newsdesk' / 'checks.json').read_text())
except Exception as ex: RULES = {}; err(f'newsdesk/checks.json: cannot parse ({ex})')
def wording(w, d, page, script_path):
    """E-07: no spoken "quote" markers. E-08: gaps are "what we're looking into". Each applies from the day the editor set it."""
    script = ''
    if script_path and script_path.exists(): script = re.split(r'^---\s*$', script_path.read_text(), maxsplit=1, flags=re.M)[0]
    for key, texts in (('quoteMarkers', {'spoken script': script}), ('gapWording', {'page': page, 'spoken script': script})):
        rule = RULES.get(key)
        if not rule or not d or d < rule['from']: continue
        for where, text in texts.items():
            for pat in rule['patterns']:
                for m in re.finditer(pat, text, re.I):
                    err(f'{w}: {where} says "{m.group(0).strip()}" (rulebook {rule["rule"]}): …{" ".join(text[max(0, m.start() - 40):m.end() + 40].split())}…')

def receipt(w, d, audio, longer):
    """A-06: every paid run leaves a record of estimate against actual; longer audio also records the editor's sign-off (A-03)."""
    rule = RULES.get('audioReceipt')
    if not rule or not audio or not d or d < rule['from']: return
    rp_ = ROOT / audio.replace('.mp3', '.voice.json')
    if not rp_.exists(): err(f'{w}: audio has no receipt beside it ({rp_.name}); rulebook {rule["rule"]} needs estimate against actual'); return
    try: rec = json.loads(rp_.read_text())
    except Exception as ex: err(f'{w}: receipt {rp_.name} cannot be read ({ex})'); return
    if rec.get('estimate') is None: err(f'{w}: receipt has no estimate (rulebook {rule["rule"]}); voice with the current tool')
    if rec.get('credits_used') is None: warn(f'{w}: receipt has no credits used (the account counter was not readable); add the number to the run report')
    if longer and not rec.get('signoff'): err(f'{w}: receipt has no editor sign-off on the estimate (rulebook A-03)')

def quotes_kept(w, d, page, script_path):
    """E-06: a quote on the page is not dropped from the spoken script. A warning: the editor may have made the call (for example L-041)."""
    rule = RULES.get('quotesKept')
    if not rule or not d or d < rule['from'] or not script_path or not script_path.exists(): return
    sq = lambda t: ''.join(re.sub(r'[^a-z0-9 ]', ' ', t.lower().replace('-', ' ').replace('\u2019', "'").replace("'", '')).split())
    script = sq(re.split(r'^---\s*$', script_path.read_text(), maxsplit=1, flags=re.M)[0])
    for q in re.findall(r'["\u201c]([^"\u201d]{3,})["\u201d]', page):
        if sq(q) and sq(q) not in script: warn(f'{w}: page quote is not in the spoken script (rulebook {rule["rule"]}; fine only if the editor made that call): "{q.strip()[:80]}"')

rp = ROOT / 'data' / 'reads.json'
if rp.exists():
    try:
        RD = json.loads(rp.read_text())
        ids_unique(RD.get('reads', []), 'reads')
        DIRECTIVE = re.compile(r"\b(buy|sell|short|hold) (the |this |these |its )?(stock|shares|name|dip)\b|\bprice target\b|\b(strong|must) (buy|sell)\b|\byou should (buy|sell|invest)\b|\b(will|is going to) (soar|crash|double|moon)\b|\bundervalued\b|\bovervalued\b", re.I)
        for r in RD.get('reads', []):
            w = f"reads/{r.get('id')}"
            for f in ['id', 'd', 'title', 'body', 'sources', 'mercer']:
                if f not in r: err(f'{w}: missing {f}')
            is_date(r.get('d'), w)
            text = ' '.join(r.get('body', []))
            words = len(re.findall(r"[\w'’.$%-]+", text))
            if words > 850: err(f'{w}: {words} words. Rook\'s cap is 850.')
            if '—' in text or '—' in r.get('title', ''): err(f'{w}: em dash in the Read (site style: none)')
            m = DIRECTIVE.search(text)
            if m: err(f'{w}: directive investment language ({m.group(0)!r}). Rewrite as analysis, not advice.')
            ns = {s.get('n') for s in r.get('sources', [])}
            used = {int(x) for x in re.findall(r'\[(\d+)\]', text)}
            for n in used - ns: err(f'{w}: cites [{n}] but has no source {n}')
            for n in ns - used: warn(f'{w}: source {n} is listed but never cited')
            for s in r.get('sources', []):
                if not str(s.get('url', '')).startswith('https://') or not s.get('label'): err(f'{w}: bad source {s!r}')
            mc = r.get('mercer', {})
            if mc.get('status') != 'CLEARED': err(f'{w}: only Reads Mercer has CLEARED can publish (status {mc.get("status")!r})')
            if not mc.get('audit'): err(f'{w}: Mercer\'s makenomistakes audit line is missing')
            for dn in ('1', '2', '3', '4'):
                if dn not in mc.get('duties', {}): err(f'{w}: Mercer duty {dn} not recorded')
            for cid in r.get('companies', []):
                if CO and cid not in CIDS: err(f'{w}: unknown company {cid!r}')
            for pid in r.get('projects', []):
                if pid not in PIDS | EXTRA: err(f'{w}: unknown project {pid!r}')
            for cn in r.get('counties', []):  # optional: which counties an episode is about (content suggestions)
                if cn not in COUNTIES: err(f'{w}: unknown county {cn!r}')
            if r.get('audio') and not (ROOT / r['audio']).exists(): err(f'{w}: audio file {r["audio"]} is missing')
            wording(w, r.get('d'), text, ROOT / 'audio' / 'rook' / f'{r.get("id")}.script.md')
            receipt(w, r.get('d'), r.get('audio'), False)
    except Exception as ex:
        err(f'data/reads.json: cannot parse ({ex})')

# ---------------------------------------------------------------- series (The Road So Far; tools/series_add.py writes it)
sp_ = ROOT / 'data' / 'series.json'
if sp_.exists():
    try:
        SERS = json.loads(sp_.read_text()).get('episodes', [])
        ids_unique(SERS, 'series')
        for x in SERS:
            w = f"series/{x.get('id')}"
            for k in ('id', 'n', 'd', 'title', 'summary', 'blocks', 'sources'):
                if not x.get(k): err(f'{w}: missing {k}')
            text = ' '.join(p for b in x.get('blocks', []) for p in b.get('body', []))
            ns = {s.get('n') for s in x.get('sources', [])}
            for n in {int(v) for v in re.findall(r'\[(\d+)\]', text)} - ns: err(f'{w}: cites [{n}] but has no source {n}')
            for s in x.get('sources', []):
                if not str(s.get('url', '')).startswith('https://') or not s.get('label'): err(f'{w}: bad source {s!r}')
            if '\u2014' in text: err(f'{w}: em-dash in the text')
            if not x.get('approved'): warn(f'{w}: not approved by the editor yet; it will not show on the site or in the feed')
            if x.get('audio'):
                if not (ROOT / x['audio']).exists(): err(f'{w}: audio file {x["audio"]} is missing')
                sc = ROOT / x['audio'].replace('.mp3', '.script.md')
                if not sc.exists(): warn(f'{w}: no spoken script beside the audio, so no transcript')
                elif 'synthetic voice' not in sc.read_text().split('\n## ', 2)[1]: err(f'{w}: the first spoken section must say "synthetic voice" (Apple 1.11)')
            wording(w, x.get('d'), ' '.join([text] + [str(b.get('title', '')) for b in x.get('blocks', [])]),
                    ROOT / x['audio'].replace('.mp3', '.script.md') if x.get('audio') else None)
            receipt(w, x.get('d'), x.get('audio'), True)
            quotes_kept(w, x.get('d'), text, ROOT / x['audio'].replace('.mp3', '.script.md') if x.get('audio') else None)
            for pid in x.get('projects', []):
                if pid not in PIDS | EXTRA: err(f'{w}: unknown project {pid!r}')
            for cn in x.get('counties', []):
                if cn not in COUNTIES: err(f'{w}: unknown county {cn!r}')
    except Exception as ex:
        err(f'data/series.json: cannot parse ({ex})')

# ---------------------------------------------------------------- articles (catch-up articles from content suggestions; longform pieces at /stories/<id>)
ap_ = ROOT / 'data' / 'articles.json'
if ap_.exists():
    try:
        ARTS = json.loads(ap_.read_text())
        ids_unique(ARTS, 'articles')
        for x in ARTS:
            w = f"articles/{x.get('id')}"
            for f in ['id', 'd', 'kind', 'title', 'counties', 'projects', 'body', 'sources', 'checked']:
                if f not in x: err(f'{w}: missing {f}')
            is_date(x.get('d'), w)
            if not (isinstance(x.get('checked'), str) and len(x['checked']) == 10 and is_date(x['checked'], w + ' checked')):
                err(f"{w}: checked must be the YYYY-MM-DD date of the audit (got {x.get('checked')!r}); put the audit line in 'audit'")
            kind = x.get('kind')
            if kind not in ('catchup', 'longform'): err(f"{w}: kind must be 'catchup' or 'longform' (got {kind!r})")
            if kind == 'longform' and not x.get('dek'): err(f'{w}: a longform article needs a dek (one-line summary)')
            if x.get('event') and x['event'] not in {e.get('id') for e in EV}: err(f"{w}: unknown event {x['event']!r}")
            for cn in x.get('counties', []):
                if cn != 'Statewide' and cn not in COUNTIES: err(f'{w}: unknown county {cn!r}')
            for pid in x.get('projects', []):
                if pid not in PIDS | EXTRA: err(f'{w}: unknown project {pid!r}')
            text = ' '.join(p for p in x.get('body', []) if not p.startswith('## '))
            words = len(re.findall(r"[\w'’.$%-]+", text))
            lo, hi = (500, 1500) if kind == 'longform' else (150, 400)
            if not lo <= words <= hi: warn(f'{w}: {words} words; {kind} articles run {lo} to {hi}')
            if kind != 'longform' and any(p.startswith('## ') for p in x.get('body', [])): err(f'{w}: only longform articles have ## subheads')
            if '—' in text or '—' in x.get('title', ''): err(f'{w}: em dash (site style: none)')
            ns = {s.get('n') for s in x.get('sources', [])}
            used = {int(m) for m in re.findall(r'\[(\d+)\]', text)}
            for n in used - ns: err(f'{w}: cites [{n}] but has no source {n}')
            for n in ns - used: warn(f'{w}: source {n} is listed but never cited')
            if not used: err(f'{w}: no citations; every claim needs a source the reader can open')
            for s in x.get('sources', []):
                if not str(s.get('url', '')).startswith('https://') or not s.get('label'): err(f'{w}: bad source {s!r}')
    except Exception as ex:
        err(f'data/articles.json: cannot parse ({ex})')

# ---------------------------------------------------------------- legislative session play-by-play (data/session-<year>.json)
SP_STAGES = {'introduced', 'committee', 'passed-origin', 'passed-both', 'governor', 'law'}
SP_KINDS = {'week-ahead', 'introduced', 'referred', 'hearing', 'committee-vote', 'reading', 'amended', 'floor-vote', 'to-governor',
            'signed', 'vetoed', 'became-law', 'died', 'note'}
SP_AT = re.compile(r'^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2})?$')
for _sf in sorted((ROOT / 'data').glob('session-*.json')):
    _w = f'data/{_sf.name}'
    try: SS = json.loads(_sf.read_text())
    except Exception as ex: err(f'{_w}: cannot parse ({ex})'); continue
    _miss = [k for k in ('session', 'opens', 'sine_die', 'days', 'bills', 'log') if k not in SS]
    if _miss: err(f'{_w}: missing {", ".join(_miss)}'); continue
    is_date(SS['opens'], _w); is_date(SS['sine_die'], _w)
    ids_unique(SS['bills'], f'{_w} bills'); ids_unique(SS['log'], f'{_w} log')
    BIDS = {b.get('id') for b in SS['bills']}
    for b in SS['bills']:
        bw = f"{_w} bill {b.get('id')}"
        if not re.match(r'^[a-z]+\d+$', str(b.get('id', ''))): err(f'{bw}: id is the bill number in lowercase, like hb1234')
        if not b.get('num') or not b.get('title'): err(f'{bw}: needs num and title')
        if b.get('stage') not in SP_STAGES: err(f"{bw}: stage {b.get('stage')!r} is not one of {sorted(SP_STAGES)}")
        if b.get('out') not in (None, 'died', 'vetoed'): err(f"{bw}: out is 'died', 'vetoed', or absent")
        if b.get('docket') and b['docket'] not in {k['id'] for k in DK}: err(f"{bw}: unknown docket card {b['docket']!r}")
        sources_ok(b.get('sources'), bw)
    LIDS = {x.get('id') for x in SS['log']}
    for x in SS['log']:
        lw = f"{_w} log {x.get('id')}"
        if not SP_AT.match(str(x.get('at', ''))): err(f"{lw}: at is YYYY-MM-DD, or YYYY-MM-DDTHH:MM (Eastern) when the time is known"); continue
        is_date(x['at'][:10], lw)
        if x.get('kind') not in SP_KINDS: err(f"{lw}: kind {x.get('kind')!r} is not one of {sorted(SP_KINDS)}")
        if not x.get('t'): err(f'{lw}: no text')
        if not str(x.get('src', '')).startswith(('https://', 'http://')): err(f'{lw}: no source')
        if 'psc.state.wv.us' in str(x.get('src', '')): warn(f'{lw}: PSC source; the desk never fetches psc.state.wv.us, so this must come from the digest email')
        if x.get('bill') and x['bill'] not in BIDS: err(f"{lw}: bill {x['bill']!r} is not on the board (add it to bills first)")
        if x.get('kind') not in ('week-ahead', 'note') and not x.get('bill'): err(f'{lw}: a {x.get("kind")} entry names its bill')
        if x.get('kind') == 'floor-vote' and not x.get('tally'): err(f'{lw}: a floor vote carries its tally')
        if x.get('corrects') and x['corrects'] not in LIDS: err(f"{lw}: corrects {x['corrects']!r}, which is not in the log")
        if x['at'][:10] > TODAY: err(f'{lw}: dated in the future ({x["at"]})')
        if not SS['opens'] <= x['at'][:10] and x.get('kind') != 'week-ahead': warn(f'{lw}: dated before the session opens')
    # Append-only: the log never loses or rewrites an entry that is already on main.
    try:
        import subprocess as _sp0
        _old = _sp0.run(['git', '-C', str(ROOT), 'show', f'origin/main:data/{_sf.name}'], capture_output=True, text=True)
        if _old.returncode == 0:
            _was = {x['id']: x for x in json.loads(_old.stdout).get('log', [])}
            _now = {x['id']: x for x in SS['log']}
            for _id, _x in _was.items():
                if _id not in _now: err(f'{_w} log {_id}: removed; published entries stay (add a correction entry instead)')
                elif _now[_id] != _x: err(f'{_w} log {_id}: changed after publishing; add a correction entry (kind "note", corrects "{_id}") instead')
    except Exception: pass
    print(f'session {_sf.stem[8:]}: {len(SS["bills"])} bills, {len(SS["log"])} log entries')

# ---------------------------------------------------------------- pages (PR 3: real URLs, one HTML file per page)
import html as _html, re as _re, subprocess as _sp, tempfile as _tf
_root = pathlib.Path(__file__).resolve().parent.parent
_js = '\n'.join(f.read_text() for f in (_root / 'assets' / 'js').rglob('*.js') if f.name != 'main.js') + (_root / 'index.html').read_text()
for _m in sorted(set(_re.findall(r'["\'`]#/[a-z]*', _js))): err(f'old hash link {_m[1:]} in assets/js or index.html; use the real path (see PATHS in assets/js/main.js)')
with _tf.TemporaryDirectory() as _tmp:
    _r = _sp.run([sys.executable, '-I', str(_root / 'tools' / 'build_pages.py'), '--out', _tmp], capture_output=True, text=True)
    if _r.returncode: err('build_pages.py failed: ' + (_r.stderr.strip().splitlines() or ['?'])[-1])
    else:
        _out = pathlib.Path(_tmp); _titles = {}
        for _f in sorted(_out.rglob('*.html')):
            _d = _f.read_text(); _rel = str(_f.relative_to(_out))
            _t = _html.unescape(_re.search(r'<title>(.*?)</title>', _d, _re.S).group(1))
            _desc = _html.unescape(_re.search(r'<meta name="description" content="([^"]*)"', _d).group(1))
            _canon = _re.search(r'<link rel="canonical" href="([^"]*)"', _d).group(1)
            if _rel.endswith('index.html'): continue  # same page as the .html beside its folder
            if _t in _titles and _rel != '404.html': err(f'page title used twice: "{_t}" ({_titles[_t]}, {_rel})')
            _titles[_t] = _rel
            if len(_t) > 70: warn(f'{_rel}: title is {len(_t)} characters; search results show about 60')
            if not 50 <= len(_desc) <= 160: warn(f'{_rel}: description is {len(_desc)} characters (aim for 50 to 155)')
            if _rel != '404.html' and not _canon.endswith('/' + _rel[:-5]): err(f'{_rel}: canonical {_canon} does not match its address')
        _sm = (_out / 'assets' / 'sitemap.xml').read_text()
        for _loc in _re.findall(r'<loc>https://wvaihub\.com(/[^<]*)</loc>', _sm):
            if _loc != '/' and not (_out / (_loc.strip('/') + '.html')).exists(): err(f'sitemap lists {_loc} but no page was built for it')
        print(f'pages: {len(_titles)} built, {len(_re.findall("<loc>", _sm))} in the sitemap')
        # PR 5: every county and project page has its Follow feeds, and each one reads back.
        import xml.etree.ElementTree as _ET
        _r = _sp.run([sys.executable, '-I', str(_root / 'tools' / 'build_follow.py'), '--out', _tmp], capture_output=True, text=True)
        if _r.returncode: err('build_follow.py failed: ' + (_r.stderr.strip().splitlines() or ['?'])[-1])
        else:
            _nf = 0
            for _kind in ('counties', 'projects'):
                for _f in sorted((_out / _kind).glob('*.html')):
                    if _f.name == 'index.html': continue
                    _base = _out / 'feeds' / _kind / _f.stem
                    _ics, _xml = _base.with_suffix('.ics'), _base.with_suffix('.xml')
                    if not _ics.exists() or not _xml.exists(): err(f'{_kind}/{_f.stem}: Follow feed missing (feeds/{_kind}/{_f.stem}.ics or .xml)'); continue
                    _c = _ics.read_text()
                    if not (_c.startswith('BEGIN:VCALENDAR') and _c.rstrip().endswith('END:VCALENDAR') and _c.count('BEGIN:VEVENT') == _c.count('END:VEVENT')):
                        err(f'feeds/{_kind}/{_f.stem}.ics is not a well-formed calendar')
                    try: _ET.parse(_xml)
                    except _ET.ParseError as _e: err(f'feeds/{_kind}/{_f.stem}.xml does not parse: {_e}')
                    _nf += 1
            print(f'follow feeds: {_nf} county and project pages, each with a calendar and an RSS feed')
            for _sf in sorted((_root / 'data').glob('session-*.json')):
                _yr = _sf.stem.split('-', 1)[1]; _x = _out / 'feeds' / 'session' / f'{_yr}.xml'
                if not _x.exists(): err(f'feeds/session/{_yr}.xml was not built')
                else:
                    try: _ET.parse(_x)
                    except _ET.ParseError as _e: err(f'feeds/session/{_yr}.xml does not parse: {_e}')

# ---------------------------------------------------------------- wording that goes stale
# Three tripwires for text that says "expected", "planned" or "coming soon" and quietly goes out of date.
# 1. reviewBy: any record in the files below may carry "reviewBy": "YYYY-MM-DD" (and "reviewWhy"); warn once it arrives.
# 2. Text dates: a provisional word ("expected", "planned", "will", ...) shortly before a date that has passed.
#    Relative words ("later this year", "next month") in a record whose own date "d" is over 30 days old.
#    Put "noReview": true on a record to silence a false alarm. Desk log and Reads are dated records: never scanned.
# 3. data/provisional.json: placeholder copy that lives in code (dashed "planned" chips, "coming soon").
_TODAY_D = datetime.date.fromisoformat(TODAY)
_MON = {m: i + 1 for i, m in enumerate(['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'])}
_MONRE = r'(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sept?(?:ember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?'
_DATES = re.compile(
    rf'\b{_MONRE}\s+(\d{{1,2}}),?\s+(20\d\d)\b'                       # Nov 16, 2026
    rf'|\b{_MONRE}\s+(?:of\s+)?(20\d\d)\b'                             # November 2026
    r'|\b(early|mid|late|spring|summer|fall|autumn|winter)[\s-]+(?:of\s+)?(20\d\d)\b'  # early 2027, summer of 2027
    r'|\b(?:by|in|until|through)\s+(20\d\d)\b', re.I)                  # by 2028
_PROV = re.compile(r'\b(expected|expects?|planned|plans? to|will|scheduled|due|set (?:for|to)|on or (?:about|around)|not yet|anticipated|projected|slated|targets?|aims? to)\b', re.I)
_RELATIVE = re.compile(r'\b(later this (?:year|month|week|fall|spring|summer|winter)|this (?:week|month)|next (?:week|month|year)|in the coming (?:days|weeks|months)|soon)\b', re.I)
_SEASON_END = {'early': (4, 30), 'mid': (8, 31), 'late': (12, 31), 'spring': (6, 20), 'summer': (9, 22), 'fall': (12, 20), 'autumn': (12, 20)}
_SKIP_KEYS = {'sources', 'src', 'url', 'verify', 'flag', 'label', 'reviewWhy', 'id', 'href', 'audio', 'img'}

def _last_day(y, m):
    return (datetime.date(y + (m == 12), m % 12 + 1, 1) - datetime.timedelta(days=1))
def _date_end(mt):
    """The last day a matched date phrase could still mean. 'early 2027' -> Apr 30, 2027."""
    g = mt.groups()
    if g[0]:
        try: return datetime.date(int(g[2]), _MON[g[0][:3].lower()], int(g[1]))
        except ValueError: return None
    if g[3]: return _last_day(int(g[4]), _MON[g[3][:3].lower()])
    if g[5]:
        y, w = int(g[6]), g[5].lower()
        if w == 'winter': return datetime.date(y + 1, 3, 20)
        mo, dy = _SEASON_END[w]; return datetime.date(y, mo, dy)
    return datetime.date(int(g[7]), 12, 31)
def _period_end(d):
    if not isinstance(d, str) or not DATE.match(d): return None
    if len(d) == 4: return datetime.date(int(d), 12, 31)
    if len(d) == 7: return _last_day(int(d[:4]), int(d[5:7]))
    return datetime.date.fromisoformat(d)
def _strings(o, path, quiet=False):
    """Yield (path, key, text, owning record) for every string in a record tree, skipping source fields."""
    if isinstance(o, dict):
        quiet = quiet or o.get('noReview') is True
        here = f"{path}/{o['id']}" if isinstance(o.get('id'), str) and not path.endswith('/' + o['id']) else path
        for k, v in o.items():
            if k in _SKIP_KEYS: continue
            if isinstance(v, str):
                if not quiet: yield here, k, v, o
            else: yield from _strings(v, here + ('' if isinstance(v, list) else f'/{k}'), quiet)
    elif isinstance(o, list):
        for v in o: yield from _strings(v, path, quiet)
def _records(o, path):
    if isinstance(o, dict):
        here = f"{path}/{o['id']}" if isinstance(o.get('id'), str) else path
        yield here, o
        for k, v in o.items(): yield from _records(v, here if isinstance(v, list) else f'{here}/{k}')
    elif isinstance(o, list):
        for v in o: yield from _records(v, path)

_SCAN = {'projects': P, 'docket': DK, 'events': EV, 'people': PPL, 'hubs': HUBS, 'companies': CO}
_seen_txt = set()
for _name, _data in _SCAN.items():
    if _data is None: continue
    for _w, _rec in _records(_data, _name):
        if 'reviewBy' in _rec and is_date(_rec['reviewBy'], _w + '/reviewBy') and _rec['reviewBy'] and _period_end(_rec['reviewBy']) <= _TODAY_D:
            warn(f"{_w}: review due {_rec['reviewBy']}: {_rec.get('reviewWhy') or 'reread this text and update it or move reviewBy'}")
    for _w, _k, _txt, _rec in _strings(_data, _name):
        for _m in _DATES.finditer(_txt):
            _end = _date_end(_m)
            if not _end or _end >= _TODAY_D: continue
            _before = _txt[max(0, _m.start() - 80):_m.start()]
            _pv = list(_PROV.finditer(_before))
            if not _pv: continue
            if re.search(r'\b(after|since|as of|from|through)\s*$', _before, re.I): continue   # "due in the 12 months after Sep 30" counts forward
            _key = (_w, _k, _m.group(0))
            if _key in _seen_txt: continue
            _seen_txt.add(_key)
            _snip = _txt[max(0, _m.start() - 80) + _pv[-1].start():_m.end()]
            warn(f'{_w}: says "{_snip[:90]}" but {_m.group(0)} has passed. Update it with what happened (and its source), or add "noReview": true if it reads correctly.')
        _own = _period_end(_rec.get('d'))
        _rm = _RELATIVE.search(_txt)
        if _rm and _own and (_TODAY_D - _own).days > 30:
            warn(f'{_w}: says "{_rm.group(0)}" in text dated {_rec["d"]}; that time has likely passed. Reword with a real date, or add "noReview": true.')

# The registry of placeholder copy in code. A dashed "planned" chip or "coming soon" without an entry fails the build,
# so a new placeholder can't appear without someone deciding when it gets reviewed.
_PV_PATH = ROOT / 'data' / 'provisional.json'
_PV = []
if _PV_PATH.exists():
    try: _PV = json.loads(_PV_PATH.read_text())
    except Exception as ex: err(f'data/provisional.json: cannot parse ({ex})')
for _x in _PV:
    _w = f"provisional/{_x.get('id')}"
    _miss = [f for f in ('id', 'file', 'match', 'trigger', 'owner', 'reviewBy') if not _x.get(f)]
    if _miss: err(f'{_w}: missing {", ".join(_miss)}'); continue
    _f = ROOT / _x['file']
    if not _f.exists(): warn(f"{_w}: {_x['file']} no longer exists; delete this entry"); continue
    if _x['match'] not in _f.read_text(): warn(f"{_w}: \"{_x['match']}\" is gone from {_x['file']}; delete this entry"); continue
    if is_date(_x['reviewBy'], _w) and _period_end(_x['reviewBy']) <= _TODAY_D:
        warn(f"{_w}: review due {_x['reviewBy']} ({_x['owner']}): is \"{_x['match']}\" still true? Changes when: {_x['trigger']}")
_PLACEHOLDER = re.compile(r'class="fut"|coming soon', re.I)
for _f in [*sorted((ROOT / 'assets' / 'js').rglob('*.js')), ROOT / 'index.html']:
    _rel = _f.relative_to(ROOT).as_posix()
    for _n, _line in enumerate(_f.read_text().splitlines(), 1):
        if _PLACEHOLDER.search(_line) and not any(x.get('file') == _rel and x.get('match') and x['match'] in _line for x in _PV):
            err(f'{_rel}:{_n}: placeholder copy ("planned" chip or "coming soon") with no entry in data/provisional.json. Add one with a reviewBy date, or remove the placeholder.')

# ---------------------------------------------------------------- optional link check
# ---------------------------------------------------------------- county sheet QR codes
# Every county with a printable sheet needs assets/qr/<county>.svg; the sheet hides a missing code
# silently, so say so here. Same county list as tools/build_feeds.py, which writes the codes.
qr_counties = {c for p in P for c in p['counties']} | {c for l in LINES for c in l.get('counties', [])} | {s['county'] for s in ST}
qr_counties |= {e['county'] for e in EV if e.get('county') and e['county'] != 'Statewide'}
for c in sorted(qr_counties):
    q = re.sub(r'[^a-z0-9]+', '-', c.lower()).strip('-')
    if not (ROOT / 'assets' / 'qr' / f'{q}.svg').exists():
        warn(f'assets/qr/{q}.svg is missing, so the {c} County sheet prints without a QR code. Run: pip install segno && python3 -I tools/build_feeds.py')

if a.links:
    urls = set()
    if CO:
        for c in CO['companies']: urls.update(s['url'] for s in c.get('sources', []))
        urls.update(s['source']['url'] for s in CO.get('signals', []))
    for lst in [*(p['sources'] for p in P), *(k['sources'] for k in DK), *(e.get('sources', []) for e in EV), *(x['sources'] for x in PPL), *(l['sources'] for l in LINES)]:
        urls.update(s['url'] for s in lst)
    urls.update(e['src'] for e in NET['edges']); urls.update(x['src'] for x in DESK); urls.update(s['url'] for s in ST)
    for s in ST: urls.update(u for u in [s.get('video'), *(s.get('links') or {}).values()] if u)  # the minutes link on a county sheet was dead
    for p in P: urls.update(t['src'] for t in p.get('timeline', []) if t.get('src'))
    for h in HUBS:
        for s in h['stories']: urls.update(x['url'] for x in s['sources'])
    def fetch(u):
        try:
            req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (WV AI Hub link check)'}, method='GET')
            with urllib.request.urlopen(req, timeout=20) as r: return u, r.status
        except Exception as ex: return u, getattr(ex, 'code', None) or type(ex).__name__
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        for u, code in pool.map(fetch, sorted(urls)):
            if code != 200:
                (warn if 'psc.state.wv.us' in u or code in (401, 403, 429) else err)(f'link {code}: {u}')
    print(f'checked {len(urls)} links')

# ---------------------------------------------------------------- template placeholders left in the data (e.g. "{events}")
PLACEHOLDER = re.compile(r'^\{[a-z_]+\}$')
def walk_strings(o, path):
    if isinstance(o, dict):
        for k, v in o.items(): yield from walk_strings(v, f'{path}.{k}')
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from walk_strings(v, f'{path}[{i}]')
    elif isinstance(o, str): yield path, o
for f in sorted((ROOT / 'data').glob('*.json')):
    try: doc = json.loads(f.read_text())
    except Exception: continue  # parse errors are reported where each file is loaded
    for path, v in walk_strings(doc, f.name):
        if PLACEHOLDER.match(v.strip()): err(f'{path}: unfilled placeholder {v!r}')

# ---------------------------------------------------------------- the rulebook checks itself (newsdesk/)
ND = ROOT / 'newsdesk'
if (ND / 'rules').is_dir():
    RULE_IDS, RULE_TEXT = set(), {}
    for f in sorted((ND / 'rules').glob('*.md')):
        for rid, title, body in re.findall(r'^### ([A-Z]-\d\d)  ([^\n]+)\n(.*?)(?=^### |\Z)', f.read_text(), re.S | re.M):
            if rid in RULE_IDS: err(f'newsdesk/rules/{f.name}: rule {rid} appears twice')
            RULE_IDS.add(rid)
            for line in ('Rule', 'Why', 'Applies', 'Enforced', 'Decision'):
                m = re.search(rf'^\| \*\*{line}\*\* \| (.*?) \|\s*$', body, re.M)
                if not m or not m.group(1).strip(): err(f'newsdesk/rules/{f.name}: {rid} has no "{line}" line')
                elif line == 'Rule': RULE_TEXT[rid] = m.group(1).strip()
                elif line == 'Decision':
                    for lid in re.findall(r'\bL-\d{3}\b', m.group(1)):
                        if not re.search(rf'^\| ~*{lid}~* \|', (ND / 'decisions.md').read_text(), re.M): err(f'newsdesk/rules/{f.name}: {rid} cites {lid}, which is not in the decision log')
    HOMES = [ROOT / 'CLAUDE.md', ROOT / 'README.md', ROOT / 'CONTRIBUTING.md', ROOT / 'docs' / 'update-plan.md']
    HOMES += sorted(ND.rglob('*.md')) + sorted((ROOT / '.claude' / 'skills').rglob('*.md')) + sorted((ROOT / 'tools').glob('*.py'))
    for f in HOMES:
        if not f.exists(): continue
        t, rel = f.read_text(), f.relative_to(ROOT)
        for rid in sorted(set(re.findall(r'(?<![\w-])([ESPADW]-\d\d)(?![\w-])', t)) - RULE_IDS):
            if rid == 'W-01' or (ND / 'annex-template.md') == f: continue   # W-01 is a chat habit listed in checks.md; the annex model uses sample numbers
            err(f'{rel}: cites rule {rid}, which is not in the rulebook')
        if ND not in f.parents:
            flat = ' '.join(t.split())
            for rid, text in RULE_TEXT.items():
                if len(text) >= 60 and ' '.join(text.split()) in flat: warn(f'{rel}: restates rule {rid} word for word; cite the number instead')

for w in warnings: print('WARN ', w)
for e in errors: print('ERROR', e)
print(f'\n{len(errors)} errors, {len(warnings)} warnings · {len(P)} projects, {len(DK)} docket items, {len(EV)} events, {len(ST)} standing meetings, {len(NET["edges"])} connections · as of {TODAY}')
sys.exit(1 if errors else 0)
