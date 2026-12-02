"""Build the files the site publishes from data/*.json.

  calendar.ics          subscribable calendar of every dated event (Google/Apple/Outlook)
  feed.json             JSON Feed 1.1 of the desk log (what changed, newest first)
  feed.xml              the same desk log as RSS 2.0, for feed readers that don't take JSON Feed
  rook.xml              RSS 2.0 of Rook's Read (cleared Reads only; text, no audio)
  assets/qr/<county>.svg  QR codes for the printable county sheets (needs `segno`)

Usage: python3 -I tools/build_feeds.py            (run from the repo root after editing data/)
QR codes need the small pure-Python `segno` package: pip install segno
Without it, the QR step is skipped with a warning and everything else still builds.
"""
import json, re, sys, datetime, pathlib
from xml.sax.saxutils import escape

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))  # -I leaves the script's folder off the path
from feedlib import vevent, vcalendar, rss_text, rfc822
DATA = ROOT / 'data'
load = lambda n: json.loads((DATA / f'{n}.json').read_text())
meta, events, desk, projects, lines, standing = load('meta'), load('events'), load('desk'), load('projects'), load('lines'), load('standing')
SITE = meta['site'].rstrip('/')
slug = lambda s: re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')

# ---------------------------------------------------------------- calendar.ics
stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
# Money Desk catalysts with a firm date go on the calendar too (same ids the site uses: cat-<company>-<index>).
companies = load('companies') if (DATA / 'companies.json').exists() else {'companies': []}
catalyst_events = [{'id': f"cat-{c['id']}-{i}", 'title': f"{c['name']}: {x['t']}", 'date': x['d'], 'approx': x.get('approx'),
                    'desc': 'A Money Desk catalyst: an event that could change this company\'s condition or a West Virginia project, for better or worse.',
                    'flag': x.get('verify'), 'sources': [x['src']], 'link': f"/companies/{c['id']}"}
                   for c in companies['companies'] for i, x in enumerate(c.get('catalysts', [])) if len(x.get('d') or '') == 10]
vevents = [vevent(e, stamp, SITE) for e in events + catalyst_events if not (not e.get('date') or e.get('tbd') or e.get('approx'))]
ics = vcalendar('WV AI Hub', "Hearings, meetings, deadlines, and protests in West Virginia's data center and grid fights.", vevents)
(ROOT / 'calendar.ics').write_text(ics, newline='')
print(f'calendar.ics: {len(vevents)} events')

# ---------------------------------------------------------------- feed.json
by = {p['id']: p for p in projects}
items = []
for x in sorted(desk, key=lambda x: x['d'], reverse=True):
    pid = x.get('project')
    items.append({'id': f"{x['d']}-{slug(x['t'])[:48]}", 'url': f"{SITE}/projects/{pid}" if pid in by else SITE + '/',
                  'external_url': x['src'], 'title': x['t'], 'content_text': x['t'] + ' Source: ' + x['src'],
                  'date_published': x['d'] + 'T12:00:00-05:00', 'tags': [pid] if pid else []})
feed = {'version': 'https://jsonfeed.org/version/1.1', 'title': 'WV AI Hub: on the desk', 'home_page_url': SITE + '/', 'feed_url': SITE + '/feed.json',
        'description': "Dated, sourced updates on West Virginia's data center and AI power projects.", 'language': 'en-US', 'items': items}
(ROOT / 'feed.json').write_text(json.dumps(feed, indent=1, ensure_ascii=False) + '\n')
print(f'feed.json: {len(items)} items')

# ---------------------------------------------------------------- RSS 2.0: desk log (feed.xml) and Rook's Read (rook.xml)
def rss(path, title, desc, link, entries):
    (ROOT / path).write_text(rss_text(SITE + '/' + path, title, desc, link, entries))
    print(f'{path}: {len(entries)} items')

rss('feed.xml', 'WV AI Hub: on the desk', "Dated, sourced updates on West Virginia's data center and AI power projects.", SITE + '/',
    [{'title': i['title'], 'link': i['url'], 'guid': i['id'], 'date': rfc822(i['date_published'][:10]), 'desc': i['content_text']} for i in items])

reads_doc = load('reads') if (DATA / 'reads.json').exists() else {'reads': []}
reads = sorted([r for r in reads_doc.get('reads', []) if (r.get('mercer') or {}).get('status') == 'CLEARED'], key=lambda r: r['d'], reverse=True)
DISCLOSE = ('Rook Calloway is an AI persona; each Read is checked by Mercer Lang (also AI) and approved by the editor before it appears. '
            "Analysis and opinion, for education only; not investment advice. Rook and Mercer run on Claude, made by Anthropic, which is Monarch's anchor tenant.")
rss('rook.xml', "Rook's Read · WV AI Hub", "A daily take on the news and the money behind West Virginia's data centers, by Rook Calloway, a MØNTAN1 AI columnist.",
    SITE + '/reads',
    [{'title': r['title'], 'link': f"{SITE}/reads/{r['id']}", 'guid': 'rook-' + r['id'], 'date': rfc822(r['d']),
      'desc': '\n\n'.join(re.sub(r'\s*(\[\d+\])+', '', p) for p in r.get('body', [])) + '\n\n' + DISCLOSE} for r in reads[:30]])

# ---------------------------------------------------------------- QR codes for county sheets
counties = set()
for p in projects: counties.update(p['counties'])
for l in lines: counties.update(l.get('counties', []))
for s in standing: counties.add(s['county'])
for e in events:
    if e.get('county') and e['county'] != 'Statewide': counties.add(e['county'])
try:
    import segno
    qd = ROOT / 'assets' / 'qr'; qd.mkdir(parents=True, exist_ok=True)
    for c in sorted(counties):
        segno.make(f'{SITE}/counties/{slug(c)}', error='m').save(str(qd / f'{slug(c)}.svg'), scale=4, border=2, dark='#000', light='#fff', xmldecl=False, svgns=True)
    print(f'assets/qr: {len(counties)} county QR codes')
except ImportError:
    print('WARNING: segno not installed; skipped QR codes (pip install segno)', file=sys.stderr)

# The sitemap is written by tools/build_pages.py, which knows every page.

