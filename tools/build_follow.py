#!/usr/bin/env python3
"""Write a calendar and an RSS feed for every county and every project, so people can follow one place.

  feeds/counties/<slug>.ics   events held in the county, plus statewide dates and PSC steps for any project
                              or power line that crosses it (local events elsewhere on a line stay local)
  feeds/counties/<slug>.xml   desk-log updates for those same projects and lines
  feeds/projects/<id>.ics     events tagged to the project
  feeds/projects/<id>.xml     desk-log updates tagged to the project

Statewide-only events (an election, a legislative session) stay in the main calendar.ics, so county
feeds stay local. Regular commission meetings go in the county feed only when data/standing.json gives
the meeting a `schedule` (its rule is confirmed, no ⚠ Verify): each one becomes dated entries for the
next REG_DAYS days, labeled "regular meeting" with a note to check the agenda. Every deploy rolls the
window forward, so subscribed calendars keep getting new dates. Inferred schedules get no `schedule`
and stay on the county page only.

Run at deploy (netlify.toml) and in CI. Output is NOT committed (see .gitignore), so the scheduled
tasks keep editing only data/.

Usage: python3 -I tools/build_follow.py [--out DIR]   (default: the repository root)
"""
import datetime, json, pathlib, re, sys
from email.utils import format_datetime

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))  # -I leaves the script's folder off the path
from feedlib import vevent, vcalendar, on_calendar, rss_text, rfc822

OUT = pathlib.Path(sys.argv[sys.argv.index('--out') + 1]) if '--out' in sys.argv else ROOT
DATA = ROOT / 'data'
load = lambda n: json.loads((DATA / f'{n}.json').read_text())
meta, events, desk, projects, lines, standing = load('meta'), load('events'), load('desk'), load('projects'), load('lines'), load('standing')
SITE = meta['site'].rstrip('/')
slug = lambda s: re.sub(r'^-|-$', '', re.sub(r'[^a-z0-9]+', '-', str(s).lower()))
stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')

# The same county set as tools/build_pages.py and assets/js/data.js: anywhere a project, line, standing meeting or event sits.
counties = {}
def addc(name, kind=None, val=None):
    if not name or name == 'Statewide': return
    c = counties.setdefault(name, {'name': name, 'slug': slug(name), 'ids': set()})
    if val: c['ids'].add(val)
for p in projects:
    for c in p['counties']: addc(c, 'p', p['id'])
for l in lines:
    for c in l.get('counties') or []: addc(c, 'l', l['id'])
for s in standing: addc(s['county'])
for e in events: addc(e.get('county'))

# ---- regular meetings from data/standing.json `schedule`: [{day: MO..SU, time: "HH:MM", nth?: [1..5 | -1], except?: [...]}],
#      minus `skip` dates (YYYY-MM-DD, posted cancellations) plus `extra` dates [{date, time, title?}] (posted special or moved meetings)
REG_DAYS = 91
DAYS = ['MO', 'TU', 'WE', 'TH', 'FR', 'SA', 'SU']
NY = datetime.timezone(datetime.timedelta(hours=-5))
def occurrences(rule, start, days=REG_DAYS):
    out, wd = [], DAYS.index(rule['day'])
    for i in range(days):
        d = start + datetime.timedelta(days=i)
        if d.weekday() != wd: continue
        nth = (d.day - 1) // 7 + 1
        last = (d + datetime.timedelta(days=7)).month != d.month
        tags = {nth} | ({-1} if last else set())
        if rule.get('nth') and not tags & set(rule['nth']): continue
        if rule.get('except') and tags & set(rule['except']): continue
        out.append(d)
    return out

def regular_events(st, start):
    evs, skip = [], set(st.get('skip') or [])
    end = start + datetime.timedelta(days=REG_DAYS)
    dates = [(d, r['time'], None) for r in st.get('schedule') or [] for d in occurrences(r, start) if d.isoformat() not in skip]
    for x in st.get('extra') or []:
        d = datetime.date.fromisoformat(x['date'])
        if start <= d < end: dates.append((d, x['time'], x.get('title')))
    for d, t, title in dates:
        posted = title is not None
        evs.append({'id': f"reg-{slug(st['body'])}-{d.isoformat()}", 'date': d.isoformat(), 'start': t,
                    'title': f"{st['body']} ({title or 'regular meeting'})", 'venue': st.get('where'), 'county': st['county'],
                    'desc': 'Posted by the county.' if posted else f"Regular schedule: {st['rule']}" + ('' if st['rule'].endswith('.') else '.'),
                    'via': f"{SITE}/counties/{slug(st['county'])}",
                    'flag': 'Check the agenda before you go.' if posted else 'This date comes from the regular schedule, not a posted agenda. Meetings can move or be cancelled (holidays especially). Check the agenda before you go.',
                    'sources': [{'label': 'Agendas and notices', 'url': st['url']}], 'regular': True})
    return evs

