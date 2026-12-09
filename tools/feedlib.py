"""Shared pieces for the site's calendar (.ics) and RSS files.

Used by tools/build_feeds.py (calendar.ics, feed.xml, rook.xml, committed) and
tools/build_follow.py (one calendar and one RSS feed per county and project, written at deploy).
"""
import datetime
from email.utils import format_datetime
from xml.sax.saxutils import escape

VTZ = ['BEGIN:VTIMEZONE', 'TZID:America/New_York', 'BEGIN:DAYLIGHT', 'TZOFFSETFROM:-0500', 'TZOFFSETTO:-0400', 'TZNAME:EDT', 'DTSTART:19700308T020000',
       'RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=2SU', 'END:DAYLIGHT', 'BEGIN:STANDARD', 'TZOFFSETFROM:-0400', 'TZOFFSETTO:-0500', 'TZNAME:EST',
       'DTSTART:19701101T020000', 'RRULE:FREQ=YEARLY;BYMONTH=11;BYDAY=1SU', 'END:STANDARD', 'END:VTIMEZONE']


def ics_esc(s): return str(s).replace('\\', '\\\\').replace(';', '\;').replace(',', '\\,').replace('\n', '\\n')


def fold(line):
    out = []
    while len(line.encode()) > 74:
        cut = 74
        while len(line[:cut].encode()) > 74: cut -= 1
        out.append(line[:cut]); line = ' ' + line[cut:]
    out.append(line)
    return '\r\n'.join(out)


def on_calendar(e):
    """Only events with a firm date go into a calendar file."""
    return bool(e.get('date')) and not e.get('tbd') and not e.get('approx')


def vevent(e, stamp, site):
    d = e['date'].replace('-', '')
    L = ['BEGIN:VEVENT', f"UID:{e['id']}@wvaihub.com", f'DTSTAMP:{stamp}']
    if e.get('start'):
        end_t = e.get('endt') or f"{min(int(e['start'][:2]) + 2, 23):02d}:{e['start'][3:]}"
        L += [f"DTSTART;TZID=America/New_York:{d}T{e['start'].replace(':', '')}00",
              f"DTEND;TZID=America/New_York:{(e.get('end') or e['date']).replace('-', '')}T{end_t.replace(':', '')}00"]
    else:
        end = datetime.date.fromisoformat(e.get('end') or e['date']) + datetime.timedelta(days=1)
        L += [f'DTSTART;VALUE=DATE:{d}', f"DTEND;VALUE=DATE:{end.strftime('%Y%m%d')}"]
    L.append('SUMMARY:' + ics_esc(e['title']))
    loc = ', '.join(x for x in [e.get('venue'), e.get('address'), e.get('virtual')] if x)
    if loc: L.append('LOCATION:' + ics_esc(loc))
    desc = '\n'.join(x for x in [e.get('desc'), e.get('how') and 'How to take part: ' + e['how'], e.get('flag') and 'Note: ' + e['flag'],
                                 *[f"{s['label']}: {s['url']}" for s in e.get('sources', [])], "Via WV AI Hub: " + (e.get('via') or f"{site}/calendar?e={e['id']}")] if x)
    L.append('DESCRIPTION:' + ics_esc(desc))
    if e.get('sources'): L.append('URL:' + e['sources'][0]['url'])
    L.append('END:VEVENT')
    return '\r\n'.join(fold(x) for x in L)


def vcalendar(name, desc, vevents):
    return '\r\n'.join(['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//WV AI Hub//Calendar//EN', 'CALSCALE:GREGORIAN', 'METHOD:PUBLISH',
                        fold('X-WR-CALNAME:' + ics_esc(name)), fold('X-WR-CALDESC:' + ics_esc(desc)),
                        'X-WR-TIMEZONE:America/New_York', 'REFRESH-INTERVAL;VALUE=DURATION:PT12H', 'X-PUBLISHED-TTL:PT12H', *VTZ, *vevents, 'END:VCALENDAR']) + '\r\n'


def rfc822(d):
    y, m, dd = (d.split('-') + ['01', '01'])[:3]
    return format_datetime(datetime.datetime(int(y), int(m), int(dd), 12, tzinfo=datetime.timezone(datetime.timedelta(hours=-5))))


def pod_date(d, hour=6):
    """RFC 822 date for a podcast episode: `hour` o'clock Eastern on day d. Early morning, not noon, so an episode
    merged before lunch is never dated in the future (apps can hide future-dated episodes)."""
    from zoneinfo import ZoneInfo
    y, m, dd = map(int, d.split('-'))
    return format_datetime(datetime.datetime(y, m, dd, hour, tzinfo=ZoneInfo('America/New_York')))


