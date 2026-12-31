#!/usr/bin/env python3
"""Write one static HTML file per page so search engines and share previews see real pages.

The site is a single-page app: index.html plus assets/js draws every page from data/*.json.
Search engines ignore what comes after '#', so until PR 3 they saw one page. This script copies
index.html once per page, fills in that page's <title>, description, canonical address, share
preview and structured data, and puts the page's key facts in <main> as plain text. The app then
draws the full page over that text as usual.

Run at deploy (netlify.toml) and in CI. Output is NOT committed (see .gitignore), except
assets/sitemap.xml, which is deterministic (dates come from the data, not the clock).

  projects.html, projects/index.html, projects/<id>.html
  counties.html, counties/index.html, counties/<slug>.html
  companies/<id>.html, reads.html, reads/index.html, reads/<id>.html,
  stories.html, stories/index.html, stories/<id>.html (long reads)
  desk.html, desk/index.html, desk/rook.html, desk/mercer.html
  cases.html, calendar.html, map.html, people.html, news.html, money.html, hubs.html, receipts.html, contact.html, about.html, podcast.html
  404.html                the app shell, marked noindex; Netlify serves it for unknown paths
  assets/sitemap.xml      every page above, with lastmod from the data

Usage: python3 -I tools/build_pages.py [--out DIR]   (default: the repository root)
"""
import datetime, html, json, pathlib, re, sys
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = pathlib.Path(sys.argv[sys.argv.index('--out') + 1]) if '--out' in sys.argv else ROOT
DATA = ROOT / 'data'
SITE = 'https://wvaihub.com'
ET = ZoneInfo('America/New_York')
load = lambda n: json.loads((DATA / f'{n}.json').read_text())
esc = lambda s: html.escape(str(s), quote=True)
slug = lambda s: re.sub(r'^-|-$', '', re.sub(r'[^a-z0-9]+', '-', str(s).lower()))

def clip(s, n):
    s = re.sub(r'\s+', ' ', str(s)).strip()
    if len(s) <= n: return s
    cut = s[:n - 1].rsplit(' ', 1)[0].rstrip(',;:·-')
    return cut + '…'

STATUS = {'construction': 'Under construction', 'paused': 'Construction paused', 'certified': 'State-certified', 'contested': 'Permitted, contested',
          'proposed': 'Proposed', 'rumored': 'Rumored', 'grid': 'Power plant', 'operating': 'Already operating'}

meta = load('meta'); projects = load('projects'); lines = load('lines'); events = load('events'); standing = load('standing')
docket = load('docket'); companies = load('companies').get('companies', [])
reads = sorted([r for r in load('reads').get('reads', []) if (r.get('mercer') or {}).get('status') == 'CLEARED'], key=lambda r: r['d'], reverse=True)
by_id = {p['id']: p for p in projects}
UPDATED = meta.get('updated', '')[:10]
TODAY = UPDATED  # "upcoming" is judged against the data's own date so the output is deterministic

# Counties: the same set the app derives in assets/js/data.js.
counties = {}
def addc(name, kind, val):
    if not name or name == 'Statewide': return
    c = counties.setdefault(name, {'name': name, 'slug': slug(name), 'projects': [], 'lines': [], 'standing': [], 'events': []})
    if val not in c[kind]: c[kind].append(val)
for p in projects:
    for c in p['counties']: addc(c, 'projects', p['id'])
for l in lines:
    for c in l.get('counties') or []: addc(c, 'lines', l.get('name') or l['id'])
for s in standing: addc(s.get('county'), 'standing', s['body'])
for e in events: addc(e.get('county'), 'events', e['id'])

SHELL = (ROOT / 'index.html').read_text()
MAIN_RE = re.compile(r'(<main id="app" tabindex="-1">)(.*?)(</main>)', re.S)
assert MAIN_RE.search(SHELL), 'index.html: <main id="app"> not found'

def set_meta(doc, attr, key, value):
    pat = re.compile(rf'(<meta {attr}="{re.escape(key)}" content=")[^"]*(")')
    assert pat.search(doc), f'index.html: meta {key} not found'
    return pat.sub(lambda m: m.group(1) + esc(value) + m.group(2), doc, count=1)

pages = []  # (path, lastmod) for the sitemap

