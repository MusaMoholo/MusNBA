import unittest
import numpy as np
import pandas as pd
from types import SimpleNamespace
from analysis.c09_runtime import attached
from analysis.c09_core import History,check,count_law,COLS
from analysis.c09_data import supported
from analysis.c01_core import ContractError

class Boundary(unittest.TestCase):
    def test_future_and_same_day(self):
        h=History({'through':'2025-01-01','pools':{}})
        for day in ('2024-12-31','2025-01-01'):
            with self.assertRaises(ContractError):h.counts(day,[0],['a'],['b'])
        np.testing.assert_array_equal(h.counts('2025-01-02',[0],['a'],['b']),np.zeros((1,12)))
    def test_probability_fault(self):
        check([[.5,.49,.01]])
        for p in ([[1,0,0]],[[.5,.5,.1]],[[np.nan,.5,.5]]):
            with self.assertRaises(ContractError):check(p)
    def test_source_mapping_fault(self):
        row=dict(game_id='g',end_type='shot',actor='a',made=True,and_one=False,zone='above3',points=3,value=3,ftm=0,fta=0,heave=False,x=25,y=25,**{f'off_{i}':str(i) for i in range(1,6)})
        row['off_1']='a';q,a=supported(pd.DataFrame([row]));self.assertEqual(q.y.tolist(),[1]);self.assertEqual(q.zone.tolist(),[4])
        row['points']=2;q,a=supported(pd.DataFrame([row]));self.assertTrue(q.empty);self.assertEqual(a['identity_unsupported'],1)
        row['points']=3;row['actor']='missing';self.assertTrue(supported(pd.DataFrame([row]))[0].empty)
    def test_count_prior(self):
        p=count_law(np.zeros((2,len(COLS))));check(p);np.testing.assert_allclose(p[0],[1/2.02,1/2.02,.02/2.02])
    def test_adapter_probability_fault_and_restore(self):
        original=lambda *args:'unchanged';e=SimpleNamespace(_five=original,_actor=original,m=SimpleNamespace(predict=original));g=SimpleNamespace(day='2026-01-01');view=SimpleNamespace(features=lambda c,n:np.zeros((n,len(COLS))));p=SimpleNamespace(meta={'training_through':'2025-12-31'},predict=lambda x:np.array([[1.,0.,0.]]))
        with self.assertRaises(ContractError):
            with attached(e,g,view,p):
                self.assertEqual(e.m.predict('event',{},1),'unchanged');e.m.predict('shot_result',{},1)
        self.assertIs(e.m.predict,original);self.assertIs(e._five,original)

if __name__=='__main__':unittest.main()
