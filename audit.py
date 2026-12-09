"""Falconry mews weight log: an audit trail built on table versions.

    python audit.py seed                     # birds + two weeks of weigh-ins (a garbled reading keeps its error)
    python audit.py errors                   # weigh-ins whose scale reading could not be parsed
    python audit.py fix                      # apply data/corrections.json (re-read logbook values) with update()
    python audit.py pin LABEL                # remember the current weigh_ins version under LABEL (e.g. vet-review)
    python audit.py show LABEL|VERSION       # per-bird summary read from that pinned version
    python audit.py import FILE              # load a batch of weigh-ins from a CSV
    python audit.py undo                     # revert the last batch; pins to the reverted version stop resolving
    python audit.py snapshot NAME            # freeze the current weigh-ins as a named, read-only snapshot
    python audit.py diff V1 V2               # rows added, removed and changed between two versions
    python audit.py history                  # the version timeline
    python audit.py report                   # output/audit.md: latest weight per bird, band counts, pins

Set MEWS_NS to run the same audit elsewhere, e.g. MEWS_NS=pxt://<your-org>:<your-db>/mews for Pixeltable Cloud.
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import os
import sys
from pathlib import Path

import pixeltable as pxt

import app

ROOT = Path(__file__).parent
DATA = ROOT / 'data'
OUT = ROOT / 'output'
NS = os.environ.get('MEWS_NS', 'mews')
PINS = OUT / f'pins-{NS.replace("/", "_").replace(":", "_")}.json'

app.TableModel.bind_all(NS)
B, W = app.Birds, app.WeighIns
W_PATH = f'{NS}/weigh_ins'


def version() -> int:
    return W.get_versions(n=1)[0]['version']


def load_pins() -> dict:
    return json.loads(PINS.read_text()) if PINS.exists() else {}


def read_weigh_ins(path: Path) -> list[dict]:
    rows = []
    with path.open() as f:
        for r in csv.DictReader(f):
            rows.append(
                {
                    'bird_id': r['bird_id'],
                    'weighed_at': dt.datetime.fromisoformat(r['weighed_at']),
                    'raw_reading': r['raw_reading'],
                    'target_g': float(r['target_g']),
                    'food_g': int(r['food_g']) if r['food_g'] else None,
                    'handler': r['handler'],
                    'note': r['note'] or None,
                }
            )
    return rows


def cmd_seed() -> None:
    with (DATA / 'birds.csv').open() as f:
        birds = [
            {**r, 'hatch_year': int(r['hatch_year']), 'flying_weight_g': float(r['flying_weight_g'])}
            for r in csv.DictReader(f)
        ]
    s = B.insert(birds, if_exists='ignore')
    print(f'birds: {s.row_count_stats.inserted_rows} inserted, {s.row_count_stats.skipped_rows} already there')
    s = W.insert(read_weigh_ins(DATA / 'weigh_ins_week1_2.csv'), on_error='ignore')
    print(f'weigh_ins: {s.row_count_stats.inserted_rows} inserted, {s.num_excs} cell errors -> v{version()}')


def cmd_errors() -> None:
    rows = (
        W.where(W.weight_g.errortype != None)
        .select(W.id, W.bird_id, W.weighed_at, W.raw_reading, W.weight_g.errormsg)
        .order_by(W.weighed_at)
        .collect()
    )
    for r in rows:
        print(f"{r['bird_id']:5} {r['weighed_at']:%Y-%m-%d} {r['raw_reading']!r:10} {r['weight_g_errormsg']}")
    print(f'{len(rows)} unreadable reading(s)')


def cmd_fix() -> None:
    corrections = json.loads((DATA / 'corrections.json').read_text())
    for bad, good in corrections.items():
        s = W.update({'raw_reading': good}, where=W.raw_reading == bad)
        print(f'{bad!r} -> {good!r}: {s.num_rows} row(s) -> v{version()}')
    # A reading nobody can recover (blank scale) is removed rather than guessed.
    s = W.delete(where=W.raw_reading == '--')
    print(f'blank readings removed: {s.num_rows} -> v{version()}')


def created_at(v: int) -> str | None:
    match = [r for r in W.get_versions() if r['version'] == v]
    return match[0]['created_at'].isoformat() if match else None


def cmd_pin(label: str) -> None:
    pins = load_pins()
    v = version()
    # The version number alone is not an identity: after a revert, the next write reuses the number.
    # Keep the version's creation time too, so `show` can tell a reused number from the pinned one.
    pins[label] = {'version': v, 'created_at': created_at(v), 'pinned_at': dt.datetime.now().isoformat(timespec='seconds')}
    OUT.mkdir(exist_ok=True)
    PINS.write_text(json.dumps(pins, indent=1))
    print(f'pinned {label} = {W_PATH}:{pins[label]["version"]}')


def summary(t: pxt.Table) -> list[dict]:
    return list(
        t.where(t.weight_g != None)
        .group_by(t.bird_id)
        .select(
            t.bird_id,
            n=pxt.functions.count(t.id),
            mean_pct=pxt.functions.mean(t.pct_of_target),
            last=pxt.functions.max(t.weighed_at),
        )
        .order_by(t.bird_id)
        .collect()
    )


def cmd_show(ref: str) -> None:
    pin = load_pins().get(ref)
    v = pin['version'] if pin else int(ref)
    if pin and created_at(v) != pin['created_at']:
        now = created_at(v)
        reason = 'was reverted' if now is None else f'was reverted and the number reused at {now}'
        sys.exit(f'pin {ref}: {W_PATH}:{v} {reason}; the pinned rows are gone (restore from a snapshot)')
    pinned = pxt.get_table(f'{W_PATH}:{v}')
    print(f'{W_PATH}:{v} ({pinned.count()} rows)')
    for r in summary(pinned):
        print(f"  {r['bird_id']:5} n={r['n']:2} mean={r['mean_pct']:.1f}% of target, last {r['last']:%Y-%m-%d}")


def cmd_import(path: str) -> None:
    s = W.insert(read_weigh_ins(Path(path)), on_error='ignore')
    print(f'{path}: {s.row_count_stats.inserted_rows} inserted -> v{version()}')
    high = W.where((W.band != 'flying weight') & (W.weighed_at >= dt.datetime(2026, 12, 1))).count()
    print(f'  weigh-ins outside the flying band since Dec 1: {high}')


def cmd_undo() -> None:
    before = version()
    # revert() is a method of the table, not of the model class: W.table is the bound Table.
    try:
        W.table.revert()
    except pxt.Error as e:
        sys.exit(f'not reverted: {e}')
    print(f'reverted {W_PATH}: v{before} -> v{version()}')
    for label, pin in load_pins().items():
        if pin['version'] > version():
            print(f'  pin {label} (v{pin["version"]}) was reverted; the next write will reuse its number')


def cmd_snapshot(name: str) -> None:
    snap = pxt.create_snapshot(f'{NS}/{name}', W.table, if_exists='ignore')
    print(f'snapshot {NS}/{name}: {snap.count()} rows of {W_PATH}:{version()}')


def cmd_diff(v1: int, v2: int) -> None:
    def rows(v: int) -> dict:
        t = pxt.get_table(f'{W_PATH}:{v}')
        return {
            str(r['id']): r for r in t.select(t.id, t.bird_id, t.weighed_at, t.raw_reading, t.weight_g).collect()
        }

    a, b = rows(v1), rows(v2)
    for k in sorted(b.keys() - a.keys(), key=lambda k: b[k]['weighed_at']):
        print(f"+ {b[k]['bird_id']:5} {b[k]['weighed_at']:%Y-%m-%d} {b[k]['raw_reading']}")
    for k in sorted(a.keys() - b.keys(), key=lambda k: a[k]['weighed_at']):
        print(f"- {a[k]['bird_id']:5} {a[k]['weighed_at']:%Y-%m-%d} {a[k]['raw_reading']}")
    for k in sorted(a.keys() & b.keys()):
        if a[k]['raw_reading'] != b[k]['raw_reading']:
            print(f"~ {b[k]['bird_id']:5} {a[k]['raw_reading']!r} -> {b[k]['raw_reading']!r} ({b[k]['weight_g']} g)")


def cmd_history() -> None:
    for v in W.get_versions():
        print(
            f"v{v['version']:<3} {v['created_at'].astimezone():%Y-%m-%d %H:%M:%S %Z} {v['change_type'] or '':8} "
            f"+{v['inserts'] or 0} ~{v['updates'] or 0} -{v['deletes'] or 0} errors={v['errors'] or 0}"
        )


def cmd_report() -> None:
    OUT.mkdir(exist_ok=True)
    latest = []
    for b in B.select(B.bird_id, B.name, B.species, B.flying_weight_g).order_by(B.bird_id).collect():
        last = (
            W.where((W.bird_id == b['bird_id']) & (W.weight_g != None))
            .order_by(W.weighed_at, asc=False)
            .limit(1)
            .select(W.weighed_at, W.weight_g, W.band)
            .collect()
        )
        if len(last):
            latest.append({**b, **last[0]})
    bands = W.where(W.band != None).group_by(W.bird_id, W.band).select(W.bird_id, W.band, n=pxt.functions.count(W.id))
    lines = [f'# Mews weight audit ({NS}, weigh_ins v{version()})', '', '| bird | species | target g | last weighed | g | band |', '|---|---|---|---|---|---|']
    lines += [
        f"| {r['name']} | {r['species']} | {r['flying_weight_g']:.0f} | {r['weighed_at']:%Y-%m-%d} | {r['weight_g']:.0f} | {r['band']} |"
        for r in latest
    ]
    lines += ['', '| bird | band | weigh-ins |', '|---|---|---|']
    lines += [f"| {r['bird_id']} | {r['band']} | {r['n']} |" for r in bands.order_by(W.bird_id, W.band).collect()]
    lines += ['', '## Pins', ''] + [f'- {k}: v{p["version"]} ({p["pinned_at"]})' for k, p in load_pins().items()]
    (OUT / 'audit.md').write_text('\n'.join(lines) + '\n')
    print('\n'.join(lines))


def main(argv: list[str]) -> None:
    cmd, args = (argv[0], argv[1:]) if argv else ('report', [])
    cmds = {
        'seed': cmd_seed, 'errors': cmd_errors, 'fix': cmd_fix, 'pin': cmd_pin, 'show': cmd_show,
        'import': cmd_import, 'undo': cmd_undo, 'snapshot': cmd_snapshot, 'history': cmd_history,
        'report': cmd_report,
    }
    if cmd == 'diff':
        cmd_diff(int(args[0]), int(args[1]))
    elif cmd in cmds:
        cmds[cmd](*args)
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main(sys.argv[1:])
