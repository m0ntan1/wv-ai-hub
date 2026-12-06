#!/usr/bin/env python3
"""Weekly watch of the governor's Water and Wastewater Projects Dashboard.

The dashboard (WV Water Development Authority, unveiled Nov 30, 2026) reads a
public ArcGIS feature layer. We read that layer, the same published data the
dashboard uses, never the app page. arcgis.com's robots.txt disallows nothing,
and the layer is public with Query as its only capability.

What it does each run:
  1. Reads the layer's lastEditDate. If it hasn't changed since the last run,
     it writes "no change" to latest.md and stops.
  2. Otherwise pulls every row (about 575, no geometry), saves a dated snapshot,
     and diffs it against the last one by Project_Number: new, removed, status
     moves, and cost or state-share changes over 10%.
  3. Keeps its own clock: the date we first saw each project in its current
     status. Planning/Design projects unchanged for 60+ days are listed as
     "unchanged on the dashboard for N days". The public data has NO 60-day
     review dates, so never describe these as a missed review.

Output (the directory you pass, normally the Project's private files):
  snapshots/YYYY-MM-DD-wda-projects.json, state.json, latest.md

Usage:
  python3 -I tools/water_watch.py --out /mnt/project-files/wvaihub/water
Standard library only.
"""
import argparse
import datetime as dt
import json
import os
import sys
import urllib.parse
import urllib.request

LAYER = ("https://services7.arcgis.com/n0e8NyY6mNQLlnPY/arcgis/rest/services/"
         "WDA_Projects_Public_View/FeatureServer/0")
DASHBOARD = "https://experience.arcgis.com/experience/578a8968bd514b3cb73e0bb086940b79"
UA = "WVAIHub-water-watch/1.0 (+https://wvaihub.com)"
STALE_DAYS = 60
MONEY_SHIFT = 0.10
EARLY = ("Planning", "Design")


def get_json(url, params):
    full = url + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(full, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.load(r)
    if "error" in data:
        raise RuntimeError(f"ArcGIS error: {data['error']}")
    return data


def ms_date(ms):
    return dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).date() if ms else None


def money(v):
    return f"${(v or 0):,.0f}"


def fetch_rows():
    rows, offset = [], 0
    while True:
        d = get_json(LAYER + "/query", {
            "where": "1=1", "outFields": "*", "returnGeometry": "false",
            "orderByFields": "OBJECTID", "resultOffset": offset,
            "resultRecordCount": 1000, "f": "json"})
        feats = d.get("features", [])
        rows += [f["attributes"] for f in feats]
        if not d.get("exceededTransferLimit") or not feats:
            return rows
        offset += len(feats)


def changed(a, b):
    a, b = a or 0, b or 0
    if a == b:
        return False
    return abs(b - a) > MONEY_SHIFT * max(abs(a), 1)