# Share cards for pages that have their own (assets/scripts/generate_page_cards.py); every other page keeps the site card.
CARDS = {
    '/podcast': ('/assets/og-podcast-v1.png', 'WV AI Hubcast cover art: Rook\'s Read, every weekday, read aloud by an AI columnist. wvaihub.com/podcast'),
    '/projects': ('/assets/og-projects-v1.png', 'Map of West Virginia with the data center, power plant, power line and bitcoin mine projects WV AI Hub tracks. wvaihub.com/projects'),
    '/series': ('/assets/og-series-v1.png', 'The Road So Far, a 21-episode audio series from WV AI Hub on West Virginia\'s data center buildout: the law, the places, the fights and the players. wvaihub.com/series'),
    '/counties': ('/assets/og-counties-v1.png', 'Map of West Virginia\'s 55 counties: what is proposed near you. wvaihub.com/counties'),
}

def page(path, title, desc, body, lastmod=UPDATED, ld=None, crumbs=None, robots=None, files=None, follow=None):
    """path like '/projects/monarch'. files: output files relative to OUT (default: path + '.html')."""
    # The site name goes on the end only when it fits Google's ~60-character title width.
    full_title = title if 'WV AI Hub' in title or len(title) + 12 > 60 else f'{title} | WV AI Hub'
    url = SITE + path
    d = SHELL
    d = re.sub(r'<title>.*?</title>', lambda m: f'<title>{esc(full_title)}</title>', d, count=1, flags=re.S)
    d = set_meta(d, 'name', 'description', desc)
    d = re.sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{esc(url)}">', d, count=1)
    d = set_meta(d, 'property', 'og:url', url)
    d = set_meta(d, 'property', 'og:title', full_title)
    d = set_meta(d, 'property', 'og:description', desc)
    d = set_meta(d, 'name', 'twitter:title', full_title)
    d = set_meta(d, 'name', 'twitter:description', desc)
    if path != '/': d = set_meta(d, 'property', 'og:type', 'article' if ld and ld.get('@type') == 'NewsArticle' else 'website')
    if path in CARDS:
        img, alt = CARDS[path]
        d = set_meta(d, 'property', 'og:image', SITE + img)
        d = set_meta(d, 'property', 'og:image:alt', alt)
        d = set_meta(d, 'name', 'twitter:image', SITE + img)
    if robots: d = set_meta(d, 'name', 'robots', robots)
    if follow:  # (name, 'counties/mason'): this page's own RSS and calendar feeds (tools/build_follow.py)
        d = d.replace('</head>', f'<link rel="alternate" type="application/rss+xml" title="{esc(follow[0])} · WV AI Hub" href="/feeds/{follow[1]}.xml">\n'
                      f'<link rel="alternate" type="text/calendar" title="{esc(follow[0])} calendar" href="/feeds/{follow[1]}.ics">\n</head>', 1)
    graph = []
    if crumbs:
        graph.append({'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': SITE + u} for i, (n, u) in enumerate(crumbs)]})
    if ld: graph.append(ld)
    if graph:
        block = json.dumps({'@context': 'https://schema.org', '@graph': graph}, ensure_ascii=False, indent=1).replace('</', '<\\/')
        d = d.replace('</head>', f'<script type="application/ld+json">\n{block}\n</script>\n</head>', 1)
    d = MAIN_RE.sub(lambda m: m.group(1) + '\n  <div class="wrap loading prerender">\n' + body + '\n  </div>\n' + m.group(3), d, count=1)
    for f in files if files is not None else [path.strip('/') + '.html']:
        out = OUT / f
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(d)
    if not robots: pages.append((path, lastmod or UPDATED))
    return full_title, desc

def ul(items): return '<ul>' + ''.join(f'<li>{x}</li>' for x in items) + '</ul>' if items else ''
def a(href, text): return f'<a href="{esc(href)}">{esc(text)}</a>'
def srcs(lst): return ul([f'<a href="{esc(s["url"])}" rel="nofollow noopener">{esc(s["label"])}</a>' for s in lst or [] if s.get('url')])

def iso(e, end=False):
    d = (e.get('end') or e['date']) if end else e['date']
    t = e.get('endt') if end else e.get('start')
    if not t: return d
    y, m, dd = map(int, d.split('-')); hh, mm = map(int, t.split(':'))
    return datetime.datetime(y, m, dd, hh, mm, tzinfo=ET).isoformat()

def event_ld(e):
    x = {'@type': 'Event', 'name': e['title'], 'startDate': iso(e), 'eventStatus': 'https://schema.org/EventScheduled',
         'url': f"{SITE}/calendar?e={e['id']}"}
    if e.get('endt') or e.get('end'): x['endDate'] = iso(e, end=True)
    if e.get('desc'): x['description'] = clip(e['desc'], 300)
    place = ', '.join(v for v in [e.get('venue'), e.get('address')] if v)
    if place:
        x['eventAttendanceMode'] = 'https://schema.org/OfflineEventAttendanceMode'
        x['location'] = {'@type': 'Place', 'name': e.get('venue') or place, 'address': place}
    elif e.get('virtual'):
        x['eventAttendanceMode'] = 'https://schema.org/OnlineEventAttendanceMode'
        x['location'] = {'@type': 'VirtualLocation', 'url': SITE + '/calendar'}
    else:
        return None  # Google requires a location; dates without one stay off the structured data
    if e.get('host'): x['organizer'] = {'@type': 'Organization', 'name': e['host']}
    return x

