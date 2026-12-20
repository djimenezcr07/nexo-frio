"""Post-hoc audits: do not select models, capacities or thresholds here."""
import numpy as np
import pandas as pd

from .model import FIXED,K,RECOVERY,NUM,rank,costs,interval


def shift_report(train,cal,test):
    """Raw mean shifts expressed in units of training standard deviation."""
    report = []
    for feature in NUM + ['value_crc','rejected']:
        sd = train[feature].std(ddof=0)
        shift = test[feature].mean() - train[feature].mean()
        report.append(dict(feature=feature,train_mean=train[feature].mean(),
                           calibration_mean=cal[feature].mean(),test_mean=test[feature].mean(),
                           standardized_shift=shift/sd if sd else None))
    return report


def diagnostic_tables(test,scores,ranks,amounts):
    calibration, ablation = [], []
    for model in ('logistic','boost'):
        p = scores[model]
        # Equal-count bins, ordered by probability, then ID (database output order).
        for decile,idx in enumerate(np.array_split(np.argsort(p,kind='stable'),10),start=1):
            calibration.append(dict(model=model,decile=decile,lots=len(idx),
                predicted=p[idx].mean(),observed=test.rejected.iloc[idx].mean()))
        for objective,r in [('risk',rank(test,p,rule=True)),('value',ranks[model])]:
            cost = costs(test,r)
            selected = r <= K
            ablation.append(dict(model=model,ranking=objective,
                inspections=int(selected.sum()),caught=int(test.rejected[selected].sum()),
                cost_crc=round(cost.sum()),savings_crc=round((amounts['rule']-cost).sum())))
    # Hold generated outcomes fixed. A fee paid by both strategies cancels;
    # the incremental fixed cost and recovery fraction need separate stress tests.
    days = test.day.nunique()
    gross = sum(amounts['rule'] - amounts['boost']) + days*FIXED
    differential = pd.Series(amounts['logistic']-amounts['boost']).groupby(
        test.day.to_numpy()).sum()
    economics = dict(break_even_daily_overhead_crc=round(gross/days),
                     break_even_recovery=days*FIXED*RECOVERY/gross if gross > 0 else None,
                     savings_vs_logistic_crc=round(differential.sum()),
                     ci_vs_logistic_crc=interval(differential))
    return dict(calibration=calibration,ablation=ablation,economics=economics)
