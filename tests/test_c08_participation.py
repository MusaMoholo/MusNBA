"""Synthetic boundary checks; no real rows committed."""
import unittest
import numpy as np
import pandas as pd
from analysis.c08_data import feature
from analysis.c01_core import ContractError
from scripts.a1_availability_cohort import participation, prior_membership
from analysis.c08_core import conditional, binary_scores
from itertools import product

class Boundary(unittest.TestCase):
    def test_future_history_rejected(self):
        with self.assertRaises(ContractError):feature([{'date_et':'2026-01-22'}],'2026-01-22','1',8,'2026-01-21')
    def test_dnp_positive_fault(self):
        with self.assertRaises(ValueError):participation(pd.DataFrame({'did_not_play':[True],'minutes':[3.]}))
    def test_unknown_not_absent(self):
        y=participation(pd.DataFrame({'did_not_play':[True,False,None],'minutes':[np.nan,12.,np.nan]}))
        self.assertEqual(y.iloc[0],0);self.assertEqual(y.iloc[1],1);self.assertTrue(np.isnan(y.iloc[2]))
    def test_future_team_does_not_change_membership(self):
        f=pd.DataFrame({'day':['2026-01-01','2026-01-23'],'player':['p','p'],'team':['a','b']})
        m,_=prior_membership(f,'2026-01-22');self.assertEqual(m.iloc[0].team,'a')
        f.loc[1,'team']='c';n,_=prior_membership(f,'2026-01-22');pd.testing.assert_frame_equal(m,n)
    def test_exact_conditional_law(self):
        p=np.array([.2,.3,.4,.5,.6,.7]);mass=0.;marg=np.zeros(6)
        for x in product([0,1],repeat=6):
            x=np.array(x);w=np.prod(np.where(x,p,1-p))
            if x.sum()>=5:mass+=w;marg+=w*x
        a,q,z=conditional(p,20000,np.random.default_rng(3))
        np.testing.assert_allclose(q,marg/mass,atol=1e-14);self.assertAlmostEqual(z,mass)
        self.assertTrue((a.sum(1)>=5).all());np.testing.assert_allclose(a.mean(0),q,atol=.015)
    def test_zero_legal_mass_fault(self):
        with self.assertRaises(ContractError):conditional(np.zeros(8),10,np.random.default_rng(0))
    def test_unknown_truth_fault(self):
        with self.assertRaises(ContractError):binary_scores([.5],[np.nan])

if __name__=='__main__':unittest.main()