upcoming = [e for e in events if e.get('date') and not e.get('tbd') and not e.get('approx') and (e.get('end') or e['date']) >= TODAY]
PUB = {'@type': 'Organization', '@id': SITE + '/#publisher', 'name': 'MØNTAN1'}

# ---------------------------------------------------------------- home + 404
home_desc = "West Virginia citizen journalism. The tech and power buildout in the Mountain State - with receipts. Data centers, power plants and lines, PSC and court dockets, public meetings."
page('/', 'West Virginia AI Hub: data centers and hearings, mapped', clip(home_desc, 155),
     '<h1>West Virginia\'s AI Hub</h1>\n<p>The tech and power buildout in the Mountain State - with receipts.</p>\n'
     + ul([a(f'/projects/{p["id"]}', p['name']) + f' ({esc(p["place"])}): {esc(STATUS.get(p["status"], p["status"]))}' for p in projects]),
     files=[])  # index.html itself stays hand-written; listed here for the sitemap only
page('/404', 'Page not found', 'That address isn\'t on WV AI Hub. Start from the map, the projects or the calendar.',
     '<h1>Page not found</h1><p>Try the <a href="/">home page</a>, <a href="/projects">projects</a> or <a href="/calendar">calendar</a>.</p>',
     robots='noindex, follow', files=['404.html'])

# ---------------------------------------------------------------- projects
for p in projects:
    st = STATUS.get(p['status'], p['status'])
    latest = (p.get('latest') or {}).get('t', '')
    desc = clip(f"{p['name']} in {p['place'].replace(' · ', ', ')}: {st.lower()}. {latest}", 155)
    body = (f'<p class="crumb"><a href="/projects">Projects</a></p>\n<h1>{esc(p["name"])}</h1>\n'
            f'<p>{esc(p["place"])} · {esc(st)}</p>\n'
            + (f'<p><b>Developer:</b> {esc(p["developer"])}</p>\n' if p.get('developer') else '')
            + (f'<p><b>Latest ({esc(p["latest"]["d"])}):</b> {esc(latest)}</p>\n' if latest else '')
            + ul([f'<b>{esc(f["k"])}:</b> {esc(f["v"])}' for f in p.get('facts', [])])
            + '<h2>Timeline</h2>' + ul([(f'{esc(t["d"])}: ' if t.get('d') else 'Next: ') + esc(t['t']) for t in p.get('timeline', [])])
            + '<h2>Sources</h2>' + srcs(p.get('sources')))
    ld = {'@type': 'WebPage', 'name': p['name'], 'description': desc, 'dateModified': p.get('checked') or UPDATED,
          'about': {'@type': 'Place', 'name': p['name'], 'address': {'@type': 'PostalAddress', 'addressRegion': 'WV',
                    'addressLocality': p['place'].split('·')[-1].strip()},
                    **({'geo': {'@type': 'GeoCoordinates', 'latitude': p['lat'], 'longitude': p['lng']}} if p.get('lat') else {})}}
    page(f'/projects/{p["id"]}', f'{p["name"]} ({p["counties"][0]} County)' if p.get('counties') else p['name'], desc, body,
         p.get('checked'), ld, [('Home', '/'), ('Projects', '/projects'), (p['name'], f'/projects/{p["id"]}')],
         follow=(p['name'], f'projects/{p["id"]}'))

proj_body = '<h1>Projects</h1>\n' + ul([a(f'/projects/{p["id"]}', p['name']) + f': {esc(p["place"])}, {esc(STATUS.get(p["status"], ""))}' for p in projects])
page('/projects', 'Data center and power projects in West Virginia',
     clip("Every data center, power plant and AI project tracked in West Virginia, with status, county, developer and the latest filing.", 155),
     proj_body, max(p.get('checked') or '' for p in projects), crumbs=[('Home', '/'), ('Projects', '/projects')],
     files=['projects.html', 'projects/index.html'])

