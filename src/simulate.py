"""Reproducible fictional arrivals. No enterprise records or external services."""
from pathlib import Path
import sqlite3

import numpy as np
import pandas as pd
from scipy.special import expit

ROOT = Path(__file__).resolve().parents[1]
SEED = 731
HUBS = np.array(['Heredia', 'Alajuela', 'Cartago'])


def generate(seed=SEED, days=365, batch=100, *, stress=False,
             start_date="2025-01-01", id_offset=0):
    """Defaults exactly reproduce v1. Stress is a deliberately harder synthetic regime.

    Extra delay at Alajuela affects journey time as well as the outcome.
    Cartago gets a persistent thermal deviation, and all hubs incur greater
    sensitivity to repeated excursions. No assumption is calibrated from field data.
    """
    rng = np.random.default_rng(seed)
    n = batch * days
    ids = np.arange(1, n + 1) + id_offset
    d = np.repeat(np.arange(days), batch)
    dates = pd.date_range(start_date, periods=days+3).strftime('%Y-%m-%d').to_numpy()
    hub = rng.choice(3, n, p=[.40, .34, .26])
    crop = rng.choice(3, n, p=[.33, .41, .26])
    target = np.array([4., 6., 8.])[crop]
    price = np.array([215000, 135000, 170000])[crop]
    value = 100 * np.clip(np.rint(price * rng.lognormal(0, .42, n)/100), 500, 5500).astype(int)
    # Shared day shocks and a gradual late-year change in traffic.
    shock = rng.normal(size=days)[d] + .45 * np.sin(d * (2*np.pi/365))
    shift = np.clip((d - 250)/75, 0, 1)
    delay = np.maximum(0, rng.normal(14 + 8*shock + 12*shift, 21, n)).astype(int)
    if stress:
        delay += 25 * (hub == 1)
    travel = rng.integers(65, 300, n) + delay + 30*hub
    damaged = rng.binomial(1, .075 + .025*(crop == 0) + .025*shift)
    drift = rng.normal(.08 + .24*shock + .003*delay + .18*shift, .62)
    if stress:
        drift += .65 * (hub == 2)
    pulse = rng.binomial(1, .21, n) * rng.uniform(1, 4.5, n)
    start = rng.integers(0, 11, n)
    width = rng.integers(1, 10, n)
    step = np.arange(12)
    active = (step >= start[:, None]) & (step < (start+width)[:, None])
    temp = np.round((target+drift)[:, None] + rng.normal(0, .30, (n, 12))
                    + active*pulse[:, None], 2)
    elevated = ((temp-target[:, None]) > 1.5).sum(axis=1)
    # All outcomes observed after a 72-hour delay, regardless of ranking.
    logit = (-3.72 + 1.5*damaged + .65*(delay >= 38) + .32*(travel > 260)
             + .40*(crop == 0) + .19*(hub == 1) + .13*shock
             + .20*elevated + 1.4*((elevated >= 4) & (delay >= 26))
             + 1.2*((travel > 215) & (damaged == 1)) + .17*shift)
    if stress:
        logit += .45 * (elevated >= 4)
    y = rng.binomial(1, expit(logit))
    lots = pd.DataFrame(dict(lot=ids, day=dates[d], hub=HUBS[hub],
                            commodity=np.array(['berries', 'greens', 'stonefruit'])[crop],
                            target_c=target, travel_min=travel, delay_min=delay,
                            damaged=damaged, value_crc=value))
    lots.attrs["seed"] = seed
    sensors = pd.DataFrame(dict(lot=np.repeat(ids,12), offset_min=np.tile(step*5-60,n),
                                temp_c=temp.ravel()))
    labels = pd.DataFrame(dict(lot=ids, label_day=dates[d+3], rejected=y))
    return lots, sensors, labels


def load(con, tables):
    con.executescript((ROOT/'sql/schema.sql').read_text())
    with con:
        for table, df in zip(('lots','telemetry','outcomes'), tables, strict=True):
            marks = ','.join('?'*len(df.columns))
            con.executemany(f'INSERT INTO {table} VALUES ({marks})',
                            df.itertuples(index=False, name=None))
        invalid = con.execute("""
            SELECT l.lot FROM lots l LEFT JOIN outcomes o USING(lot)
            LEFT JOIN telemetry t USING(lot)
            GROUP BY l.lot
            HAVING COUNT(t.offset_min) != 12 OR o.label_day IS NOT date(l.day,'+3 days')
            LIMIT 1""").fetchone()
        if invalid:
            raise ValueError(f'Incomplete telemetry or invalid label timing for lot {invalid[0]}')
    con.executescript((ROOT/'sql/features.sql').read_text())


def aggregate(tables, db=':memory:'):
    con = sqlite3.connect(db)
    try:
        load(con, tables)
        frame = pd.read_sql_query('''SELECT p.*, o.label_day, o.rejected
             FROM predictors p JOIN outcomes o USING(lot) ORDER BY lot''', con)
        frame.attrs["seed"] = tables[0].attrs.get("seed")
        return frame
    finally:
        con.close()
