"""Version 2: locked stress replay, financial challenger and intake demonstration.

From the project root: python -m src.v2. Outputs are additive to the v1 release.
Both evaluations share the same fitted risk models and policy definitions.
Neither the field effectiveness of inspections nor the savings are measured.
"""
import os
os.environ.setdefault("LOKY_MAX_CPU_COUNT", "1")

import json
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from .simulate import ROOT, SEED, aggregate, generate
from .model import K, FIXED, FEE, RECOVERY, BLOCK, REPS, score, rank, split, interval
from .intake import screen

OUT = ROOT / 'outputs'
STRESS_SEED = 20261214
POLICIES = {
    'peak': 'Pico de temperatura sobre el objetivo',
    'thermal_value': 'Carga térmica × valor',
    'logistic': 'Regresión logística por valor',
    'boost': 'Boosting por valor',
}


def quality_demo():
    """A third synthetic batch for fault injection, not a performance metric."""
    lots, sensors, _ = generate(
        STRESS_SEED + 1, days=1, start_date='2026-03-24', id_offset=44400, stress=True)
    # One missing reading, a duplicate, and a timestamp at decision time.
    sensors = sensors.drop(index=0)
    sensors.loc[24, 'offset_min'] = 0
    sensors = pd.concat([sensors, sensors.loc[[12]]], ignore_index=True)
    eligible, manual = screen(lots, sensors)
    cases = [dict(lot=f'VN-{r.lot:05d}', hub=r.hub, reason=r.reason,
                  code=r.code, readings=r.readings) for r in manual.itertuples()]
    report = dict(date=lots.day.iloc[0], total_lots=len(lots),
                  eligible_lots=len(eligible), manual_review_lots=len(manual),
                  cases=cases, eligible_rate=len(eligible)/len(lots))
    return report, lots, sensors, eligible, manual


def decision_ranks(x, scores):
    """No labels required. No fitted coefficient in either baseline."""
    return {
        'peak': rank(x, scores['rule'], rule=True),
        'thermal_value': rank(x, (x.burden * x.value_crc).to_numpy(), rule=True),
        'logistic': rank(x, scores['logistic']),
        'boost': rank(x, scores['boost']),
    }


def summarize(x, ranks, k):
    """Vectorized equal-capacity replay. Operating overhead is per active day."""
    counts = x.groupby('day').size()
    if not (isinstance(k, int) and 1 <= k <= counts.min()):
        raise ValueError('Expected a feasible positive integer daily quota')
    y = x.rejected.to_numpy()
    loss = x.value_crc.to_numpy() * y
    policies = []
    for key, label in POLICIES.items():
        selected = ranks[key] <= k
        captured = int(loss[selected].sum())
        n = int(selected.sum())
        caught = int(y[selected].sum())
        fixed = 0 if key in ('peak', 'thermal_value') else FIXED
        total = int(loss.sum()) - captured*RECOVERY + n*FEE + fixed*len(counts)
        policies.append(dict(id=key, label=label, caught=caught,
                             inspections=n, cost_crc=round(total),
                             captured_value_crc=captured, precision=caught/n,
                             recall=caught/int(y.sum()) if y.sum() else None))
    return policies


def capacity_row(k, policies):
    rows = {r['id']: r for r in policies}
    pair = {}
    for key, prefix in [('boost', ''), ('thermal_value', 'challenger_')]:
        for field in ['caught', 'captured_value_crc', 'cost_crc']:
            pair[prefix + field] = rows[key][field]
    return dict(k=k, inspections=rows['boost']['inspections'], **pair,
                savings_crc=pair['challenger_cost_crc']-pair['cost_crc'])


def breakdown(audit, key):
    """Group the pooled decision; not a second allocation within a hub."""
    df = audit.copy()
    loss = df.value_crc * df.rejected
    # Overhead split equally between active sites each day, then within each site.
    shares = (df.groupby('day').hub.transform('nunique') *
              df.groupby(['day','hub']).lot.transform('size'))
    for policy, prefix, fixed in [('boost', '', FIXED), ('thermal_value', 'challenger_', 0)]:
        picked = df[policy + '_rank'] <= K
        df[prefix+'inspections'] = picked.astype(int)
        df[prefix+'caught'] = picked * df.rejected
        df[prefix+'cost_crc'] = loss*(1-RECOVERY*picked) + FEE*picked + fixed/shares
    df['rejections'] = df.rejected
    df['lots'] = 1
    totals = df.groupby(key)[['inspections', 'challenger_inspections', 'lots',
        'rejections', 'caught','challenger_caught', 'cost_crc','challenger_cost_crc']].sum()
    totals = totals.round().astype(int)
    totals['savings_crc'] = totals.challenger_cost_crc - totals.cost_crc
    return totals.reset_index().rename(columns={'day':'date'}).to_dict('records')


