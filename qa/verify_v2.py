"""Audit both v2 scenarios and the intake example without importing the engine."""
from collections import Counter, defaultdict
from csv import DictReader
from datetime import date, timedelta
from decimal import Decimal
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs'
D = Decimal

def read(name):
    with (OUT / name).open(encoding='utf-8', newline='') as source:
        return list(DictReader(source))

def eq(received, computed):
    assert abs(D(str(received)) - D(str(computed))) <= D('0.00000001'), (received, computed)

data = json.loads((OUT / 'v2.json').read_text(encoding='utf-8'))
a = data['assumptions']
k, fee, rec, fixed = a['capacity'], a['inspection_crc'], D(str(a['recovery'])), a['fixed_daily_crc']
rows = read('v2_audit.csv')
scenes = {s['id']: s for s in data['scenarios']}
assert set(scenes) == {'reference', 'shift'}
assert len(rows) == sum(s['lots'] for s in scenes.values())
policy_ids = ('peak', 'thermal_value', 'logistic', 'boost')

def outcome(items, k, kind, h):
    kept = [r for r in items if int(r[kind+'_rank']) <= k]
    n = sum(int(r['rejected']) for r in kept)
    value = sum(int(r['value_crc']) * int(r['rejected']) for r in kept)
    loss = sum(int(r['value_crc']) * int(r['rejected']) for r in items)
    return len(kept), n, value, D(loss) - rec*value + fee*len(kept) + (fixed*h if kind in ('logistic','boost') else 0)

for caption, s in scenes.items():
    block = [r for r in rows if r['scenario'] == caption]
    assert len(block) == s['lots'] == len({int(r['lot']) for r in block})
    assert sum(int(r['rejected']) for r in block) == s['rejections']
    dates = defaultdict(list)
    for r in block:
        dates[r['day']].append(r)
        assert int(r['rejected']) in (0, 1)
        eq(r['thermal_value_score'], D(r['burden']) * int(r['value_crc']))
    assert len(dates) == s['days'] and sorted(dates)[0]==s['start'] and sorted(dates)[-1]==s['end']
    assert date.fromisoformat(a['calibrated_through'])+timedelta(days=3) < date.fromisoformat(s['start'])
    policies = {p['id']: p for p in s['policies']}
    for day, lots in dates.items():
        for kind, fn in {
            'peak': lambda r:D(r['peak']),
            'thermal_value': lambda r:D(r['thermal_value_score']),
            'logistic': lambda r:D(r['logistic_score'])*int(r['value_crc']),
            'boost': lambda r:D(r['boost_score'])*int(r['value_crc']),
        }.items():
            ranked = sorted(lots, key=lambda r:(-fn(r), int(r['lot'])))
            assert list(range(1,len(lots)+1)) == [int(r[kind+'_rank']) for r in ranked], (caption,day,kind)
    for kind in policy_ids:
        count, captured, value, cost = outcome(block,k,kind,len(dates))
        p = policies[kind]
        assert count == p['inspections'] == s['inspections'] == k*len(dates)
        assert captured == p['caught'] and value == p['captured_value_crc']
        eq(p['cost_crc'],cost)
        eq(p['recall'],captured/s['rejections'])
        eq(p['precision'],captured/count)
    sdiff = policies['thermal_value']['cost_crc']-policies['boost']['cost_crc']
    eq(s['savings_vs_challenger_crc'],sdiff)
    eq(s['cost_reduction'],sdiff/policies['thermal_value']['cost_crc'])
    for point in s['daily']:
        front = dates[point['date']]
        n, c, _, cost = outcome(front,k,'boost',1)
        nn, cc, _, ccost = outcome(front,k,'thermal_value',1)
        assert (point['inspections'],point['caught'],point['challenger_caught'])==(n,c,cc)
        eq(point['savings_crc'],ccost-cost)
        eq(point['cost_crc'],cost)
    for point in s['capacity']:
        n, c, _, cost = outcome(block,point['k'],'boost',len(dates))
        nn, cc, _, ccost = outcome(block,point['k'],'thermal_value',len(dates))
        assert n == nn == point['inspections'] and c == point['caught'] and cc == point['challenger_caught']
        eq(point['savings_crc'],ccost-cost)
    queue = sorted(dates[s['end']], key=lambda r:int(r['boost_rank']))
    assert [(row['lot'],row['rank'],row['selected']) for row in s['queue']] == [
        (f"VN-{int(r['lot']):05d}",int(r['boost_rank']),int(r['boost_rank'])<=k) for r in queue]
    print(f"{caption}: {len(block):,} lots, {s['days']} dates, four identical budgets and independent costs.")

q = data['quality']
telemetry = defaultdict(list)
for r in read('v2_telemetry.csv'):
    telemetry[int(r['lot'])].append(int(r['offset_min']))
manifest = {int(r['lot']) for r in read('v2_manifest.csv')}
good = {lot for lot in manifest if sorted(telemetry[lot]) == list(range(-60,0,5))}
assert len(manifest)==q['total_lots'] and len(good)==q['eligible_lots']==q['scored_lots']
assert len(manifest - good)==q['manual_review_lots']
assert (manifest-good)=={int(c['lot'].split('-')[1]) for c in q['cases']}
assert Counter(case['code'] for case in q['cases']) == Counter(dict(missing=1, duplicate=1, off_grid=1))
html=(ROOT/'web/index.html').read_text(encoding='utf-8')
embeds=re.findall(r'<script\b[^>]*type=["\']application/json["\'][^>]*>(.*?)</script>',html,re.S)
assert any(json.loads(s)==data for s in embeds), 'version 2 evidence missing from built HTML'
print('Intake reconciliation and exact offline HTML data: OK.')