# ---------------------------------------------------------------- counties
for c in sorted(counties.values(), key=lambda c: c['name']):
    ps = [by_id[i] for i in c['projects']]
    ev = [e for e in upcoming if e.get('county') == c['name']]
    what = ', '.join(p['short'] for p in ps) or ', '.join(c['lines']) or 'public meetings'
    desc = clip(f"{c['name']} County, WV: {what}. Projects, power lines, upcoming hearings and when the county commission meets.", 155)
    body = (f'<p class="crumb"><a href="/counties">Counties</a></p>\n<h1>{esc(c["name"])} County</h1>\n'
            + ('<h2>Projects</h2>' + ul([a(f'/projects/{p["id"]}', p['name']) + f': {esc(STATUS.get(p["status"], ""))}' for p in ps]) if ps else '')
            + ('<h2>Power lines</h2>' + ul([esc(l) for l in c['lines']]) if c['lines'] else '')
            + ('<h2>Coming up</h2>' + ul([f'{esc(e["date"])}: {esc(e["title"])}' for e in ev]) if ev else '')
            + ('<h2>Standing public meetings</h2>' + ul([esc(s) for s in c['standing']]) if c['standing'] else ''))
    lm = max([p.get('checked') or '' for p in ps] + [UPDATED if ev else ''])
    page(f'/counties/{c["slug"]}', f'{c["name"]} County: data centers and hearings', desc, body, lm or UPDATED,
         {'@type': 'WebPage', 'name': f'{c["name"]} County', 'about': {'@type': 'AdministrativeArea', 'name': f'{c["name"]} County, West Virginia'}},
         [('Home', '/'), ('Counties', '/counties'), (f'{c["name"]} County', f'/counties/{c["slug"]}')],
         follow=(f'{c["name"]} County', f'counties/{c["slug"]}'))
page('/counties', 'County sheets: what is proposed near you',
     clip(f"{len(counties)} West Virginia counties with a data center, power plant or power line: what's proposed, who decides and when the public can speak.", 155),
     '<h1>Counties</h1>\n' + ul([a(f'/counties/{c["slug"]}', c['name'] + ' County') for c in sorted(counties.values(), key=lambda c: c['name'])]),
     crumbs=[('Home', '/'), ('Counties', '/counties')], files=['counties.html', 'counties/index.html'])

# ---------------------------------------------------------------- companies (the Money desk)
for c in companies:
    tie = c.get('tie', '')
    desc = f"{c['name']}{' (' + c['ticker'] + ')' if c.get('ticker') else ''}: {tie}"
    if len(desc) < 70: desc += ' Its filings and West Virginia project ties, with sources.'
    desc = clip(desc, 155)
    body = (f'<p class="crumb"><a href="/money">The money</a></p>\n<h1>{esc(c["name"])}</h1>\n<p>{esc(tie)}</p>\n'
            + ul([f'<b>{esc(f["k"])}:</b> {esc(f["v"])}' for f in c.get('facts', [])])
            + ('<h2>West Virginia projects</h2>' + ul([a(f'/projects/{i}', by_id[i]['name']) for i in c.get('projects', []) if i in by_id]) if c.get('projects') else '')
            + '<h2>Sources</h2>' + srcs(c.get('sources')))
    page(f'/companies/{c["id"]}', f'{c["name"]} in West Virginia', desc, body, c.get('checked'),
         {'@type': 'WebPage', 'name': c['name'], 'about': {'@type': 'Organization', 'name': c['name'], **({'tickerSymbol': c['ticker']} if c.get('ticker') else {})}},
         [('Home', '/'), ('The money', '/money'), (c['name'], f'/companies/{c["id"]}')])

# ---------------------------------------------------------------- Rook's Reads
ROOK = {'@type': 'Person', 'name': 'Rook Calloway', 'url': SITE + '/desk/rook',
        'description': 'An AI persona (MØNTAN1 AI columnist). Each Read is checked by Mercer Lang, also an AI persona, and approved by the editor.'}
strip_refs = lambda t: re.sub(r'\s*(\[\d+\])+', '', t)
for r in reads:
    paras = [strip_refs(x) for x in r.get('body', [])]
    desc = clip(paras[0] if paras else r['title'], 155)
    body = (f'<p class="crumb"><a href="/reads">Rook\'s Read</a></p>\n<h1>{esc(r["title"])}</h1>\n'
            f'<p>By Rook Calloway, MØNTAN1 AI columnist · {esc(r["d"])}. Rook is an AI persona; this Read was checked by Mercer Lang and approved by the editor. Analysis and opinion, not investment advice.</p>\n'
            + ''.join(f'<p>{esc(x)}</p>\n' for x in paras) + '<h2>Sources</h2>' + srcs(r.get('sources')))
    ld = {'@type': 'NewsArticle', 'headline': clip(r['title'], 110), 'datePublished': r['d'], 'dateModified': (r.get('mercer') or {}).get('d') or r['d'],
          'author': ROOK, 'publisher': PUB, 'image': SITE + '/assets/og-image-v2.png', 'mainEntityOfPage': f'{SITE}/reads/{r["id"]}',
          'description': desc, 'isAccessibleForFree': True}
    page(f'/reads/{r["id"]}', r['title'], desc, body, r['d'], ld,
         [('Home', '/'), ("Rook's Read", '/reads'), (r['title'], f'/reads/{r["id"]}')])
