"""Pre-decision CSV intake with per-lot quarantine, no labels or model needed.

Run python -m src.intake --help. Inputs use the lots and telemetry schema
from data/README.md. A missing/ambiguous shipment identifier is batch-fatal:
guessing the owner of a sensor row could silently mix two consignments.
Within a known lot, report one deterministic primary cause. No imputation.
"""
import argparse
from contextlib import closing
from pathlib import Path
import sqlite3

import numpy as np
import pandas as pd

from .simulate import ROOT

LOT_COLUMNS = ['lot', 'day', 'hub', 'commodity', 'target_c', 'travel_min',
               'delay_min', 'damaged', 'value_crc']
TEMP_COLUMNS = ['lot', 'offset_min', 'temp_c']
REASONS = {
    'off_grid': 'Lectura fuera de la ventana o del intervalo de cinco minutos.',
    'duplicate': 'Dos o más lecturas tienen el mismo minuto.',
    'invalid': 'La temperatura no es un número válido y finito.',
    'missing': 'Faltan una o más lecturas de las doce requeridas.',
}


def integer_key(values):
    ids = pd.to_numeric(values, errors='coerce')
    if not (ids.notna() & (ids > 0) & (ids < 2**53) & (ids % 1 == 0)).all():
        raise ValueError('Missing, unsafe or non-integral identifier; reconcile batch')
    return ids.astype('int64')


def screen(lots, telemetry):
    """Return complete SQL predictors and manual-review ledger. Ignore labels."""
    lots = lots[LOT_COLUMNS].copy()
    telemetry = telemetry[TEMP_COLUMNS].copy()
    lots['lot'], telemetry['lot'] = map(integer_key, (lots.lot, telemetry.lot))
    if lots.empty or not lots.lot.is_unique:
        raise ValueError('Expected a nonempty manifest of unique lots')
    if not telemetry.lot.isin(lots.lot).all():
        raise ValueError('Unknown telemetry lot; reconcile manifest first')
    for col in ('target_c', 'travel_min', 'delay_min', 'damaged', 'value_crc'):
        vals = pd.to_numeric(lots[col], errors='coerce')
        if not np.isfinite(vals).all() or (col != 'target_c' and (vals % 1 != 0).any()):
            raise ValueError('Invalid lot field: ' + col)
        lots[col] = vals
    dates = pd.to_datetime(lots.day, format='%Y-%m-%d', errors='coerce')
    if dates.isna().any() or (dates.dt.strftime('%Y-%m-%d') != lots.day).any():
        raise ValueError('Expected valid ISO dates')
    for col in ('offset_min', 'temp_c'):
        telemetry[col] = pd.to_numeric(telemetry[col], errors='coerce')
    with closing(sqlite3.connect(':memory:')) as db:
        db.executescript((ROOT/'sql/schema.sql').read_text())
        lots.to_sql('raw_lots', db, index=False)
        telemetry.to_sql('raw_temp', db, index=False)
        db.executescript((ROOT/'sql/intake.sql').read_text())
        # Enforce all manifest constraints, including those on quarantined lots.
        db.execute('INSERT INTO lots SELECT * FROM raw_lots')
        db.execute('CREATE TEMP TABLE decision AS SELECT * FROM intake_status')
        db.execute("DELETE FROM lots WHERE lot IN (SELECT lot FROM decision WHERE code != 'ok')")
        db.execute("""INSERT INTO telemetry
                      SELECT r.lot,r.offset_min,r.temp_c FROM raw_temp r JOIN lots USING(lot)""")
        db.executescript((ROOT/'sql/features.sql').read_text())
        eligible = pd.read_sql_query('SELECT * FROM predictors ORDER BY lot', db)
        manual = pd.read_sql_query(
            "SELECT * FROM decision WHERE code!='ok' ORDER BY lot", db)
    manual['reason'] = manual.code.map(REASONS)
    if len(eligible) + len(manual) != len(lots):
        raise RuntimeError('Intake did not reconcile to the manifest')
    return eligible, manual


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--lots', required=True, type=Path)
    p.add_argument('--telemetry', required=True, type=Path)
    p.add_argument('--out', required=True, type=Path, help='Fresh output directory')
    options = p.parse_args()
    a, b = screen(pd.read_csv(options.lots), pd.read_csv(options.telemetry))
    options.out.mkdir(parents=True, exist_ok=False)
    a.to_csv(options.out/'predictors.csv', index=False)
    b.to_csv(options.out/'manual.csv', index=False)
    print(f'{len(a)} eligible, {len(b)} for manual review. No release decision.')


if __name__ == '__main__':
    main()
