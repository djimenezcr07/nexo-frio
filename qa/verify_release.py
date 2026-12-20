"""Independent reconciliation across the published JSON, CSV and HTML artifacts."""
import csv
import datetime as dt
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
out=ROOT/'outputs'
load=lambda name: json.loads((out/name).read_text(encoding="utf-8"))

def near(a,b,tol=.01):
    assert math.isclose(float(a),float(b),abs_tol=tol,rel_tol=0), (a,b)
def day(v): return dt.date.fromisoformat(v)

def main():
    results,dashboard=load('results.json'),load('dashboard.json')
    assert results['dataset']==dashboard['dataset']
    assert results['models']==dashboard['models']
    assert results['split']['test']==dashboard['test']
    for k in ('slices','capacity','sensitivity'):
        assert results[k]==dashboard[k],k
    assert results['policy']['ci_crc']==dashboard['ci_crc']
    with (out/'audit.csv').open(newline='',encoding='utf-8') as fp:
        rows=list(csv.DictReader(fp))
    test=results['split']['test']
    policy=results['policy']
    inspected=policy['capacity']
    assert len(rows)==test['lots']==len({r['lot'] for r in rows})
    assert sum(int(r['rejected']) for r in rows)==test['rejections']
    assert min(r['day'] for r in rows)==test['start']
    assert max(r['day'] for r in rows)==test['end']
    for a,b in [('train','calibration'),('calibration','test')]:
        assert day(results['split'][a]['end'])+dt.timedelta(days=3)<day(results['split'][b]['start'])
    groups=defaultdict(list)
    for r in rows: groups[r['day']].append(r)
    assert len(groups)==test['days']
    assert all(len(each)==100 for each in groups.values())
    expected_ranking=set(range(1,101))
    comparisons={m['id']:m for m in results['models']}
    fee=policy['inspection_crc']
    recovery=policy['recovery']
    totals={}
    for name, rec in comparisons.items():
        for each in groups.values():
            assert {int(r[name+'_rank']) for r in each}==expected_ranking
        selected=[r for r in rows if int(r[name+'_rank'])<=inspected]
        assert len(selected)==rec['inspections']==inspected*test['days']
        captured=sum(int(r['rejected']) for r in selected)
        assert captured==rec['caught']
        near(captured/test['rejections'],rec['recall'])
        near(captured/len(selected),rec['precision'])
        loss=sum(int(r['value_crc'])*int(r['rejected']) for r in rows)
        recovered=recovery*sum(int(r['value_crc'])*int(r['rejected']) for r in selected)
        overhead=(policy['fixed_daily_crc']*test['days']) if name!='rule' else 0
        totals[name]=loss-recovered+fee*len(selected)+overhead
        near(totals[name],rec['cost_crc'],.51)
        assert not any(r.get(name+'_score','') in ('nan','inf','-inf','') for r in rows)
    near(totals['rule']-totals['boost'],comparisons['boost']['savings_crc'],.51)
    ci=results['policy']['ci_crc']
    assert ci[0]<comparisons['boost']['savings_crc']<ci[1]
    assert sum(x['caught'] for x in dashboard['daily'])==comparisons['boost']['caught']
    assert sum(x['caught'] for x in dashboard['slices'])==comparisons['boost']['caught']
    assert Counter(r['hub'] for r in rows)=={x['hub']:x['lots'] for x in dashboard['slices']}
    selected_base=next(x for x in dashboard['capacity'] if x['k']==inspected)
    assert selected_base['savings_crc']==comparisons['boost']['savings_crc']
    sensitivity={(x['recovery'],x['inspection_crc']):x for x in dashboard['sensitivity']}
    assert sensitivity[recovery,fee]['savings_crc']==comparisons['boost']['savings_crc']
    assert sum(1 for x in dashboard['queue'] if x['selected'])==inspected
    assert all(x['rank']==i for i,x in enumerate(dashboard['queue'],1))
    html=(ROOT/'web'/'index.html').read_text(encoding='utf-8')
    assert len(html)>50_000 and 'data:image/' in html
    embed=re.search(r'<script[^>]*type=["\']application/json["\'][^>]*>(.*?)</script>',html,re.S)
    if embed:
        obj=json.loads(embed.group(1))
        assert obj.get('test')==test and obj.get('models')==results['models']
    assert not re.search(r'<(?:script|link)\b[^>]+(?:src|href)=["\']https?://',html,re.I)
    print(f"Release QA OK: {len(rows):,} audited lots, {len(groups)} days, {len(comparisons)} equal-capacity policies, temporal gap, costs and embedded dashboard.")
if __name__=='__main__': main()
