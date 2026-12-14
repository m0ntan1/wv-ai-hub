"""Build the files the site publishes from data/*.json.

  calendar.ics          subscribable calendar of every dated event (Google/Apple/Outlook)
  feed.json             JSON Feed 1.1 of the desk log (what changed, newest first)
  feed.xml              the same desk log as RSS 2.0, for feed readers that don't take JSON Feed
  rook.xml              RSS 2.0 of Rook's Read (cleared Reads only; text, no audio)
  podcast.xml           the WV AI Hubcast podcast feed (Apple/Spotify/YouTube tags; cleared Reads that have audio)
  assets/qr/<county>.svg  QR codes for the printable county sheets (needs `segno`)

Usage: python3 -I tools/build_feeds.py            (run from the repo root after editing data/)
QR codes need the small pure-Python `segno` package: pip install segno
Without it, the QR step is skipped with a warning and everything else still builds.
"""
import json, re, sys, datetime, pathlib
from xml.sax.saxutils import escape

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))  # -I leaves the script's folder off the path
import uuid
from feedlib import vevent, vcalendar, rss_text, rfc822, podcast_text, pod_date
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

# The editor's stake in MARL. Editor's call, 2026-12-09: say it once per piece, not on every MARL mention. For the show it
# lives in the show notes of EVERY episode (and the show description), not in the spoken audio. The text feed carries it too.
STAKE_NOTE = ("Editor's disclosure: Rick Thomas, the human editor of WV AI Hub, owns land on the proposed MARL power line route "
              'and has filed a protest in that case at the West Virginia Public Service Commission. More: ' + SITE + '/about#stake')
reads_doc = load('reads') if (DATA / 'reads.json').exists() else {'reads': []}
reads = sorted([r for r in reads_doc.get('reads', []) if (r.get('mercer') or {}).get('status') == 'CLEARED'], key=lambda r: r['d'], reverse=True)
DISCLOSE = ('Rook Calloway is an AI persona; each Read is checked by Mercer Lang (also AI) and approved by the editor before it appears. '
            "Analysis and opinion, for education only; not investment advice. Rook and Mercer run on Claude, made by Anthropic, which is Monarch's anchor tenant.")
rss('rook.xml', "Rook's Read · WV AI Hub", "A daily take on the news and the money behind West Virginia's data centers, by Rook Calloway, a MØNTAN1 AI columnist.",
    SITE + '/reads',
    [{'title': r['title'], 'link': f"{SITE}/reads/{r['id']}", 'guid': 'rook-' + r['id'], 'date': rfc822(r['d']),
      'desc': '\n\n'.join(re.sub(r'\s*(\[\d+\])+', '', p) for p in r.get('body', [])) + '\n\n' + DISCLOSE + '\n\n' + STAKE_NOTE} for r in reads[:30]])

# ---------------------------------------------------------------- podcast.xml: WV AI Hubcast
# One show for all audio. Apple guideline 1.11 wants AI use "prominently" disclosed in the audio AND the metadata of every
# episode and the show. The audio says it in the first sentence and the cover art prints it. In the descriptions it is the
# closing paragraph, labeled "AI disclosure:", so the opening lines apps show in search and lists describe the episode
# (editor's call, 2026-12-09). If Apple ever asks for more prominence, move AI_NOTE back to the top here.
# Episodes: cleared Reads whose MP3 is in the repo. Byte length comes from the file; duration from the voice receipt.
POD = meta.get('podcast', {})
SPOKEN = ('Rook Calloway is an AI persona with a synthetic voice (ElevenLabs). Each Read is written and checked by AI personas '
          '(Rook drafts, Mercer Lang audits) and approved by a human editor before release.')
AI_NOTE = ('AI disclosure: ' + SPOKEN + ' Analysis and opinion, for education only; not investment advice. '
           "Rook and Mercer run on Claude, made by Anthropic, which is Monarch's anchor tenant.")
episodes = []


