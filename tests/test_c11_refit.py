"""Synthetic fixtures for C11's dated minute-law refit boundary; no NBA data, no skill claim."""
import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from analysis import c11_refit as refit
from analysis.c04_core import COLS
from analysis.c01_core import ContractError

def synthetic(seed=7,last='2026-12-05'):
    """One synthetic nine-player team-game per day from 2024-06-01; minutes are noisy around a fixed allocation summing to 240."""
    rng=np.random.default_rng(seed);rows=[];alloc=np.array([34,32,30,28,26,24,22,20,24.])*240/240
    alloc=alloc*240/alloc.sum()
    for d,day in enumerate(pd.date_range('2024-06-01',last)):
        reg=np.clip(alloc+rng.normal(0,3,len(alloc)),0,48);reg=reg*240/reg.sum()
        for i in range(len(alloc)):
            row={c:float(rng.normal(20,5)) for c in COLS};row.update(alloc=float(alloc[i]),n_history=float(d),roster_n=9.,game_id=f'g{d}',team='T',player=f'p{i}',date_et=day.strftime('%Y-%m-%d'),reg=float(reg[i]),sec=float(reg[i]*60))
            rows.append(row)
    return pd.DataFrame(rows)

class DatedRefit(unittest.TestCase):
    def test_origins_follow_the_frozen_offsets(self):
        self.assertEqual(refit.origins('2025-12-31'),['2024-06-30','2025-06-30','2025-11-30'])   # C05's own origins
        self.assertEqual(refit.origins('2026-11-22'),['2025-05-22','2026-05-22','2026-10-22'])

    def test_cutoff_on_or_after_first_confirmation_game_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp,self.assertRaises(ContractError):refit.fit(synthetic(last='2026-11-30'),'2026-11-23',Path(tmp)/'out','2026-11-23')

    def test_rows_after_the_cutoff_cannot_change_the_fit(self):
        rows=synthetic();later=rows.copy();mask=later.date_et>'2026-11-22'
        later.loc[mask,'reg']=later.loc[mask,'reg'].iloc[::-1].to_numpy();later.loc[mask,'mean10']+=99
        with tempfile.TemporaryDirectory() as tmp:
            a=refit.fit(rows,'2026-11-22',Path(tmp)/'a');b=refit.fit(later,'2026-11-22',Path(tmp)/'b')
        self.assertEqual(a['hashes'],b['hashes'])       # future outcomes and features altered, artifacts identical
        self.assertTrue(0<=a['training_only_mixture_weight_A']<=1)

    def test_changing_a_row_before_the_cutoff_changes_the_fit(self):
        rows=synthetic();changed=rows.copy();mask=changed.date_et.between('2026-11-01','2026-11-20');changed.loc[mask,'reg']=changed.loc[mask,'reg']*0.9
        with tempfile.TemporaryDirectory() as tmp:
            a=refit.fit(rows,'2026-11-22',Path(tmp)/'a');b=refit.fit(changed,'2026-11-22',Path(tmp)/'b')
        self.assertNotEqual(a['hashes']['model.json'],b['hashes']['model.json'])   # the test can fail: the fit does read pre-cutoff rows

if __name__=='__main__':unittest.main()