def label(r):
    return (f"{r.get('Sponsor') or '?'}: {r.get('Local_Project_Name') or r.get('Project')} "
            f"({r.get('County') or '?'} Co., {r['Project_Number']})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, help="output directory (private project files)")
    ap.add_argument("--today", help="YYYY-MM-DD, for testing")
    a = ap.parse_args()
    today = dt.date.fromisoformat(a.today) if a.today else dt.date.today()
    out = a.out
    os.makedirs(os.path.join(out, "snapshots"), exist_ok=True)
    state_path = os.path.join(out, "state.json")
    state = json.load(open(state_path)) if os.path.exists(state_path) else {}

    meta = get_json(LAYER, {"f": "json"})
    last_edit = (meta.get("editingInfo") or {}).get("lastEditDate")
    edit_day = ms_date(last_edit)
    lines = [f"# Water dashboard watch: {today.isoformat()}", "",
             f"Source: [Water and Wastewater Projects Dashboard]({DASHBOARD}) "
             f"(WV Water Development Authority), read through its public data layer.",
             f"Layer last edited: **{edit_day}**.", ""]

    if state.get("last_edit") == last_edit and state.get("projects"):
        lines += ["**No change** since the last run "
                  f"({state.get('last_run')}). Nothing to report.", ""]
        lines += stale_section(state, today)
        state["last_run"] = today.isoformat()
        write(out, state, lines)
        print(f"water_watch: no change (layer last edited {edit_day})")
        return 0

    rows = fetch_rows()
    snap = os.path.join(out, "snapshots", f"{today.isoformat()}-wda-projects.json")
    json.dump({"fetched": today.isoformat(), "last_edit": last_edit, "rows": rows},
              open(snap, "w"), indent=1)

    old = state.get("projects", {})
    first_run = not old
    new_state = {}
    added, removed, moves, money_moves = [], [], [], []
    for r in rows:
        pn = r["Project_Number"]
        prev = old.get(pn)
        rec = {"label": label(r), "status": r.get("Project_Status"),
               "cost": r.get("Total_Project_Cost"), "state": r.get("Total_State_Funding"),
               "since": today.isoformat()}
        if prev:
            if prev["status"] == rec["status"]:
                rec["since"] = prev["since"]
            else:
                moves.append((rec["label"], prev["status"], rec["status"]))
            if changed(prev.get("cost"), rec["cost"]) or changed(prev.get("state"), rec["state"]):
                money_moves.append((rec["label"], prev.get("cost"), rec["cost"],
                                    prev.get("state"), rec["state"]))
        elif not first_run:
            added.append((rec["label"], rec["status"], rec["cost"], rec["state"]))
        new_state[pn] = rec
    if not first_run:
        removed = [(pn, p["label"], p["status"]) for pn, p in old.items() if pn not in new_state]

    counts = {}
    for r in new_state.values():
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    lines += [f"**{len(rows)} projects**: " +
              ", ".join(f"{v} {k}" for k, v in sorted(counts.items(), key=lambda x: -x[1])), ""]
    if first_run:
        lines += [f"First run: baseline saved. Our clock for every project starts today "
                  f"({today.isoformat()}).", ""]
    else:
        lines += section("New projects", [f"- {l}: {s}, cost {money(c)}, state {money(st)}"
                                          for l, s, c, st in added])
        lines += section("Removed from the public view (flag; don't assume why)",
                         [f"- {l}, last seen as {s}" for _, l, s in removed])
        lines += section("Status moves", [f"- {l}: {o} → {n}" for l, o, n in moves])
        lines += section("Money changes over 10%",
                         [f"- {l}: cost {money(c0)} → {money(c1)}; state {money(s0)} → {money(s1)}"
                          for l, c0, c1, s0, s1 in money_moves])
    state = {"last_edit": last_edit, "last_run": today.isoformat(),
             "clock_started": state.get("clock_started", today.isoformat()),
             "projects": new_state}
    lines += stale_section(state, today)
    lines += [f"Snapshot: `snapshots/{os.path.basename(snap)}`", ""]
    write(out, state, lines)
    print(f"water_watch: {len(rows)} rows; {len(added)} new, {len(removed)} removed, "
          f"{len(moves)} status moves, {len(money_moves)} money changes")
    return 0


def section(title, items):
    return [f"## {title}", ""] + (items or ["- none"]) + [""]


def stale_section(state, today):
    items = []
    for p in state.get("projects", {}).values():
        if p["status"] in EARLY:
            days = (today - dt.date.fromisoformat(p["since"])).days
            if days >= STALE_DAYS:
                items.append((days, f"- {p['label']}: {p['status']}, unchanged on the "
                                    f"dashboard for {days} days"))
    items.sort(reverse=True)
    return [f"## Planning/Design unchanged {STALE_DAYS}+ days (our clock, started "
            f"{state.get('clock_started')})", "",
            "The public data has no 60-day review dates. Say \"unchanged on the dashboard "
            "for N days\", never \"missed its review\".", ""] + \
           ([i for _, i in items[:25]] or ["- none yet"]) + \
           ([f"- …and {len(items) - 25} more (full list in state.json)"] if len(items) > 25 else []) + \
           [f"Total: {len(items)}.", ""]


def write(out, state, lines):
    json.dump(state, open(os.path.join(out, "state.json"), "w"), indent=1)
    open(os.path.join(out, "latest.md"), "w").write("\n".join(lines))


if __name__ == "__main__":
    sys.exit(main())