page('/reads', "Rook's Read: a daily take on WV's data center money",
     "A daily read on the news and the money behind West Virginia's data centers, by Rook Calloway, an AI columnist, checked by Mercer Lang.",
     "<h1>Rook's Read</h1>\n" + ul([a(f'/reads/{r["id"]}', r['title']) + f' ({esc(r["d"])})' for r in reads]),
     reads[0]['d'] if reads else UPDATED, crumbs=[('Home', '/'), ("Rook's Read", '/reads')], files=['reads.html', 'reads/index.html'])

# ---------------------------------------------------------------- long reads (articles.json, kind "longform")
longreads = sorted([x for x in (json.loads((DATA / 'articles.json').read_text()) if (DATA / 'articles.json').exists() else [])
                    if x.get('kind') == 'longform' and x.get('checked')], key=lambda x: x['d'], reverse=True)
for x in longreads:
    paras = [strip_refs(t) for t in x.get('body', [])]
    desc = clip(x.get('dek') or next((t for t in paras if not t.startswith('## ')), x['title']), 155)
    body = (f'<p class="crumb"><a href="/news">News</a></p>\n<h1>{esc(x["title"])}</h1>\n'
            + (f'<p><b>{esc(x["dek"])}</b></p>\n' if x.get('dek') else '')
            + f'<p>WV AI Hub · {esc(x["d"])}. Drafted with AI tools, checked against the sources below and approved by the editor.</p>\n'
            + ''.join(f'<h2>{esc(t[3:])}</h2>\n' if t.startswith('## ') else f'<p>{esc(t)}</p>\n' for t in paras)
            + '<h2>Sources</h2>' + srcs(x.get('sources')))
    ld = {'@type': 'NewsArticle', 'headline': clip(x['title'], 110), 'datePublished': x['d'], 'dateModified': x.get('checked') or x['d'],
          'author': {'@type': 'Organization', 'name': 'WV AI Hub', 'url': SITE}, 'publisher': PUB, 'image': SITE + '/assets/og-image-v2.png',
          'mainEntityOfPage': f'{SITE}/stories/{x["id"]}', 'description': desc, 'isAccessibleForFree': True}
    page(f'/stories/{x["id"]}', x['title'], desc, body, x.get('checked') or x['d'], ld,
         [('Home', '/'), ('News', '/news'), (x['title'], f'/stories/{x["id"]}')])
if longreads:
    page('/stories', 'Long reads: claims set next to the record', 'Longer WV AI Hub pieces: a claim or a fight set next to the public record, with every source linked.',
         '<h1>Long reads</h1>\n' + ul([a(f'/stories/{x["id"]}', x['title']) + f' ({esc(x["d"])})' for x in longreads]),
         longreads[0]['d'], crumbs=[('Home', '/'), ('Long reads', '/stories')], files=['stories.html', 'stories/index.html'])

# ---------------------------------------------------------------- the desk
page('/desk', 'Who makes WV AI Hub', 'The people and AI personas behind WV AI Hub: the editor, Rook Calloway (AI columnist) and Mercer Lang (AI auditor), and how a Read is checked.',
     '<h1>The desk</h1><p>' + a('/desk/rook', 'Rook Calloway') + ' writes; ' + a('/desk/mercer', 'Mercer Lang') + ' checks; the editor approves.</p>',
     crumbs=[('Home', '/'), ('The desk', '/desk')], files=['desk.html', 'desk/index.html'])
page('/desk/rook', 'Rook Calloway, AI columnist', "Rook Calloway is the AI persona who writes Rook's Read for WV AI Hub. How he writes, what he won't do, and his latest Reads.",
     "<h1>Rook Calloway</h1><p>An AI persona and MØNTAN1 AI columnist. He writes Rook's Read; Mercer Lang checks every Read before the editor approves it.</p>",
     crumbs=[('Home', '/'), ('The desk', '/desk'), ('Rook Calloway', '/desk/rook')])
page('/desk/mercer', 'Mercer Lang, AI auditor', "Mercer Lang is the AI persona who audits every Rook's Read for WV AI Hub before the editor sees it: sources, numbers, tone and disclosures.",
     '<h1>Mercer Lang</h1><p>An AI persona who checks every Read: sources, numbers, tone and disclosures.</p>',
     crumbs=[('Home', '/'), ('The desk', '/desk'), ('Mercer Lang', '/desk/mercer')])