def scenario(name, title, x, scores, seed):
    blinded = x.drop(columns=['rejected', 'label_day'])
    ranks = decision_ranks(blinded, scores)
    audit = x[['day','lot','hub','commodity','value_crc','peak','burden','rejected']].copy()
    audit.insert(0, 'scenario', name)
    for key, values in ranks.items():
        audit[key+'_rank'] = values
    for key in ('logistic','boost'):
        audit[key+'_score'] = scores[key]
    audit['thermal_value_score'] = x.burden*x.value_crc
    policies = summarize(x, ranks, K)
    capacity = [capacity_row(k, summarize(x,ranks,k)) for k in range(1,31)]
    daily = breakdown(audit, 'day')
    slices = breakdown(audit, 'hub')
    savings = capacity[K-1]['savings_crc']
    challenger_cost = capacity[K-1]['challenger_cost_crc']
    if sum(d['savings_crc'] for d in daily) != savings:
        raise RuntimeError('Daily totals disagree with period totals')
    by_day = [d['savings_crc'] for d in daily]
    # The queue is a replay of decision-time fields only. No outcomes exported.
    latest = blinded.assign(risk=scores['boost'], position=ranks['boost'],
                            challenger_position=ranks['thermal_value'])
    latest = latest.loc[latest.day==latest.day.max()].sort_values('position')
    queue = [dict(lot=f'VN-{r.lot:05d}', hub=r.hub, rank=r.position,
                  challenger_rank=r.challenger_position, selected=r.position<=K,
                  risk=r.risk, value_crc=r.value_crc,
                  benefit_crc=round(r.risk*r.value_crc*RECOVERY - FEE),
                  delay_min=r.delay_min, travel_min=r.travel_min,
                  peak=round(r.peak, 4), burden=round(r.burden, 3),
                  damaged=r.damaged, commodity=r.commodity, elevated=r.elevated)
             for r in latest.itertuples()]
    return dict(id=name, name=title, seed=seed, start=x.day.min(), end=x.day.max(),
                days=len(daily), lots=len(x), rejections=int(x.rejected.sum()),
                inspections=K*len(daily), policies=policies, daily=daily,
                slices=slices, capacity=capacity, queue=queue,
                uninspected_loss_crc=int((x.rejected*x.value_crc).sum()),
                savings_vs_challenger_crc=savings,
                ci_vs_challenger_crc=interval(by_day),
                cost_reduction=savings/challenger_cost,
                days_lower_cost=sum(v>0 for v in by_day),
                days_higher_cost=sum(v<0 for v in by_day),
                days_equal_cost=sum(v==0 for v in by_day)), audit


def build():
    train, calibration, ref = split(aggregate(generate()))
    shifted = aggregate(generate(STRESS_SEED, days=79, start_date='2026-01-04',
                                 id_offset=36500, stress=True))
    quality, manifest, telemetry, eligible, manual = quality_demo()
    if not (ref.label_day.max() < shifted.day.min() and shifted.day.max() < quality['date']):
        raise RuntimeError('Expected ordered, disjoint evaluation windows')
    # One fit of each model and calibration layer, no evaluation labels passed.
    blind = pd.concat([ref, shifted, eligible], ignore_index=True).drop(
        columns=['label_day','rejected','value_crc'])
    with threadpool_limits(limits=1):
        scores = score(train, calibration, blind)
    result = dict(version='2.0', assumptions=dict(
        capacity=K, inspection_crc=FEE, recovery=RECOVERY, fixed_daily_crc=FIXED,
        block_days=BLOCK, bootstrap_reps=REPS, fitted_through=train.day.max(),
        calibrated_through=calibration.day.max()), scenarios=[], quality=quality)
    audits = []
    start = 0
    for key, title, x, seed in [
        ('reference', 'Referencia 2025', ref, SEED),
        ('shift', 'Cambio operativo 2026', shifted, STRESS_SEED)
    ]:
        subset = {m: arr[start:start+len(x)] for m, arr in scores.items()}
        summary, audit = scenario(key, title, x, subset, seed)
        result['scenarios'].append(summary)
        audits.append(audit)
        start += len(x)
    # Demonstrate that other lots can continue through actual scoring even when
    # exceptions occur. They get ranks for review, not a release designation.
    eligible['risk'] = scores['boost'][start:]
    eligible['boost_rank'] = rank(eligible, eligible.risk.to_numpy())
    quality['scored_lots'] = int(np.isfinite(eligible.risk).sum())
    return result, dict(audit=pd.concat(audits, ignore_index=True),
                        manifest=manifest, telemetry=telemetry,
                        eligible=eligible, manual=manual)


def main():
    result, tables = build()
    OUT.mkdir(parents=True, exist_ok=True)
    for name, frame in tables.items():
        frame.to_csv(OUT/f'v2_{name}.csv', index=False)
    (OUT/'v2.json').write_text(json.dumps(result, ensure_ascii=False,
                                allow_nan=False, indent=2)+'\n', encoding='utf-8')
    for case in result['scenarios']:
        print(case['id'], {p['id']: (p['caught'],p['cost_crc']) for p in case['policies']},
              case['savings_vs_challenger_crc'], case['ci_vs_challenger_crc'])
    print(result['quality'])


if __name__ == '__main__':
    main()
