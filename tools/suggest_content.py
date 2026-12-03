#!/usr/bin/env python3
"""List the content suggestions due today, from the dates already in the calendar.

The daily "content suggestions" task runs this first (.claude/skills/content-suggestions/SKILL.md).
It only finds what is due; the task writes the drafts and puts them on the editor's Review desk.
Nothing here posts, publishes, or edits data.

For every dated event in data/events.json (TBD items have no date and are skipped):

  stage      window (days before the event)   suggestion
  promo      10 to 6                          social post: the county page + the last episode about the county
  catchup    5 to 3                           short catch-up article (what happened since the last episode)
  reminder   2 to 1                           reminder post: time, place, how to take part
  after      0 to 7 days after it ends        new episode or skip, once reporting appears

Statewide events get only catchup and after: no county to promote.
A stage keeps showing until its window closes, so a missed day is caught the next morning.
Each suggestion has a stable id (<event id>--<stage>); the task skips ids already on the desk.

Standing commission meetings have prose schedules and no dates, so they are listed only when their
`next` field starts with a date (YYYY-MM-DD). The task then checks the posted agenda: only a
data-center, zoning, utility or tax item makes it a suggestion.

Usage:
  python3 -I tools/suggest_content.py                 # today (Eastern), JSON to stdout
  python3 -I tools/suggest_content.py --today 2026-11-25 --text
"""
import argparse, datetime, json, pathlib, re, sys
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
load = lambda n: json.loads((DATA / f'{n}.json').read_text())

STAGES = [  # (stage, first day, last day) relative to the event; negative = after it
    ('promo', 10, 6),
    ('catchup', 5, 3),
    ('reminder', 2, 1),
    ('after', 0, -7),
]
COUNTY_STAGES = {'promo', 'reminder'}


def slug(s):
    return re.sub(r'^-|-$', '', re.sub(r'[^a-z0-9]+', '-', str(s).lower()))


