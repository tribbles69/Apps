#!/usr/bin/env python3
"""Turn an Ironlog summary into rivals/data.json.

Usage: python3 rivals/tools/sync.py SUMMARY.md [rivals/data.json]

Reads the session blocks in "Ironlog summary.md" (the file Ironlog writes to
Google Drive), keeps the best working set per Rivals lift per day, and merges
them into data.json. Entries already in data.json are kept, so sets older than
the summary's 28-day window are never lost. Warm-ups, holds, carries and
reps-only sets are skipped. Only the exact variant counts: Smith incline is
not dumbbell incline, seated calf raise is not standing.
"""
import json, re, sys, datetime, pathlib

# (Ironlog exercise name, equipment or None for "any/none") -> Rivals lift id
MAP = {
    ('back squat', 'smith'): 'squat',
    ('squat', 'smith'): 'squat',
    ('bench press', 'smith'): 'bench',
    ('bench press', 'barbell'): 'bench',
    ('bench press', None): 'bench',
    ('deadlift', None): 'deadlift',
    ('deadlift', 'barbell'): 'deadlift',
    ('trap bar deadlift', None): 'trap',
    ('deadlift', 'trap bar'): 'trap',
    ('overhead press', None): 'ohp',
    ('incline bench press', 'smith'): 'incline',
    ('hip thrust', 'smith'): 'hipthrust',
    ('shrug', None): 'shrug',
    ('landmine press', None): 'landmine',
    ('leg press', None): 'legpress',
    ('leg extension', None): 'legext',
    ('leg curl', None): 'legcurl',
    ('calf raise (standing)', None): 'calf',
    ('calf raise (standing)', 'smith'): 'calf',
    ('lat pulldown', None): 'pulldown',
    ('seated row', None): 'row',
    ('seated cable row', None): 'row',
    ('face pull', 'dual handle'): 'facepull',
    ('hammer curl', None): 'hammer',
    ('hammer curl', 'dumbbell'): 'hammer',
    ('triceps pushdown', None): 'pushdown',
    ('rope pushdown', None): 'pushdown',
    ('lateral raise', 'cable'): 'lateral',
}

MONTHS = {m: i for i, m in enumerate(
    'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(), 1)}
HEAD = re.compile(r'^(Mon|Tue|Wed|Thu|Fri|Sat|Sun) (\d{1,2}) ([A-Z][a-z]{2}) · .* · \d+ min$')
EX = re.compile(r'^• ([^—]+?)(?: — .*)?$')
SET = re.compile(r'^(?:(\d+) sets of )?(\d+(?:\.\d+)?)\s*kg × (\d+)(?: @ (\d+(?:\.\d+)?))?$')
WRITTEN = re.compile(r'Written (\d{4})-(\d{2})-(\d{2})')


def clean(text):
    # read_file_content escapes markdown (\#, \[, \_); strip that, unify spaces
    text = re.sub(r'\\([#\[\]_*\-])', r'\1', text)
    return [l.replace('\u00a0', ' ').strip() for l in text.splitlines()]


def e1(w, reps, rir):  # same formula as the app: Epley, RIR capped at 2
    return w * (1 + (reps + min(rir or 0, 2)) / 30)


def parse(text):
    lines = clean(text)
    m = next((WRITTEN.search(l) for l in lines if WRITTEN.search(l)), None)
    written = datetime.date(int(m[1]), int(m[2]), int(m[3])) if m else datetime.date.today()
    best, date, lift = {}, None, None
    for l in lines:
        h = HEAD.match(l)
        if h:
            d = datetime.date(written.year, MONTHS[h[3]], int(h[2]))
            if d > written:  # a December summary covering late-November sessions etc.
                d = d.replace(year=written.year - 1)
            date, lift = d.isoformat(), None
            continue
        x = EX.match(l)
        if x and date:
            parts = [p.strip().lower() for p in x[1].split(' · ')]
            name, equip = parts[0], (parts[1] if len(parts) > 1 else None)
            lift = MAP.get((name, equip)) or (MAP.get((name, None)) if equip in (None, 'barbell') else None)
            continue
        if not (date and lift) or l.startswith('warm-up'):
            continue
        s = SET.match(l)
        if not s:
            continue
        w, reps = float(s[2]), int(s[3])
        rir = float(s[4]) if s[4] else 0
        key = (date, lift)
        if key not in best or e1(w, reps, rir) > e1(*best[key]):
            best[key] = (w, reps, rir)
    return [{'date': d, 'lift': lf, 'w': w, 'reps': r, 'rir': rir}
            for (d, lf), (w, r, rir) in sorted(best.items())]


def main():
    src = pathlib.Path(sys.argv[1])
    out = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else pathlib.Path(__file__).parent.parent / 'data.json')
    text = src.read_text(encoding='utf-8')
    if text.lstrip().startswith('{'):  # a raw Drive tool result: {"fileContent": "..."}
        text = json.loads(text)['fileContent']
    new = parse(text)
    old = json.loads(out.read_text()) if out.exists() else {'sets': []}
    merged = {(s['date'], s['lift']): s for s in old.get('sets', [])}
    for s in new:  # the newest summary wins for a day it covers
        merged[(s['date'], s['lift'])] = s
    sets = sorted(merged.values(), key=lambda s: (s['date'], s['lift']))
    changed = sets != old.get('sets', [])
    if changed:
        data = {'source': 'Ironlog summary.md', 'updated': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'), 'sets': sets}
        out.write_text(json.dumps(data, indent=1) + '\n')
    print(f"{len(new)} day-bests in summary, {len(sets)} total, {'changed' if changed else 'no change'}")


if __name__ == '__main__':
    main()
