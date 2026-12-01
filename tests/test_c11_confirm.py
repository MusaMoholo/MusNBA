"""Synthetic fixtures for C11's confirmation refusals and decision logic; no NBA data, no skill claim."""
import sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from analysis import c11_confirm as cf
from analysis.c01_core import ContractError

def synthetic(pts=-0.03,minutes=-0.08,team_shift=0.0,games=150,seed=3):
    """Paired scores: native, bridge and finalist C share game noise; C differs by the stated relative/absolute changes."""
    rng=np.random.default_rng(seed);rows=[];joint=[]
    base={'pts':3.2,'min':3.6,'reb':1.3,'ast':0.9,'fg3m':0.6}
    for g in range(games):
        gid=f'g{g}';date=(pd.Timestamp('2026-11-23')+pd.Timedelta(days=g//8)).strftime('%Y-%m-%d');noise=rng.normal(0,.25,size=3);cover=(rng.random(14)<.8).astype(float)
        for m,model in enumerate(('native','bridge','C')):
            def add(entity,stat,player,side,role,crps,i=0):
                rows.append({'game_id':gid,'date_et':date,'model':model,'entity':entity,'stat':stat,'player':player,'side':side,'role':role,'crps':crps,'crps_half1':crps,'crps_half2':crps,'covered80':cover[i%14],'truth':float(g)})
            for i in range(12):
                role='star' if i<2 else 'bench'
                for stat,b in base.items():
                    change={'native':0,'bridge':-0.004 if stat=='pts' else 0,'C':{'pts':pts,'min':minutes}.get(stat,0)}[model]
                    add('player',stat,f'p{i}',str(i%2),role,b*(1+change)+noise[0]*.1,i)
            for side in ('home','away'):add('team','points','',side,'all',6.4+noise[1]+(team_shift if model=='C' else 0),0)
            add('game','total','','both','all',9.9+noise[1]+(team_shift if model=='C' else 0),1);add('game','margin','','both','all',8.4+noise[2]+(team_shift if model=='C' else 0),2)
            joint.append({'game_id':gid,'date_et':date,'model':model,'win_brier':.2+noise[2]*.01,'energy':10+noise[1]*.1+(team_shift if model=='C' else 0)})
    frame=pd.DataFrame(rows);frame['key']=frame.entity+'/'+frame.stat;return frame,pd.DataFrame(joint)

class Reading(unittest.TestCase):
    def read(self,**kw):
        with mock.patch.object(cf,'tables',return_value=synthetic(**kw)),mock.patch.object(cf,'read',return_value={}):return cf.reading(Path('x'))

    def test_a_clear_player_gain_with_no_team_harm_passes(self):
        out=self.read();self.assertTrue(out['passed'],{k:v for k,v in out['checks'].items() if not v})

    def test_no_player_gain_fails_the_benefit_checks(self):
        out=self.read(pts=0.0,minutes=0.0);self.assertFalse(out['passed']);self.assertFalse(out['checks']['native/player_points']);self.assertFalse(out['checks']['native/minutes'])

    def test_known_bad_team_harm_fails_even_with_a_player_gain(self):
        out=self.read(team_shift=0.3);self.assertFalse(out['passed']);self.assertFalse(out['checks']['native/harm/team/points']);self.assertTrue(out['checks']['native/player_points'])

    def test_too_few_games_fails_support(self):
        out=self.read(games=60);self.assertFalse(out['passed']);self.assertFalse(out['checks']['support/games'])

class Opening(unittest.TestCase):
    def patched(self,manifest_equal=True,log='abc',pushed=True,dirty='',ready=150,exists=True):
        stack=mock.patch.multiple(cf,manifest=lambda:{'a':1} if manifest_equal else {'a':2},cohort=lambda *a,**k:([],ready),
            git=lambda *a:log if a[0]=='log' else dirty);return stack,mock.patch.object(cf.subprocess,'run',return_value=SimpleNamespace(returncode=0 if pushed else 1))

    def check(self,**kw):
        stack,run=self.patched(**kw)
        with tempfile.TemporaryDirectory() as tmp:
            freeze=Path(tmp)/'freeze.json'
            if kw.get('exists',True):freeze.write_text('{"manifest":{"a":1}}')
            with stack,run,mock.patch.object(cf,'FREEZE',freeze),mock.patch.object(cf,'read',lambda p:{'manifest':{'a':1}}):
                with mock.patch.object(Path,'relative_to',return_value=Path('freeze.json')):return cf.open_checks()

    def test_a_complete_frozen_pushed_cohort_may_open(self):self.assertEqual(self.check(),[])
    def test_missing_freeze_refuses(self):self.assertIn('no freeze manifest',self.check(exists=False))
    def test_changed_recipe_refuses(self):self.assertTrue(any('changed since the freeze' in p for p in self.check(manifest_equal=False)))
    def test_uncommitted_freeze_refuses(self):self.assertIn('freeze manifest is not committed',self.check(log=''))
    def test_unpushed_freeze_refuses(self):self.assertIn('freeze commit is not on origin/main',self.check(pushed=False))
    def test_dirty_hashed_code_refuses(self):self.assertIn('uncommitted changes in hashed code',self.check(dirty=' M analysis/c11_fresh.py'))
    def test_short_cohort_refuses(self):self.assertTrue(any('only 149 eligible final games' in p for p in self.check(ready=149)))

if __name__=='__main__':unittest.main()