# ---------------------------------------------------------------- section pages
# Case summaries may hold <strong> around names; search engines get plain text, not the escaped tags.
plain = lambda s: html.unescape(re.sub(r'<[^>]+>', '', str(s)))
n_open = sum(1 for k in docket if k.get('stage') != 'closed')
try: CASE_UPDATED = json.loads((DATA / 'changes.json').read_text()).get('docket', {})  # tools/changes.py, at deploy
except (OSError, ValueError): CASE_UPDATED = {}
def long_date(d): return datetime.date.fromisoformat(d).strftime('%b %-d, %Y')
def case_dates(k):
    bits = [f'Updated {long_date(CASE_UPDATED[k["id"]])}' if CASE_UPDATED.get(k['id']) else '',
            f'Checked {long_date(k["checked"])}' if k.get('checked') else '']
    bits = [b for b in bits if b]
    return f' <small>({esc(" · ".join(bits))})</small>' if bits else ''
ev_ld = [x for x in (event_ld(e) for e in upcoming[:40]) if x]
SECTIONS = [
    ('/cases', 'WV data center cases: PSC, courts, permits',
     f"{n_open} open cases on West Virginia data centers and power projects: PSC dockets, court appeals and permits, each with its next step and date.",
     '<h1>Cases</h1>' + ul([f'<b>{esc(k["title"])}</b> ({esc(k.get("case") or k.get("body", ""))}): {esc(plain(k.get("summary", "")))}{case_dates(k)}' for k in docket]), None),
    ('/calendar', 'WV data center hearings and public meetings',
     "Every public hearing, comment deadline and county meeting on West Virginia's data centers, power plants and power lines. Subscribe or pick dates.",
     '<h1>Calendar</h1>' + ul([f'{esc(e["date"])}: {esc(e["title"])}' + (f' ({esc(e["county"])})' if e.get('county') else '') for e in upcoming]),
     {'@type': 'ItemList', 'name': 'Upcoming public dates', 'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'item': x} for i, x in enumerate(ev_ld)]} if ev_ld else None),
    ('/map', 'Map of West Virginia data centers and power lines',
     "A map of every data center, power plant and high-voltage line proposed or under way in West Virginia, by status and county.", '<h1>Map</h1>', None),
    ('/people', 'Who is behind WV data center projects',
     "Who's connected to West Virginia's data center projects: developers, utilities, officials and investors, each link backed by a source.", '<h1>People</h1>', None),
    ('/news', 'West Virginia data center and power news',
     "One feed of the reporting on West Virginia's data centers, power plants and power lines from state and national outlets, mixed with our desk log, Rook's Reads and hub stories.",
     "<h1>News &amp; Reads</h1>\n<h2>Rook's Read</h2>\n" + ul([a(f'/reads/{r["id"]}', r['title']) + f' ({esc(r["d"])})' for r in reads[:3]]), None),
    ('/money', 'The money behind West Virginia data centers',
     "The public companies, investors and filings behind West Virginia's data center projects: SEC filings, financial health and what could change next.",
     '<h1>The money</h1>' + ul([a(f'/companies/{c["id"]}', c['name']) for c in companies]), None),
    ('/hubs', 'AI hubs in West Virginia',
     "AI in West Virginia beyond data centers: schools, health care, state government, jobs and research, each with a source.", '<h1>AI hubs in West Virginia</h1>', None),
    ('/receipts', 'How we check: sources and method',
     "How WV AI Hub checks what it publishes: a source on every claim, what the warning marks mean, how corrections work and who reviews what.", '<h1>How we check</h1>', None),
    ('/contact', 'Contact and corrections', "Send a tip, a correction or a question to WV AI Hub. Corrections are logged with the date and what changed.", '<h1>Contact</h1>', None),
]
for path, title, desc, body, ld in SECTIONS:
    name = re.sub(r'<[^>]+>', '', body.split('</h1>')[0]).replace('&amp;', '&')
    page(path, title, clip(desc, 155), body, UPDATED, ld, [('Home', '/'), (name, path)])

# ---------------------------------------------------------------- about
# The text lives once, in assets/js/views/about.js (ABOUT_HTML); the static page reuses it word for word.
about_src = (ROOT / 'assets' / 'js' / 'views' / 'about.js').read_text()
ABOUT_HTML = re.search(r'export const ABOUT_HTML = `(.*?)`;', about_src, re.S).group(1)
assert '${' not in ABOUT_HTML, 'ABOUT_HTML must be a plain string'
page('/about', 'About WV AI Hub: who runs it and where I stand',
     "Who runs WV AI Hub, why it exists, the editor's stake (AI work, MARL land, Anthropic and Monarch) and the house rules every page follows.",
     ABOUT_HTML, UPDATED,
     {'@type': 'AboutPage', 'name': 'About WV AI Hub', 'url': SITE + '/about',
      'author': {'@type': 'Person', 'name': 'Rick Thomas', 'jobTitle': 'Editor', 'url': SITE + '/about'},
      'publisher': {'@type': 'Organization', 'name': 'WV AI Hub', 'url': SITE + '/'}},
     [('Home', '/'), ('About', '/about')])

# Podcast directory links (same order as assets/js/listen.js DIRS); a link shows only once it is filled in.
# Used on /podcast and on the series pages (series episodes go out on the same feed).
POD_LINKS = meta.get('podcast', {}).get('links', {})
POD_DIRS = [('apple', 'Apple Podcasts'), ('spotify', 'Spotify'), ('amazon', 'Amazon Music'), ('pocketcasts', 'Pocket Casts'),
            ('youtube', 'YouTube Music'), ('fountain', 'Fountain'), ('overcast', 'Overcast'), ('podcastindex', 'Podcast Index')]
POD_LISTEN = (f'<p>Listen on {", ".join(a(POD_LINKS[k], label) for k, label in POD_DIRS if POD_LINKS.get(k))}.</p>\n'
              if any(POD_LINKS.get(k) for k, _ in POD_DIRS) else '')

# ---------------------------------------------------------------- series (The Road So Far)
# Longer numbered episodes (data/series.json). Only episodes the editor approved get a page.
SER = load('series') if (DATA / 'series.json').exists() else {}
SER_NAME = (SER.get('series') or {}).get('title', 'The Road So Far')
ser_eps = sorted([e for e in SER.get('episodes', []) if e.get('approved')], key=lambda e: e['n'])
unmark = lambda t: re.sub(r'\*', '', strip_refs(t))
for e in ser_eps:
    full = f"{SER_NAME} No. {e['n']:02d}: {e['title']}"
    body = f'<p class="crumb"><a href="/series">{esc(SER_NAME)}</a></p>\n<h1>{esc(full)}</h1>\n<p>By Rook Calloway, an AI persona with a synthetic voice · {esc(e["d"])}. Approved by the editor before release.</p>\n<p>{esc(e.get("summary", ""))}</p>\n' + (POD_LISTEN if e.get('audio') else '')
    if e.get('note'):
        n = e['note']
        body += f'<p><b>Note, {esc(n["d"])}:</b> {esc(n["text"])}' + (f' {a(n["url"], n.get("label", "Source"))}' if n.get('url') else '') + '</p>\n'
    for b in e.get('blocks', []):
        body += f'<h2>{esc(b["h"])}</h2>\n'
        body += ''.join(f'<li>{esc(unmark(x[2:]))}</li>\n' if x.startswith('- ') else f'<p>{esc(unmark(x))}</p>\n' for x in b.get('body', []))
    body += '<h2>Sources</h2>' + srcs(e.get('sources'))
    desc = clip(e.get('summary') or e['title'], 155)
    ld = {'@type': 'NewsArticle', 'headline': clip(full, 110), 'datePublished': e['d'], 'dateModified': e['d'],
          'author': ROOK, 'publisher': PUB, 'image': SITE + '/assets/og-image-v2.png', 'mainEntityOfPage': f'{SITE}/series/{e["id"]}',
          'description': desc, 'isAccessibleForFree': True}
    page(f'/series/{e["id"]}', full, desc, body, e['d'], ld, [('Home', '/'), (SER_NAME, '/series'), (e['title'], f'/series/{e["id"]}')])
if ser_eps:
    page('/series', f"{SER_NAME}: West Virginia's data center story from the start",
         clip((SER.get('series') or {}).get('blurb', ''), 155),
         f'<h1>{esc(SER_NAME)}</h1>\n' + POD_LISTEN + ul([a(f'/series/{e["id"]}', f"No. {e['n']:02d}: {e['title']}") + f' ({esc(e["d"])})' for e in ser_eps]),
         ser_eps[-1]['d'], crumbs=[('Home', '/'), (SER_NAME, '/series')], files=['series.html', 'series/index.html'])

# ---------------------------------------------------------------- podcast
# The WV AI Hubcast page: how to follow the show and the episodes in the feed (the same rule as tools/build_feeds.py).
POD = meta.get('podcast', {})
pod_eps = [r for r in reads if r.get('audio') and r['d'] >= POD.get('first_episode', '')]
page('/podcast', 'WV AI Hubcast: the West Virginia data center podcast',
     clip("Rook's Read every weekday as a podcast: West Virginia's data center, AI, and power buildout in about six minutes, with sources. Hosted by an AI persona with a synthetic voice.", 155),
     '<h1>WV AI Hubcast</h1>\n<p>West Virginia\'s data center, AI, and power buildout, read aloud with receipts, every weekday. '
     'Rook Calloway is an AI persona with a synthetic voice (ElevenLabs). Each Read is written and checked by AI personas and approved by a human editor before release.</p>\n'
     + POD_LISTEN
     + f'<p>Feed address for any podcast app: {a(SITE + "/podcast.xml", SITE + "/podcast.xml")}</p>\n<h2>Episodes</h2>\n'
     + ul([a(f'/series/{e["id"]}', f"{SER_NAME} No. {e['n']:02d}: {e['title']}") + f' ({esc(e["d"])})' for e in reversed(ser_eps) if e.get('audio')]
          + [a(f'/reads/{r["id"]}', r['title']) + f' ({esc(r["d"])})' for r in pod_eps]),
     pod_eps[0]['d'] if pod_eps else UPDATED,
     {'@type': 'PodcastSeries', 'name': 'WV AI Hubcast', 'url': SITE + '/podcast', 'webFeed': SITE + '/podcast.xml',
      'image': SITE + '/assets/podcast-cover-v3.jpg', 'inLanguage': 'en-US',
      'description': "West Virginia's data center, AI, and power buildout, read aloud with receipts. Hosted by Rook Calloway, an AI persona with a synthetic voice.",
      'publisher': {'@type': 'Organization', 'name': 'WV AI Hub', 'url': SITE + '/'},
      'sameAs': [POD_LINKS[k] for k, _ in POD_DIRS if POD_LINKS.get(k)]},
     [('Home', '/'), ('Podcast', '/podcast')])

# ---------------------------------------------------------------- legislative session play-by-play
# One page per data/session-<year>.json (written by the session desk task, docs/session-mode-2027.md).
for sf in sorted(DATA.glob('session-*.json')):
    ss = json.loads(sf.read_text()); yr = sf.stem.split('-', 1)[1]
    sbills = ss.get('bills', []); slog = sorted(ss.get('log', []), key=lambda x: x['at'], reverse=True)
    bnum = {b['id']: b['num'] for b in sbills}
    sdesc = clip(f"West Virginia's {yr} legislative session, play by play: every move on bills about data centers, HB 2014, local control and power rules, with vote tallies and sources.", 155)
    sbody = (f'<h1>Legislature {esc(yr)}: session play-by-play</h1>\n'
             f'<p>{esc(ss["session"])}: {esc(ss["opens"])} to {esc(ss["sine_die"])}.</p>\n'
             + ('<h2>Bills tracked</h2>' + ul([f'<b>{esc(b["num"])}</b>: {esc(b["title"])}' for b in sbills]) if sbills else '<p>No bills tracked yet.</p>')
             + ('<h2>Latest</h2>' + ul([f'{esc(x["at"][:10])}: ' + (f'{esc(bnum[x["bill"]])}: ' if x.get('bill') in bnum else '') + esc(x['t'])
                                         + f' <a href="{esc(x["src"])}" rel="nofollow noopener">source</a>' for x in slog[:40]]) if slog else ''))
    lm = slog[0]['at'][:10] if slog else UPDATED
    full, _ = page(f'/session/{yr}', f'Legislature {yr}: session play-by-play', sdesc, sbody, lm,
                   {'@type': 'WebPage', 'name': f'West Virginia Legislature {yr} session play-by-play', 'dateModified': lm},
                   [('Home', '/'), (f'Legislature {yr}', f'/session/{yr}')])
    sp = OUT / 'session' / f'{yr}.html'  # this page's own RSS feed (tools/build_follow.py writes it)
    sp.write_text(sp.read_text().replace('</head>', f'<link rel="alternate" type="application/rss+xml" title="Legislature {esc(yr)} play-by-play · WV AI Hub" href="/feeds/session/{esc(yr)}.xml">\n</head>', 1))

# ---------------------------------------------------------------- sitemap
sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
for path, lm in pages:
    sm.append(f'  <url><loc>{esc(SITE + path)}</loc><lastmod>{esc(lm[:10])}</lastmod></url>')
sm.append('</urlset>')
(OUT / 'assets').mkdir(parents=True, exist_ok=True)
(OUT / 'assets' / 'sitemap.xml').write_text('\n'.join(sm) + '\n')
print(f'build_pages: {len(pages)} pages + 404.html; assets/sitemap.xml written')