def day(s):
    return datetime.date.fromisoformat(str(s)[:10])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--today', default=datetime.datetime.now(ZoneInfo('America/New_York')).date().isoformat())
    ap.add_argument('--text', action='store_true', help='print a readable list instead of JSON')
    a = ap.parse_args()
    today = day(a.today)

    meta, events, standing = load('meta'), load('events'), load('standing')
    projects, lines, desk = load('projects'), load('lines'), load('desk')
    reads = load('reads').get('reads', [])
    news = load('news').get('items', [])
    site = meta['site'].rstrip('/')

    # Which projects and lines touch each county, so a Read or desk entry about a project counts for its counties.
    county_ids = {}
    for p in projects:
        for c in p.get('counties') or []: county_ids.setdefault(c, set()).add(p['id'])
    for l in lines:
        for c in l.get('counties') or []: county_ids.setdefault(c, set()).add(l['id'])

    def last_episode(county, project):
        """Newest published Read tagged to this county, or (statewide) to this project."""
        ids = county_ids.get(county, set()) if county != 'Statewide' else {project}
        for r in sorted(reads, key=lambda r: r['d'], reverse=True):
            if (r.get('mercer') or {}).get('status') != 'CLEARED' or day(r['d']) > today: continue
            if county in (r.get('counties') or []) or ids & set(r.get('projects') or []):
                return {'id': r['id'], 'd': r['d'], 'title': r['title'], 'url': f"{site}/reads/{r['id']}",
                        'audio': f"{site}/{r['audio']}" if r.get('audio') else None,
                        'tagged': 'county' if county in (r.get('counties') or []) else 'project'}
        return None

    def since(county, project, start):
        """Desk-log lines since `start` for the county's projects (or the event's project when statewide)."""
        ids = county_ids.get(county, set()) | ({project} if project else set())
        out = [x for x in desk if x.get('project') in ids and (start is None or x['d'] > start) and day(x['d']) <= today]
        return sorted(out, key=lambda x: x['d'])

    def coverage(e, start):
        """Headlines since the event began that name its county or are tagged to its project."""
        county = e.get('county')
        word = re.compile(rf"\b{re.escape(county)}\b", re.I) if county and county != 'Statewide' else None
        hits = []
        for n in news:
            if day(n['d']) < start: continue
            text = f"{n.get('title', '')} {n.get('summary', '')}"
            if (e.get('project') and e['project'] in (n.get('projects') or [])) or (word and word.search(text)):
                hits.append({'d': n['d'][:10], 'title': n['title'], 'source': n.get('source'), 'url': n['url']})
        return hits[:8]

    items = [dict(e, _kind='event') for e in events if e.get('date') and not e.get('tbd')]
    for s in standing:
        m = re.match(r'(\d{4}-\d{2}-\d{2})', str(s.get('next') or ''))
        if m:
            items.append({'id': f"standing-{slug(s['county'])}-{slug(s['body'])}-{m.group(1)}", 'date': m.group(1),
                          'title': s['body'], 'county': s['county'], 'where': s.get('where'), 'rule': s.get('rule'),
                          'url': s.get('url'), 'projects': s.get('projects') or [], '_kind': 'standing'})

    out = []
    for e in items:
        start, end = day(e['date']), day(e.get('end') or e['date'])
        county = e.get('county') or 'Statewide'
        statewide = county == 'Statewide'
        for stage, first, last in STAGES:
            if statewide and stage in COUNTY_STAGES: continue
            if stage == 'after':
                if not (end <= today <= end - datetime.timedelta(days=last)): continue
                closes = end - datetime.timedelta(days=last)
            else:
                if not (start - datetime.timedelta(days=first) <= today <= start - datetime.timedelta(days=last)): continue
                closes = start - datetime.timedelta(days=last)
            ep = last_episode(county, e.get('project'))
            sug = {
                'id': f"{e['id']}--{stage}", 'stage': stage, 'event': e['id'], 'kind': e['_kind'],
                'title': e['title'], 'date': e['date'], 'end': e.get('end'), 'start': e.get('start'),
                'county': county, 'project': e.get('project'), 'type': e.get('type'),
                'daysUntil': (start - today).days, 'windowCloses': closes.isoformat(),
                'countyPage': None if statewide else f"{site}/counties/{slug(county)}",
                'countyFeed': None if statewide else f"{site}/feeds/counties/{slug(county)}.ics",
                'lastEpisode': ep,
                'verify': e.get('flag'),
                'needsAgendaCheck': e['_kind'] == 'standing',
                'sources': e.get('sources') or ([{'label': 'Meeting page', 'url': e['url']}] if e.get('url') else []),
            }
            if stage == 'catchup':
                sug['sinceLastEpisode'] = [{'d': x['d'], 't': x['t'], 'src': x['src']} for x in since(county, e.get('project'), ep and ep['d'])]
            if stage == 'after':
                sug['coverage'] = coverage(e, start)
            out.append(sug)

    out.sort(key=lambda s: (s['date'], s['county'], s['stage']))
    if a.text:
        print(f"Content suggestions due {today.isoformat()}: {len(out)}")
        for s in out:
            ep = s['lastEpisode']
            print(f"- [{s['stage']}] {s['date']} {s['county']}: {s['title']} (id {s['id']}, window closes {s['windowCloses']})")
            print(f"    last episode: {ep['d'] + ' ' + ep['title'] if ep else 'none'}")
            if 'sinceLastEpisode' in s: print(f"    since then: {len(s['sinceLastEpisode'])} desk-log items")
            if 'coverage' in s: print(f"    coverage found: {len(s['coverage'])}")
            if s['verify']: print(f"    ⚠ verify: {s['verify']}")
            if s['needsAgendaCheck']: print("    standing meeting: check the posted agenda first")
    else:
        json.dump({'today': today.isoformat(), 'suggestions': out}, sys.stdout, indent=1, ensure_ascii=False)
        print()


if __name__ == '__main__':
    main()