def place_of(r):
    """Where an episode is: the Read's optional "place" text (e.g. "Buffalo, Putnam County"), else the first county in its
    "counties" list (the lead story's county goes first), else statewide."""
    place = r.get('place') or (f"{r['counties'][0]} County" if r.get('counties') else '')
    return f'In {place}, WV' if place else 'Across West Virginia'


def brief(r, limit=320):
    """A short description: the Read's optional "summary", else its opening sentences (cleared text, not reworded)."""
    if r.get('summary'): return r['summary']
    p = re.sub(r'\s*(\[\d+\])+', '', (r.get('body') or [''])[0])
    out = ''
    for sent in re.findall(r'.+?(?:[.!?](?=\s|$)|$)', p):
        if out and len(out) + len(sent) > limit: break
        out += sent
        if len(out) >= 140: break
    return out.strip()


PROJ = {p['id']: p for p in projects}
CO_NAMES = {c['id']: c['name'] for c in (load('companies').get('companies', []) if (DATA / 'companies.json').exists() else [])}
cslug = lambda s: re.sub(r'^-|-$', '', re.sub(r'[^a-z0-9]+', '-', s.lower()))


def show_notes(r, page=None, lead=None, ai_note=None):
    """Show notes for one Read, as (plain text, HTML). Layout (editor's call, 2026-12-09):
    place and TITLE, a brief description, the page with the full text and sources, then links to the projects,
    county sheets and companies in the episode, the sources credited, a short guide to what you can do and track on the site, then the
    editor's MARL disclosure (every episode; it is not spoken in the audio) and the AI disclosure last."""
    page = page or f"{SITE}/reads/{r['id']}"
    lead = lead or f"{place_of(r)}: {r['title'].upper()}"
    groups = [
        ('Projects in this episode', [(PROJ[x].get('name') or x, f'{SITE}/projects/{x}') for x in r.get('projects', []) if x in PROJ]),
        ('County sheets (one printable page each)', [(f'{c} County', f'{SITE}/counties/{cslug(c)}') for c in r.get('counties', [])]),
        ('Who is behind it (companies and filings)', [(CO_NAMES[x], f'{SITE}/companies/{x}') for x in r.get('companies', []) if x in CO_NAMES]),
        ('Sources credited', [(x['label'], x['url']) for x in r.get('sources', []) if x.get('url')]),
        # A short guide to the site: what a listener can do and track there. Same on every episode.
        ('What you can do at WV AI Hub (free, no account)', [
            ('Track a project: timeline, permits, court cases and sources', SITE + '/projects'),
            ("Print your county's one-page sheet: meetings, dates, what to watch", SITE + '/counties'),
            ('See what is coming: hearings and meetings, and add them to your calendar', SITE + '/calendar'),
            ('Follow the cases at the PSC, DEP and the courts', SITE + '/cases'),
            ('Follow the money: the companies and their SEC filings', SITE + '/money'),
            ('See how we check, and the corrections log', SITE + '/receipts'),
            ('Send a tip or a correction', SITE + '/contact'),
            ('Follow the show in your podcast app', SITE + '/podcast')]),
    ]
    groups = [(h, items) for h, items in groups if items]
    text = [f'{lead}. {brief(r)}', f'Full text and sources: {page}']
    text += [h + ':\n' + '\n'.join(f'- {n}: {u}' for n, u in items) for h, items in groups]
    text += [STAKE_NOTE, ai_note or AI_NOTE]
    esc = lambda x: x.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')
    html = [f'<p><strong>{esc(lead)}.</strong> {esc(brief(r))}</p>', f'<p><a href="{page}">Full text and sources</a></p>']
    html += [f'<p>{esc(h)}:</p><ul>' + ''.join(f'<li><a href="{esc(u)}">{esc(n)}</a></li>' for n, u in items) + '</ul>' for h, items in groups]
    html += [f'<p>{esc(STAKE_NOTE)}</p>', f'<p>{esc(ai_note or AI_NOTE)}</p>']
    return '\n\n'.join(text), '\n'.join(html)


