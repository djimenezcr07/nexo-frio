"""End-to-end assertions on the shipped simulation and independent edge cases."""
import json
import sqlite3
import unittest

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from src.run import calculate
from src.simulate import generate, aggregate
from src.model import (K, FEE, FIXED, RECOVERY, NUM, CAT, NAMES,
                       costs, rank, score, split, interval)


class RelationalTests(unittest.TestCase):
    def setUp(self):
        self.lots,self.temp,self.labels = generate(days=3,batch=12)

    def test_reject_incomplete_series(self):
        with self.assertRaises(ValueError):
            aggregate((self.lots,self.temp.iloc[1:],self.labels))

    def test_reject_future_and_duplicate_reading(self):
        for t in (0,-5):
            self.temp.loc[0,'offset_min'] = t
            with self.assertRaises(sqlite3.IntegrityError):
                aggregate((self.lots,self.temp,self.labels))

    def test_reject_bad_foreign_key(self):
        self.temp.loc[0,'lot'] = 999
        with self.assertRaises(sqlite3.IntegrityError):
            aggregate((self.lots,self.temp,self.labels))

    def test_label_timing(self):
        self.labels.loc[0,'label_day'] = self.lots.day.iloc[0]
        with self.assertRaises(ValueError):
            aggregate((self.lots,self.temp,self.labels))

    def test_sql_aggregates(self):
        self.temp.loc[self.temp.lot==1,'temp_c'] = self.lots.target_c.iloc[0] + np.arange(12)
        x = aggregate((self.lots,self.temp,self.labels)).iloc[0]
        self.assertEqual((x.peak,x.span,x.elevated,x.burden,x.trend),(11,11,10,330,6))

    def test_generator_replay(self):
        self.assertEqual(aggregate(generate(101,3,12)).attrs["seed"],101)
        for a,b in zip((self.lots,self.temp,self.labels),generate(days=3,batch=12),strict=True):
            pd.testing.assert_frame_equal(a,b)


class DecisionTests(unittest.TestCase):
    def test_stable_ties_and_value_priority(self):
        x = pd.DataFrame(dict(lot=[3,1,2],day=['A']*3,value_crc=[200,100,100]))
        np.testing.assert_array_equal(rank(x,np.array([.45,.8,.8])),[1,2,3])

    def test_cost_hand_calculation(self):
        x = pd.DataFrame(dict(day=['D']*3,hub=['A','A','B'],value_crc=[800,40,100],
                              rejected=[1,0,1]))
        np.testing.assert_allclose(costs(x,np.array([1,2,3]),2,10,.5,80),[430,30,140])

    def test_bootstrap_constant_and_repeatability(self):
        self.assertEqual(interval([7]*79),[553,553])
        self.assertEqual(interval(np.arange(79)),interval(np.arange(79)))


class IntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.frame = aggregate(generate())
        with threadpool_limits(limits=1):
            cls.result,cls.dashboard,cls.audit,_ = calculate(cls.frame)

    def test_split_and_embargo(self):
        a,b,c = split(self.frame)
        self.assertEqual([len(a),len(b),len(c)],[22000,6000,7900])
        self.assertLess(a.label_day.max(),b.day.min())
        self.assertLess(b.label_day.max(),c.day.min())
        self.assertFalse(set(NUM+CAT)&{'rejected','label_day','value_crc','day','lot'})

    def test_scores_blind_to_test_outcomes_and_values(self):
        a,b,c = split(self.frame)
        with threadpool_limits(limits=1):
            counterfactual = score(a,b,c.drop(columns=['rejected','label_day','value_crc']))
        for name,values in counterfactual.items():
            np.testing.assert_allclose(values,self.audit[name+'_score'])

    def test_daily_capacity_and_cost_identity(self):
        x = self.audit
        for row in self.result['models']:
            name = row['id']
            selected = x[name+'_rank'] <= K
            self.assertTrue((selected.groupby(x.day).sum()==K).all())
            self.assertEqual(row['caught'],int(x.rejected[selected].sum()))
            values = x.value_crc*x.rejected
            cost = (values.sum()-RECOVERY*values[selected].sum()
                    + FEE*selected.sum() + (0 if name=='rule' else FIXED*79))
            self.assertEqual(row['cost_crc'],round(cost))

    def test_rollups_match(self):
        ref = self.result['models'][2]['savings_crc']
        for key in ['slices','daily']:
            self.assertEqual(sum(row['savings_crc'] for row in self.dashboard[key]),ref)
        base = next(row for row in self.result['capacity'] if row['k']==K)
        self.assertEqual(base['savings_crc'],ref)
        matched = [r['savings_crc'] for r in self.result['sensitivity'] if r['recovery']==RECOVERY]
        self.assertEqual(matched,[ref]*3)

    def test_queue_and_serialization(self):
        json.dumps([self.result,self.dashboard],allow_nan=False)
        q = self.dashboard['queue']
        self.assertEqual(len(q),30)
        self.assertEqual(sum(row['selected'] for row in q),K)
        self.assertTrue(all(a['benefit_crc']>=b['benefit_crc'] for a,b in zip(q,q[1:])))

    def test_reference_holdout(self):
        self.assertEqual(self.result['split']['test']['rejections'],910)
        self.assertEqual(list(NAMES),[row['id'] for row in self.result['models']])
        self.assertTrue(all(row['inspections']==948 for row in self.result['models']))


if __name__ == '__main__':
    unittest.main()
