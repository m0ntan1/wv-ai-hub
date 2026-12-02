"""Write data/stamp.json: the time of the last change to data/, for the "Data updated" line.

Netlify runs this at deploy time (see netlify.toml). The file is not committed, so the data
files and the scheduled tasks that edit them stay exactly as they are. If git history is
missing (a shallow clone), it falls back to the time of the deployed commit, then to now.

    python3 -I tools/stamp.py
"""
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def git(*args):
    try:
        return subprocess.run(['git', *args], cwd=ROOT, capture_output=True, text=True, timeout=20).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ''


when = git('log', '-1', '--format=%cI', '--', 'data/') or git('log', '-1', '--format=%cI')
source = 'git' if when else 'build'
if not when:
    when = datetime.now(timezone.utc).isoformat(timespec='seconds')
(ROOT / 'data' / 'stamp.json').write_text(json.dumps({'data_updated': when, 'source': source}) + '\n')
print(f'data/stamp.json: {when} ({source})')
