"""Synthetic fixtures for C11's recorded-rotation schedule builder; no NBA data, no model skill claim."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from analysis.c11_oracle import actual_schedule
from analysis.c01_core import ContractError

IDS=[str(i) for i in range(1,11)]   # players 1-5 home bench+starters, 6-10 away (five each: no bench, so lineups are fixed)
REF={'game_id':'g1','home':'H','away':'A','captured_player_ids':[*IDS,'11','12'],'captured_sides':[0]*5+[1]*5+[0,1]}

def stints(extra=()):
    rows=[]
    for team,players in (('H',IDS[:5]),('A',IDS[5:])):
        for p in players:rows.append({'game_id':'g1','team':team,'player':p,'start_t':0.0,'end_t':2880.0})
    return pd.DataFrame(rows+list(extra))

def swap(frame):
    """Home player 5 leaves at t=1000.4 for bench player 11 (a real mid-second substitution)."""
    f=frame.copy();i=f.index[(f.team=='H')&(f.player=='5')][0];f.loc[i,'end_t']=1000.4
    return pd.concat([f,pd.DataFrame([{'game_id':'g1','team':'H','player':'11','start_t':1000.4,'end_t':2880.0}])],ignore_index=True)

class RecordedSchedule(unittest.TestCase):
    def test_valid_substitution_lands_on_the_following_second(self):
        table,minutes=actual_schedule(REF,swap(stints()))
        index={p:i for i,p in enumerate(REF['captured_player_ids'])}
        self.assertTrue((np.sort(table[0,1000])==np.sort([index[p] for p in ('1','2','3','4','5')])).all())  # old five still on at second 1000
        self.assertTrue((np.sort(table[0,1001])==np.sort([index[p] for p in ('1','2','3','4','11')])).all())
        self.assertAlmostEqual(minutes[index['5']],1001/60);self.assertAlmostEqual(minutes[index['11']],(2880-1001)/60)
        self.assertAlmostEqual(minutes.sum(),480.0)   # 240 minutes per team: exact seconds identity

    def test_second_without_five_players_fails_closed(self):
        broken=stints();broken.loc[broken.index[0],'end_t']=1500.0   # one home player vanishes with no replacement
        with self.assertRaises(ContractError):actual_schedule(REF,broken)

    def test_unmappable_recorded_player_fails_closed(self):
        with self.assertRaises(ContractError):actual_schedule(REF,swap(stints()).assign(player=lambda f:f.player.replace('11','99')))

    def test_overlapping_stints_fail_closed(self):
        bad=stints([{'game_id':'g1','team':'H','player':'1','start_t':100.0,'end_t':200.0}])
        with self.assertRaises(ContractError):actual_schedule(REF,bad)

    def test_player_on_wrong_side_fails_closed(self):
        ref={**REF,'captured_sides':[1]+[0]*4+[1]*5+[0,1]}
        with self.assertRaises(ContractError):actual_schedule(ref,stints())

if __name__=='__main__':unittest.main()