def rss_text(self_url, title, desc, link, entries):
    """entries: dicts with title, link, guid, date (RFC 822), desc. Newest first."""
    out = ['<?xml version="1.0" encoding="UTF-8"?>', '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">', '<channel>',
           f'<title>{escape(title)}</title>', f'<link>{escape(link)}</link>', f'<description>{escape(desc)}</description>', '<language>en-us</language>',
           f'<atom:link href="{escape(self_url)}" rel="self" type="application/rss+xml"/>']
    if entries: out.append(f'<lastBuildDate>{entries[0]["date"]}</lastBuildDate>')
    for e in entries:
        out += ['<item>', f'<title>{escape(e["title"])}</title>', f'<link>{escape(e["link"])}</link>',
                f'<guid isPermaLink="false">{escape(e["guid"])}</guid>', f'<pubDate>{e["date"]}</pubDate>',
                f'<description>{escape(e["desc"])}</description>', '</item>']
    out += ['</channel>', '</rss>']
    return '\n'.join(out) + '\n'


def podcast_text(self_url, *, title, author, link, desc, image, category, subcategory, owner_name, owner_email, entries, guid=None):
    """Podcast RSS (RSS 2.0 + itunes + podcast namespaces) for Apple Podcasts, Spotify, YouTube and the open apps.
    entries: dicts with title, link, guid, date (RFC 822), desc, url, bytes, duration (seconds or None), and optional
    episode_type ('full' by default, or 'trailer' / 'bonus') transcript (URL of a plain-text transcript) and html (show notes as simple HTML: p, ul, ol, li, a). Newest first.
    guid: the show's podcast:guid (a UUID that stays the same if the feed ever moves)."""
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:podcast="https://podcastindex.org/namespace/1.0" '
           'xmlns:atom="http://www.w3.org/2005/Atom" xmlns:content="http://purl.org/rss/1.0/modules/content/">', '<channel>',
           f'<title>{escape(title)}</title>', f'<link>{escape(link)}</link>', f'<description>{escape(desc)}</description>',
           f'<itunes:summary>{escape(desc)}</itunes:summary>', '<language>en-us</language>',
           f'<atom:link href="{escape(self_url)}" rel="self" type="application/rss+xml"/>',
           f'<itunes:author>{escape(author)}</itunes:author>', f'<itunes:image href="{escape(image)}"/>',
           f'<image><url>{escape(image)}</url><title>{escape(title)}</title><link>{escape(link)}</link></image>',
           f'<itunes:category text="{escape(category)}"><itunes:category text="{escape(subcategory)}"/></itunes:category>',
           '<itunes:explicit>false</itunes:explicit>', '<itunes:type>episodic</itunes:type>',
           '<podcast:locked>no</podcast:locked>', '<podcast:medium>podcast</podcast:medium>']
    if guid: out.append(f'<podcast:guid>{escape(guid)}</podcast:guid>')
    owner = f'<itunes:name>{escape(owner_name)}</itunes:name>' + (f'<itunes:email>{escape(owner_email)}</itunes:email>' if owner_email else '')
    out.append(f'<itunes:owner>{owner}</itunes:owner>')
    if entries: out.append(f'<lastBuildDate>{entries[0]["date"]}</lastBuildDate>')
    for e in entries:
        out += ['<item>', f'<title>{escape(e["title"])}</title>', f'<link>{escape(e["link"])}</link>',
                f'<guid isPermaLink="false">{escape(e["guid"])}</guid>', f'<pubDate>{e["date"]}</pubDate>',
                f'<description>{escape(e["desc"])}</description>',
                *([f'<content:encoded><![CDATA[{e["html"].replace("]]>", "]]&gt;")}]]></content:encoded>'] if e.get('html') else []),
                f'<enclosure url="{escape(e["url"])}" length="{int(e["bytes"])}" type="audio/mpeg"/>',
                f'<itunes:episodeType>{e.get("episode_type", "full")}</itunes:episodeType>', '<itunes:explicit>false</itunes:explicit>']
        if e.get('duration'): out.append(f'<itunes:duration>{int(e["duration"])}</itunes:duration>')
        if e.get('transcript'): out.append(f'<podcast:transcript url="{escape(e["transcript"])}" type="text/plain" language="en"/>')
        out.append('</item>')
    out += ['</channel>', '</rss>']
    return '\n'.join(out) + '\n'
