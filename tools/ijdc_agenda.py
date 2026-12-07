#!/usr/bin/env python3
"""Save and read the IJDC's monthly council agenda (wvinfrastructure.com).

The Infrastructure and Jobs Development Council decides which water and sewer
projects get state money. Its site posts only the CURRENT agenda (no archive,
no minutes online), so each month's agenda is lost unless we save it.

Each run:
  1. Reads https://www.wvinfrastructure.com/agenda/index.php (no robots.txt on
     the host; public government page) and downloads any agenda PDF we haven't
     saved, into <out>/agendas/.
  2. Turns it into text (pdftotext if installed, else pypdf) and pulls every
     line that ends in an IJDC project number (e.g. 2024W-2623), with its
     agenda section: new applications, technically feasible, binding
     commitment votes, contingency use, requests received, information items.
  3. Appends new actions to <out>/actions.json (one row per project per
     meeting) and writes <out>/latest.md.
  4. Our own clock: for every binding commitment we've seen, days since that
     council meeting, and (if the water dashboard watch has run) the project's
     current status there. The Governor's Aug 2026 strategy said projects under
     binding commitment move to 60-day reviews. The agenda shows votes, not
     outcomes (minutes are not online), and no review dates are published, so
     the wording is "N days since the binding commitment came up for a vote on
     <date>", never "missed its review".

Usage:
  python3 -I tools/ijdc_agenda.py --out /mnt/project-files/wvaihub/water/ijdc \
      [--dashboard-state /mnt/project-files/wvaihub/water/state.json]
Standard library, plus pdftotext or pypdf to read the PDF.
"""
import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request

BASE = "https://www.wvinfrastructure.com/agenda/"
UA = "WVAIHub-ijdc-agenda/1.0 (+https://wvaihub.com)"
PN = re.compile(r"\b(20\d\d[A-Z]-\d{3,4}|20\d\d[A-Z]-\d{2,3})\s*$")
SECTION = re.compile(r"^\s*([IVX]+)\.\s+(.*)")
MONTHS = "January February March April May June July August September October November December".split()
DATE = re.compile(r"(" + "|".join(MONTHS) + r")\s+(\d{1,2}),\s+(20\d\d)")


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def pdf_text(path):
    if shutil.which("pdftotext"):
        return subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True,
                              text=True, check=True).stdout
    try:
        from pypdf import PdfReader
    except ImportError:
        sys.exit("ijdc_agenda: need pdftotext (poppler-utils) or pypdf to read the agenda")
    return "\n".join(p.extract_text() or "" for p in PdfReader(path).pages)


def kind_of(section_title, line):
    t, l = section_title.lower(), line.lower()
    if "requests received" in t:
        return "request received"
    if "binding" in t and "extension" not in l:
        return "binding commitment vote"
    if "new application" in l:
        return "new application"
    if "technically feasible" in t and "other than" in t:
        return "feasible, other funding"
    if "technically feasible" in t:
        return "feasible, IJDC funding"
    if "contingency" in t or "ancillary" in t:
        return "contingency/ancillary"
    if "additional information" in t:
        return "needs more info"
    return "other"


def parse(text):
    m = DATE.search(text)
    meeting = (dt.date(int(m.group(3)), MONTHS.index(m.group(1)) + 1, int(m.group(2))).isoformat()
               if m else None)
    section, rows = "", []
    for raw in text.splitlines():
        sm = SECTION.match(raw)
        if sm:
            section = f"{sm.group(1)}. {sm.group(2).strip(' -–')}"
            section = re.sub(r"\s{2,}.*$", "", section)
        pm = PN.search(raw)
        if pm and section:
            item = re.sub(r"\s{2,}", " ", raw[:pm.start()]).strip()
            rows.append({"meeting": meeting, "project": pm.group(1), "item": item,
                         "section": section, "kind": kind_of(section, item)})
    return meeting, rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--dashboard-state", help="state.json from tools/water_watch.py")
    ap.add_argument("--today")
    a = ap.parse_args()
    today = dt.date.fromisoformat(a.today) if a.today else dt.date.today()
    os.makedirs(os.path.join(a.out, "agendas"), exist_ok=True)
    act_path = os.path.join(a.out, "actions.json")
    actions = json.load(open(act_path)) if os.path.exists(act_path) else []
    seen = {(r["meeting"], r["project"], r["item"]) for r in actions}

    index = fetch(BASE + "index.php").decode("utf-8", "ignore")
    pdfs = [h for h in re.findall(r'href="([^"]+\.pdf)"', index, re.I) if "agenda" in h.lower()]
    new_files, new_rows = [], []
    for href in pdfs:
        name = os.path.basename(urllib.parse.unquote(href))
        path = os.path.join(a.out, "agendas", name)
        if not os.path.exists(path):
            open(path, "wb").write(fetch(urllib.parse.urljoin(BASE, urllib.parse.quote(href))))
            new_files.append(name)
        meeting, rows = parse(pdf_text(path))
        for r in rows:
            key = (r["meeting"], r["project"], r["item"])
            if key not in seen:
                seen.add(key)
                r["source"] = name
                actions.append(r)
                new_rows.append(r)
    json.dump(actions, open(act_path, "w"), indent=1)

    dash = {}
    if a.dashboard_state and os.path.exists(a.dashboard_state):
        dash = json.load(open(a.dashboard_state)).get("projects", {})

    L = [f"# IJDC council agenda watch: {today.isoformat()}", "",
         f"Source: [IJDC agenda page]({BASE}index.php). The site posts only the current agenda, "
         "so every agenda we see is saved in `agendas/`.", ""]
    L += [f"New agenda saved this run: {', '.join(new_files)}" if new_files else
          "No new agenda since the last run.", ""]
    if new_rows:
        L += ["## New council actions", ""]
        for r in new_rows:
            d = dash.get(r["project"])
            on_dash = f"dashboard: {d['status']}" if d else "not on the dashboard"
            L.append(f"- {r['meeting']} · **{r['kind']}** · {r['item']} ({r['project']}; {on_dash})")
        L.append("")
    bc = [r for r in actions if r["kind"] == "binding commitment vote"]
    L += ["## Binding-commitment votes and days since (our clock)", "",
          "The agenda lists binding commitments up for a council vote. Minutes are not posted "
          "online, so the outcome is unconfirmed until the next agenda or another source shows it. "
          "The Aug 2026 Clean, Clear Water Strategy said projects under binding commitment move to "
          "60-day reviews; no review dates are published. Say \"N days since the binding commitment "
          "came up for a vote on <date>\", never \"missed its review\".", ""]
    for r in sorted(bc, key=lambda r: r["meeting"] or ""):
        days = (today - dt.date.fromisoformat(r["meeting"])).days if r["meeting"] else "?"
        d = dash.get(r["project"])
        L.append(f"- {r['item']} ({r['project']}): on the {r['meeting']} agenda, {days} days ago; "
                 + (f"dashboard status {d['status']}" if d else "not on the dashboard"))
    if not bc:
        L.append("- none yet")
    L.append("")
    open(os.path.join(a.out, "latest.md"), "w").write("\n".join(L))
    print(f"ijdc_agenda: {len(new_files)} new agenda(s), {len(new_rows)} new actions, "
          f"{len(bc)} binding-commitment votes tracked")
    return 0


if __name__ == "__main__":
    sys.exit(main())