def transcript(mp3_rel, title, day_link):
    """Write a plain-text transcript beside the MP3 from its spoken script (the text the voice read) and return its URL.
    Not committed (.gitignore); rebuilt at deploy. Everything after a '---' line in a script is notes, not spoken."""
    script = ROOT / mp3_rel.replace('.mp3', '.script.md')
    if not script.is_file(): return None
    txt = re.split(r'^---\s*$', script.read_text(), maxsplit=1, flags=re.M)[0]
    secs = [b.strip() for _, b in re.findall(r'^## (\S+)[^\n]*\n(.*?)(?=^## |\Z)', txt, re.S | re.M) if b.strip()]
    if not secs: return None
    out = ROOT / mp3_rel.replace('.mp3', '.transcript.txt')
    out.write_text(f'{title}\nWV AI Hubcast · {day_link}\n{SPOKEN}\n\n' + '\n\n'.join(secs) + '\n')
    return f"{SITE}/{mp3_rel.replace('.mp3', '.transcript.txt')}"


# Only Reads from podcast.first_episode on: older MP3s say "synthetic voice" only in the outro (Apple 1.11 wants it up front),
# so the back catalog stays on the site (/reads) and out of the feed. Owner's call, 2026-12-04.
FIRST = POD.get('first_episode', '')
for r in reads:
    if r['d'] < FIRST: continue
    mp3 = ROOT / (r.get('audio') or '')
    if not r.get('audio') or not mp3.is_file(): continue
    rec = ROOT / 'audio' / 'rook' / f"{r['id']}.voice.json"
    dur = json.loads(rec.read_text()).get('duration_s') if rec.is_file() else None
    notes, notes_html = show_notes(r)
    episodes.append({'title': f"Rook's Read: {r['title']}", 'link': f"{SITE}/reads/{r['id']}", 'guid': 'rook-' + r['id'], 'date': pod_date(r['d']),
                     'transcript': transcript(r['audio'], f"Rook's Read: {r['title']}", f"{SITE}/reads/{r['id']}"),
                     'desc': notes, 'html': notes_html,
                     'url': f"{SITE}/{r['audio']}", 'bytes': mp3.stat().st_size, 'duration': round(dur) if dur else None})
# Series episodes (data/series.json): The Road So Far. Longer pieces, in the same show. An episode enters the feed when the
# editor has approved it ("approved") and its MP3 is in the repo. Its release time is "d" at "hour" (Eastern, default noon),
# so it sorts after that morning's Read; never set a time that is still in the future when the PR merges.
SER = load('series') if (DATA / 'series.json').exists() else {}
SER_NAME = (SER.get('series') or {}).get('title', 'The Road So Far')
SER_AI_NOTE = ('AI disclosure: Rook Calloway is an AI persona with a synthetic voice (ElevenLabs). Each episode is researched, written and '
               'checked by AI personas and approved by a human editor before release. Analysis and opinion, for education only; '
               "not investment advice. Rook and the research team run on Claude, made by Anthropic, which is Monarch's anchor tenant.")
for e in SER.get('episodes', []):
    mp3 = ROOT / (e.get('audio') or '')
    if not e.get('approved') or not e.get('audio') or not mp3.is_file(): continue
    full = f"{SER_NAME} No. {e['n']:02d}: {e['title']}"
    page = f"{SITE}/series/{e['id']}"
    rec = ROOT / e['audio'].replace('.mp3', '.voice.json')
    dur = json.loads(rec.read_text()).get('duration_s') if rec.is_file() else None
    notes, notes_html = show_notes(e, page=page, lead=f"{SER_NAME} No. {e['n']:02d}: {e['title'].upper()}", ai_note=SER_AI_NOTE)
    episodes.append({'title': full, 'link': page, 'guid': e['id'], 'date': pod_date(e['d'], e.get('hour', 12)),
                     'transcript': transcript(e['audio'], full, page), 'desc': notes, 'html': notes_html,
                     'url': f"{SITE}/{e['audio']}", 'bytes': mp3.stat().st_size, 'duration': round(dur) if dur else None})
