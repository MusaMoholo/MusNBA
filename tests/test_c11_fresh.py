"""Synthetic fixtures for C11's replay harness refusals; no NBA data, no skill claim."""
import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from analysis import c11_fresh as fr
from analysis.c01_core import ContractError
ROOT=Path(__file__).resolve().parents[1]

class Predictor:
    training_through='2026-11-22'
    def draw(self,f,W,rng,training=False):
        if not training and (f.date_et<=self.training_through).any():raise ContractError('future mean/calibration input')
        return np.full((W,len(f)),240/len(f))

class ReplayRefusals(unittest.TestCase):
    def capture(self,directory,n=10):
        path=Path(directory)/'capture.npz';np.savez(path,minutes=np.full((4,n,5),48/n*5/5),side=np.array([0]*(n//2)+[1]*(n-n//2)),player_ids=np.array([str(i) for i in range(n)]));return {'capture':str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path)}

    def rows(self,date,skip=None,n=10):
        ids=[str(i) for i in range(n) if str(i)!=skip];return pd.DataFrame({'game_id':'g','player':ids,'date_et':date,'alloc':1.})

    def test_captured_player_without_feature_rows_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            ref=self.capture(tmp)
            with self.assertRaises(ContractError):fr.minute_draws('g',ref,self.rows('2026-12-01',skip='3'),Predictor())

    def test_game_dated_on_or_before_the_refit_cutoff_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            ref=self.capture(tmp)
            with self.assertRaises(ContractError):fr.minute_draws('g',ref,self.rows('2026-11-20'),Predictor())

    def test_complete_rows_after_the_cutoff_are_drawn_per_side(self):
        with tempfile.TemporaryDirectory() as tmp:
            ref=self.capture(tmp);native,learned=fr.minute_draws('g',ref,self.rows('2026-12-01'),Predictor())
        self.assertEqual(native.shape,learned.shape)
        self.assertEqual(learned.shape,(4,10))

if __name__=='__main__':unittest.main()
