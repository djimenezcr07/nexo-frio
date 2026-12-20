"""Run from the repository root: python -m src.run [--database fresh.sqlite]."""
import argparse
import os
os.environ.setdefault("LOKY_MAX_CPU_COUNT","1")
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import (average_precision_score, brier_score_loss,
                             precision_recall_curve, roc_auc_score)
from threadpoolctl import threadpool_limits

from .diagnostics import diagnostic_tables, shift_report
from .simulate import ROOT, generate, aggregate
from .model import (BLOCK, REPS, K, FEE, FIXED, RECOVERY, NAMES, split, score, rank, costs, interval)

OUT = ROOT / 'outputs'


def summary(x):
    return dict(start=x.day.min(), end=x.day.max(), days=x.day.nunique(),
                lots=len(x), rejections=int(x.rejected.sum()))


def calculate(df):
    train, cal, x = split(df)
    splits = dict(zip(['train','calibration','test'],map(summary,(train,cal,x))))
    dataset = dict(seed=df.attrs.get("seed"), readings=12*len(df), **summary(df))
    scores = score(train,cal,x)
    ranks = {m:rank(x,s,m=='rule') for m,s in scores.items()}
    amounts = {m:costs(x,r,fixed=0 if m=='rule' else FIXED) for m,r in ranks.items()}
    y = x.rejected.to_numpy()
    models, curves = [], {}
    for m,s in scores.items():
        sel = ranks[m] <= K
        hit = int(y[sel].sum())
        p,r,_ = precision_recall_curve(y,s)
        curves[m] = (r,p)
        models.append(dict(id=m,name=NAMES[m],ap=average_precision_score(y,s),
            auc=roc_auc_score(y,s),brier=None if m=='rule' else brier_score_loss(y,s),
            inspections=int(sel.sum()),caught=hit,recall=hit/int(y.sum()),precision=hit/int(sel.sum()),
            cost_crc=round(amounts[m].sum()),savings_crc=round((amounts['rule']-amounts[m]).sum())))
    audit = x[['lot','day','hub','value_crc','rejected']].copy()
    for m in NAMES:
        audit[m+'_rank'] = ranks[m]
        audit[m+'_score'] = scores[m]
    audit['caught'] = y*(ranks['boost']<=K)
    audit['rule_caught'] = y*(ranks['rule']<=K)
    audit['cost_crc'] = amounts['boost']
    audit['rule_cost_crc'] = amounts['rule']
    audit['savings_crc'] = amounts['rule']-amounts['boost']
    grouped = dict(lots=('lot','size'), rejections=('rejected','sum'), caught=('caught','sum'),
        rule_caught=('rule_caught','sum'), cost_crc=('cost_crc','sum'),
        rule_cost_crc=('rule_cost_crc','sum'), savings_crc=('savings_crc','sum'))
    daily = audit.groupby('day').agg(**grouped).reset_index().rename(columns={'day':'date'})
    slices = audit.groupby('hub').agg(**grouped).reset_index()
    for tab in [daily,slices]:
        for col in ['cost_crc','rule_cost_crc','savings_crc']:
            tab[col] = tab[col].round().astype(int)
    slices['recall'] = slices.caught/slices.rejections
    slices['rule_recall'] = slices.rule_caught/slices.rejections
    ci = interval(daily.savings_crc)
    base = dict(capacity=K,inspection_crc=FEE,recovery=RECOVERY,fixed_daily_crc=FIXED)
    policy = dict(**base,ci_crc=ci,uninspected_loss_crc=int((x.value_crc*y).sum()),
                  bootstrap_reps=REPS,block_days=BLOCK)
    capacity = []
    for k in range(1,31):
        caught = int(y[ranks['boost']<=k].sum())
        c = round(costs(x,ranks['boost'],k=k).sum())
        ref = round(costs(x,ranks['rule'],k=k,fixed=0).sum())
        capacity.append(dict(k=k,caught=caught,recall=caught/int(y.sum()),
                             cost_crc=c,rule_cost_crc=ref,savings_crc=ref-c))
    sensitivity = []
    for recovery in [.25,.45,.65,.85]:
        for fee in [2000,4000,8000]:
            c = round(costs(x,ranks['boost'],fee=fee,recovery=recovery).sum())
            ref = round(costs(x,ranks['rule'],fixed=0,fee=fee,recovery=recovery).sum())
            sensitivity.append(dict(recovery=recovery,inspection_crc=fee,
                                    cost_crc=c,rule_cost_crc=ref,savings_crc=ref-c))
    latest = audit[audit.day==audit.day.max()].nsmallest(30,'boost_rank')
    queue = [dict(lot=f'VN-{row.lot:05d}',hub=row.hub,risk=row.boost_score,
             value_crc=row.value_crc,benefit_crc=round(row.boost_score*row.value_crc*RECOVERY-FEE),
             rank=row.boost_rank,selected=row.boost_rank<=K) for row in latest.itertuples()]
    r,p = curves['boost']
    curve = [dict(recall=r[i],precision=p[i]) for i in np.linspace(0,len(p)-1,151,dtype=int)]
    common = dict(dataset=dataset,models=models,slices=slices.to_dict('records'),
                  sensitivity=sensitivity,capacity=capacity)
    dash = dict(**common, test=splits['test'],assumptions=base,ci_crc=ci,
                daily=daily.to_dict('records'),queue=queue,curve=curve)
    limitations = [
        'Generated outcomes, prices and costs. Results are not forecasts or measured ROI.',
        'All outcomes are observed; selective inspection could hide labels in real data.',
        'Fixed recovery fraction, equal review effort, pooled staff and one daily batch.',
        'Intervals condition on one fitted model, one simulated year and fixed assumptions.',
        'Commercial quality only. Never substitute this ranking for required controls.']
    result = dict(**common,split=splits,policy=policy,limitations=limitations)
    result.update(diagnostic_tables(x,scores,ranks,amounts))
    result['shift'] = shift_report(train,cal,x)
    return result,dash,audit,curves


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--database',type=Path,help='Optional new SQLite file for exploration')
    opt = ap.parse_args()
    if opt.database and opt.database.exists():
        ap.error('Choose a new path; existing databases are not overwritten.')
    OUT.mkdir(exist_ok=True)
    with threadpool_limits(limits=1):
        df = aggregate(generate(), opt.database or ':memory:')
        result,dash,audit,curves = calculate(df)
    for name,obj in [('results',result),('dashboard',dash)]:
        (OUT/f'{name}.json').write_text(json.dumps(obj, indent=2, allow_nan=False)+'\n')
    for key in ['daily','models','slices','capacity','sensitivity','queue']:
        pd.DataFrame(dash[key]).to_csv(OUT/f'{key}.csv',index=False)
    for key in ['shift','ablation','calibration']:
        pd.DataFrame(result[key]).to_csv(OUT/f'{key}.csv',index=False)
    audit.to_csv(OUT/'audit.csv',index=False,float_format='%.10f')
    print(json.dumps({k:result[k] for k in ['dataset','split','models','policy','slices']},indent=2))
    from .figures import draw
    draw(OUT/'figures',dash,curves)


if __name__ == '__main__':
    main()