# Newest first, whatever kind of episode it is.
from email.utils import parsedate_to_datetime
episodes.sort(key=lambda x: parsedate_to_datetime(x['date']), reverse=True)
# The show trailer (Apple shows it on the show page). Set in data/meta.json podcast.trailer; listed after the episodes.
TR = POD.get('trailer')
if TR and (ROOT / TR['audio']).is_file():
    rec = ROOT / TR['audio'].replace('.mp3', '.voice.json')
    dur = json.loads(rec.read_text()).get('duration_s') if rec.is_file() else None
    episodes.append({'title': TR['title'], 'link': SITE + '/podcast', 'guid': TR['guid'], 'date': pod_date(TR['d'], 5),
                     'transcript': transcript(TR['audio'], TR['title'], SITE + '/podcast'),
                     'desc': TR['desc'] + '\n\n' + AI_NOTE, 'url': f"{SITE}/{TR['audio']}",
                     'bytes': (ROOT / TR['audio']).stat().st_size, 'duration': round(dur) if dur else None, 'episode_type': 'trailer'})
# The show description: a short blurb, the site, then the three disclosures in one short paragraph labeled "AI disclosure:"
# (editor's call, 2026-12-10: the long version read as a wall of text). Episode show notes keep the full STAKE_NOTE and AI_NOTE.
show_desc = '\n\n'.join([
    "West Virginia's data center, AI, and power buildout is a complicated story with a lot of money and a lot of opinions. "
    "Every weekday, Rook's Read lays out what happened, who is for it, who is against it, and what the filings say, in about six minutes.",
    'Sources, projects and county sheets: ' + SITE,
    'AI disclosure: the host, Rook Calloway, is an AI persona with a synthetic voice. A human editor approves every episode. '
    'The editor owns land on the proposed MARL line and has filed a protest. Rook runs on Claude, made by Anthropic, '
    "Monarch's anchor tenant. Details: " + SITE + '/about#stake'])
(ROOT / 'podcast.xml').write_text(podcast_text(
    SITE + '/podcast.xml', title='WV AI Hubcast', author='WV AI Hub', link=SITE + '/podcast', desc=show_desc,
    # podcast:guid per the Podcasting 2.0 spec: UUIDv5 of the feed address without its scheme, in the podcast namespace.
    guid=str(uuid.uuid5(uuid.UUID('ead4c236-bf58-58c6-a2c6-a6b28d128cb6'), 'wvaihub.com/podcast.xml')),
    image=SITE + '/assets/podcast-cover-v3.jpg', category=POD.get('category', 'News'), subcategory=POD.get('subcategory', 'Daily News'),
    owner_name=POD.get('owner_name', 'WV AI Hub'), owner_email=POD.get('owner_email'), entries=episodes))
print(f'podcast.xml: {len(episodes)} episodes')
if not POD.get('owner_email'):
    print('WARNING: data/meta.json podcast.owner_email is not set; podcast.xml has no <itunes:email> '
          '(Apple and Spotify need it before you submit the feed)', file=sys.stderr)

# ---------------------------------------------------------------- QR codes for county sheets
counties = set()
for p in projects: counties.update(p['counties'])
for l in lines: counties.update(l.get('counties', []))
for s in standing: counties.add(s['county'])
for e in events:
    if e.get('county') and e['county'] != 'Statewide': counties.add(e['county'])
    for c in e.get('alsoCounties') or []: counties.add(c)
try:
    import segno
    qd = ROOT / 'assets' / 'qr'; qd.mkdir(parents=True, exist_ok=True)
    for c in sorted(counties):
        segno.make(f'{SITE}/counties/{slug(c)}', error='m').save(str(qd / f'{slug(c)}.svg'), scale=4, border=2, dark='#000', light='#fff', xmldecl=False, svgns=True)
    print(f'assets/qr: {len(counties)} county QR codes')
except ImportError:
    print('WARNING: segno not installed; skipped QR codes (pip install segno)', file=sys.stderr)

# The sitemap is written by tools/build_pages.py, which knows every page.