TODAY_NY = datetime.datetime.now(NY).date()
REGULAR = [e for st in standing for e in regular_events(st, TODAY_NY)]

desk_sorted = sorted(desk, key=lambda x: x['d'], reverse=True)
by_id = {p['id']: p for p in projects}

def desk_entries(ids):
    out = []
    for x in desk_sorted:
        pid = x.get('project')
        if pid not in ids: continue
        out.append({'title': x['t'], 'link': f"{SITE}/projects/{pid}" if pid in by_id else SITE + '/cases',
                    'guid': f"{x['d']}-{slug(x['t'])[:48]}", 'date': rfc822(x['d']), 'desc': x['t'] + ' Source: ' + x['src']})
    return out[:30]

def write(rel, text, newline=None):
    f = OUT / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, newline=newline)

n = {'ics': 0, 'xml': 0, 'events': 0}
def emit(kind, key, name, page, evs, ids):
    vev = [vevent(e, stamp, SITE) for e in sorted(evs, key=lambda e: (e.get('date') or '', e.get('start') or '')) if on_calendar(e)]
    write(f'feeds/{kind}/{key}.ics', vcalendar(f'{name} · WV AI Hub',
          f'Hearings, deadlines and public meetings for {name}, from WV AI Hub. Every item links to its source. {page}', vev), newline='')
    write(f'feeds/{kind}/{key}.xml', rss_text(f'{SITE}/feeds/{kind}/{key}.xml', f'{name} · WV AI Hub',
          f'Dated, sourced updates for {name}, from WV AI Hub.', page, desk_entries(ids)))
    n['ics'] += 1; n['xml'] += 1; n['events'] += len(vev)

def reaches_everyone(e):
    """A project or line event that matters to every county it crosses: a statewide date or a PSC step.
    Local events (an open house in Fisher, a protest in Philippi) stay in their own county's feed."""
    return e.get('county') in (None, '', 'Statewide') or e.get('type') == 'psc'

for c in sorted(counties.values(), key=lambda c: c['name']):
    evs = [e for e in events if e.get('county') == c['name'] or (e.get('project') in c['ids'] and reaches_everyone(e))]
    evs += [e for e in REGULAR if e['county'] == c['name']]
    emit('counties', c['slug'], f"{c['name']} County", f"{SITE}/counties/{c['slug']}", evs, c['ids'])
for p in projects:
    emit('projects', p['id'], p['name'], f"{SITE}/projects/{p['id']}", [e for e in events if e.get('project') == p['id']], {p['id']})

# The legislative session play-by-play: one RSS feed per data/session-<year>.json, newest first.
for sf in sorted(DATA.glob('session-*.json')):
    ss = json.loads(sf.read_text()); yr = sf.stem.split('-', 1)[1]
    bnum = {b['id']: b['num'] for b in ss.get('bills', [])}
    items = []
    for x in sorted(ss.get('log', []), key=lambda x: x['at'], reverse=True)[:60]:
        head = (bnum[x['bill']] + ': ' if x.get('bill') in bnum else '') + x['t']
        when = x['at'] if 'T' in x['at'] else x['at'] + 'T12:00'
        dt = datetime.datetime.fromisoformat(when).replace(tzinfo=datetime.timezone(datetime.timedelta(hours=-5)))
        items.append({'title': head, 'link': f"{SITE}/session/{yr}#{x['id']}", 'guid': f"session-{yr}-{x['id']}",
                      'date': format_datetime(dt), 'desc': head + (' Vote: ' + x['tally'] + '.' if x.get('tally') else '') + ' Source: ' + x['src']})
    write(f'feeds/session/{yr}.xml', rss_text(f'{SITE}/feeds/session/{yr}.xml', f'Legislature {yr} play-by-play · WV AI Hub',
          f'Every move on West Virginia bills about data centers and the power they use, {ss["session"]}, with sources.', f'{SITE}/session/{yr}', items))
    n['xml'] += 1

print(f"build_follow: {len(counties)} counties + {len(projects)} projects → {n['ics']} calendars ({n['events']} event entries) and {n['xml']} RSS feeds in feeds/")
