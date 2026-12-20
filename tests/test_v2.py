"""Independent accounting checks, data quarantine and stress replay."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np
import pandas as pd

from src.simulate import aggregate, generate, ROOT
from src.intake import screen
from src.v2 import build, quality_demo, summarize
from src.model import K, FIXED, FEE, RECOVERY


class IntakeTests(unittest.TestCase):
    def setUp(self):
        self.lots, self.temp, self.labels = generate(days=1, batch=6)

    def test_intake_matches_strict_view_without_using_labels(self):
        ok, manual = screen(self.lots, self.temp.sample(frac=1, random_state=18))
        self.assertTrue(manual.empty)
        expected = aggregate((self.lots, self.temp, self.labels))
        pd.testing.assert_frame_equal(ok, expected.drop(columns=['rejected','label_day']))
        self.assertNotIn('rejected', ok.columns)

    def test_neither_malformed_values_nor_empty_series_stop_neighbors(self):
        self.temp.loc[1, 'temp_c'] = np.inf
        self.temp.loc[12, 'temp_c'] = np.nan
        self.temp.loc[24, 'offset_min'] = -59
        self.temp.loc[36, 'offset_min'] = -5  # duplicate & missing despite 12 rows
        sensors = self.temp[self.temp.lot != 5]
        ok, manual = screen(self.lots, sensors)
        self.assertEqual(list(ok.lot), [6])
        self.assertEqual(list(manual.code), ['invalid','invalid','off_grid','duplicate','missing'])
        self.assertEqual(manual.iloc[-1].readings, 0)
        self.assertEqual(manual.reason.notna().sum(), 5)

    def test_no_valid_rows_is_not_silent_success(self):
        ok, manual = screen(self.lots, self.temp.iloc[:0])
        self.assertTrue(ok.empty)
        self.assertEqual(set(manual.lot),set(self.lots.lot))
        self.assertTrue(manual.code.eq('missing').all())

    def test_unassignable_sensor_or_manifest_key_fails_batch(self):
        for key in [None, 1.2, -5, 999]:
            sensors = self.temp.astype({'lot':float})
            sensors.loc[0,'lot'] = key
            with self.assertRaises(ValueError):
                screen(self.lots, sensors)
        with self.assertRaises(ValueError):
            screen(pd.concat([self.lots, self.lots.iloc[:1]]), self.temp)

    def test_lot_28601_regression(self):
        lots,t,_ = generate(days=1,batch=100,id_offset=28600)
        valid, manual = screen(lots, t.iloc[1:])
        self.assertEqual((len(valid), list(manual.lot)), (99,[28601]))
        self.assertNotIn(28601, valid.lot.to_list())

    def test_csv_cli_round_trip(self):
        with tempfile.TemporaryDirectory() as dr:
            dest = Path(dr)
            report, lots, temp, expected, manual = quality_demo()
            lots.to_csv(dest/'lots.csv', index=False)
            temp.to_csv(dest/'readings.csv', index=False)
            cmd = [sys.executable, '-m','src.intake','--lots',str(dest/'lots.csv'),
                   '--telemetry',str(dest/'readings.csv'),'--out',str(dest/'result')]
            subprocess.run(cmd, cwd=ROOT, capture_output=True, check=True)
            pd.testing.assert_frame_equal(expected, pd.read_csv(dest/'result'/'predictors.csv'))
            pd.testing.assert_frame_equal(manual, pd.read_csv(dest/'result'/'manual.csv'))
            self.assertEqual(report['eligible_lots'],97)
            self.assertNotEqual(subprocess.run(cmd,cwd=ROOT,capture_output=True).returncode,0)


class ReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result, cls.tables = build()

    def test_shift_before_outcomes_and_reproducibility(self):
        options = dict(seed=20261214, days=2, start_date='2026-01-04', id_offset=36500)
        original = generate(**options)
        stress = generate(**options,stress=True)
        for actual, repeated in zip(stress, generate(**options,stress=True), strict=True):
            pd.testing.assert_frame_equal(actual,repeated)
        alajuela = original[0].hub == 'Alajuela'
        cartago = original[0].hub == 'Cartago'
        np.testing.assert_array_equal(stress[0].delay_min - original[0].delay_min, 25*alajuela)
        # Cartago: other drivers stay constant. In Alajuela the delay also
        # contributes to cold deviation in the unchanged v1 thermal equation.
        delta = stress[1].temp_c.to_numpy()-original[1].temp_c.to_numpy()
        np.testing.assert_allclose(delta[cartago.to_numpy().repeat(12)], .65, atol=1e-8)

    def test_reference_snapshot_and_disjoint_out_of_time_window(self):
        a, b = self.result['scenarios']
        self.assertLess(a['end'], b['start'])
        self.assertEqual((a['rejections'],b['rejections']), (910,1151))
        self.assertEqual([(p['caught'],p['cost_crc']) for p in a['policies']],
                         [(207,149654680),(227,137612000),(373,121518755),(406,118977710)])
        self.assertEqual((b['savings_vs_challenger_crc'],b['inspections']), (17073445,948))
        self.assertEqual(self.tables['audit'].lot.nunique(),15800)
        json.dumps(self.result, allow_nan=False)

    def test_audit_rebuilds_each_cost_with_equal_quota_and_correct_denominators(self):
        audit = self.tables['audit']
        for sc in self.result['scenarios']:
            x = audit[audit.scenario==sc['id']]
            loss = x.rejected*x.value_crc
            for p in sc['policies']:
                selected = x[p['id']+'_rank'] <= K
                self.assertTrue(selected.groupby(x.day).sum().eq(K).all())
                n = int(selected.sum())
                hit = int(x.rejected[selected].sum())
                overhead = FIXED if p['id'] in ['boost','logistic'] else 0
                expected = (loss.sum()-RECOVERY*loss[selected].sum()+FEE*n
                            +overhead*x.day.nunique())
                self.assertEqual((p['caught'],p['cost_crc']), (hit,round(expected)))
                self.assertAlmostEqual(p['precision'], hit/n)
                self.assertAlmostEqual(p['recall'], hit/x.rejected.sum())
            for row in sc['capacity']:
                k = row['k']
                ref = loss[x.thermal_value_rank<=k].sum()
                ml = loss[x.boost_rank<=k].sum()
                self.assertEqual(row['savings_crc'],round((ml-ref)*RECOVERY - sc['days']*FIXED))
            self.assertEqual(sc['savings_vs_challenger_crc'], sc['capacity'][K-1]['savings_crc'])
            for series in ['daily','slices']:
                for field in ['lots', 'rejections', 'inspections']:
                    self.assertEqual(sum(d[field] for d in sc[series]), sc[field])
                self.assertEqual(sum(d['savings_crc'] for d in sc[series]), sc['savings_vs_challenger_crc'])
            self.assertEqual(len(sc['queue']), 100)
            self.assertEqual(sum(row['selected'] for row in sc['queue']), K)
            self.assertFalse(any('rejected' in row for row in sc['queue']))

    def test_challenger_without_labels_uses_numeric_lot_tiebreak(self):
        x = self.tables['audit']
        order = x.sort_values(['day','thermal_value_score','lot'], ascending=[True,False,True])
        np.testing.assert_array_equal(order.groupby('day').cumcount()+1,order.thermal_value_rank)
        np.testing.assert_allclose(order.thermal_value_score, order.value_crc*order.burden)

    def test_quality_batch_isolated_from_performance_and_scored(self):
        q = self.result['quality']
        ok, manual = self.tables['eligible'],self.tables['manual']
        self.assertEqual((q['total_lots'],q['eligible_lots'],q['scored_lots'],
                          q['manual_review_lots']), (100,97,97,3))
        self.assertEqual(set(manual.code), {'missing','off_grid','duplicate'})
        self.assertTrue(ok.risk.between(0,1).all())
        self.assertEqual(sorted(ok.boost_rank), list(range(1,98)))
        self.assertFalse(set(ok.lot) & set(manual.lot))
        self.assertFalse(set(self.tables['manifest'].lot) & set(self.tables['audit'].lot))

    def test_infeasible_quota_rejected(self):
        for k in [0,-1,1.5,101]:
            with self.assertRaises(ValueError):
                summarize(self.tables['audit'], {}, k)


if __name__ == '__main__':
    unittest.main()
