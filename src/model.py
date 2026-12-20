"""Temporal holdout and separate prediction and decision objectives."""
import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression

from sklearn.preprocessing import OneHotEncoder, StandardScaler

from .simulate import SEED

K, FEE, RECOVERY, FIXED = 12, 4000, .65, 12000
REPS, BLOCK = 2000, 7
NUM = ['travel_min','delay_min','damaged','peak','avg_delta','span','elevated','trend','burden']
CAT = ['hub','commodity']
NAMES = dict(rule='Peak deviation', logistic='Logistic regression', boost='Histogram gradient boosting')


def split(x):
    train = x[x.day <= '2025-08-08']
    cal = x[x.day.between('2025-08-12', '2025-10-10')]
    test = x[x.day >= '2025-10-14']
    if not (train.label_day.max() < cal.day.min() and cal.label_day.max() < test.day.min()):
        raise ValueError('Training or calibration labels not available before next window')
    return train, cal, test


def score(train, cal, test):
    enc = ColumnTransformer([
        ('numeric', StandardScaler(), NUM),
        ('categorical', OneHotEncoder(drop='first', sparse_output=False), CAT)])
    a = enc.fit_transform(train[NUM+CAT])
    b = enc.transform(cal[NUM+CAT])
    c = enc.transform(test[NUM+CAT])
    candidates = {
        'logistic': LogisticRegression(max_iter=1000),
        'boost': HistGradientBoostingClassifier(max_iter=120, learning_rate=.07,
            max_leaf_nodes=15, min_samples_leaf=60, l2_regularization=2.,
            early_stopping=False, random_state=SEED)}
    scores = {'rule': test.peak.to_numpy()}
    for name, estimator in candidates.items():
        estimator.fit(a, train.rejected)
        calibrator = LogisticRegression(C=1e6)
        calibrator.fit(estimator.decision_function(b)[:, None], cal.rejected)
        scores[name] = calibrator.predict_proba(estimator.decision_function(c)[:, None])[:, 1]
    return scores


def rank(x, score, rule=False):
    """Daily full-utilization quota; lot ID breaks ties, never test outcomes."""
    key = score if rule else score * x.value_crc.to_numpy() * RECOVERY - FEE
    order = x[['day','lot']].assign(priority=key).sort_values(
        ['day','priority','lot'], ascending=[True,False,True])
    ranks = (order.groupby('day').cumcount()+1).reindex(x.index).to_numpy()
    return ranks


def costs(x, ranks, k=K, fee=FEE, recovery=RECOVERY, fixed=FIXED):
    if not 0 <= recovery <= 1 or k < 0 or int(k) != k:
        raise ValueError('Invalid scenario')
    selected = ranks <= k
    loss = (x.value_crc*x.rejected).to_numpy()
    # Equal overhead per hub/day, then divide among all lots there.
    hubs = x.groupby('day').hub.transform('nunique').to_numpy()
    n = x.groupby(['day','hub']).transform('size').to_numpy()
    return loss*(1-recovery*selected) + fee*selected + fixed/(hubs*n)


def interval(day_savings, block=BLOCK, reps=REPS, seed=SEED+1):
    """Paired circular moving blocks, preserving the comparison on each day."""
    n = len(day_savings)
    starts = np.random.default_rng(seed).integers(0,n,(reps,(n+block-1)//block))
    indices = (starts[:,:,None]+np.arange(block)).reshape(reps,-1)[:,:n] % n
    totals = np.asarray(day_savings)[indices].sum(axis=1)
    return np.rint(np.quantile(totals,[.025,.975])).astype(int).tolist()
