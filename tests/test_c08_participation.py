"""Synthetic boundary checks; no real rows committed."""
import unittest
import json
import hashlib
from pathlib import Path
from datetime import datetime,timezone
from tempfile import TemporaryDirectory
from unittest.mock import patch
import numpy as np
import pandas as pd
from analysis.c08_data import feature
from analysis.c01_core import ContractError
from scripts.a1_availability_cohort import participation, prior_membership
from analysis.c08_core import conditional, binary_scores, minute_draws
from analysis.c08_data import build,COLS
from analysis.c08_capture import capture
from analysis import c01_ledger as ledger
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
    def test_current_target_cannot_change_inputs(self):
        raw=pd.DataFrame([dict(date_et=day,game_id=gid,season=2026,team='a',player=str(p),played=1.,
            reg=30.,sec=1800.,starter=True,points=10.,rebounds=2.,assists=3.,three_point_field_goals_made=1.)
            for day,gid in [('2025-12-01','1'),('2025-12-02','2')] for p in range(8)])
        a,_=build(raw,set());raw.loc[raw.game_id.eq('2'),['played','reg','points']]=[0.,0.,0.]
        b,_=build(raw,set());pd.testing.assert_frame_equal(a[COLS],b[COLS])
    def test_zero_unavailable_minutes(self):
        f=pd.DataFrame({'positive_min5':[32.,31.,30.,29.,20.,12.,8.]})
        m=np.array([[1,1,1,1,1,0,0],[1,1,1,1,0,1,1]],bool)
        x=minute_draws(f,m,[[0.]*7],np.random.default_rng(1))
        self.assertTrue((x[~m]==0).all());np.testing.assert_allclose(x.sum(1),240,atol=1e-12)

class CaptureBoundary(unittest.TestCase):
    def fixture(self,root):
        root=Path(root);tip='2035-01-01T12:00:00+00:00';stamp='2035-01-01T09:00:00+00:00'
        source={'membership_evidence':'synthetic fixture only','roster':[{'team':'a','player':'1','observed_at':stamp}]}
        values={'model':{},'inputs':source,'report':{}}
        request={'game_id':'401810482','tip_utc':tip,'model_id':'synthetic','runtime_id':'synthetic',
                 'population':'original_pre_tip','provider':'ESPN'}
        for role,v in values.items():
            path=root/f'{role}.json';path.write_text(json.dumps(v));request[role]={'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
        request['model']['fitted_at']=stamp;request['inputs'].update(as_of=stamp,retrieved_at=stamp)
        request['report'].update(published_at=stamp,retrieved_at=stamp,publication_evidence='synthetic',retrieval_evidence='synthetic')
        forecast={'game_id':request['game_id'],'tip_utc':tip,'model_id':'synthetic','runtime_id':'synthetic',
                  'generated_at':'2035-01-01T09:30:00+00:00','inputs_sha256':request['inputs']['sha256'],
                  'report_sha256':request['report']['sha256'],'participation':[{'team':'a','player':'1','p_play':.7}]}
        path=root/'forecast.json';path.write_text(json.dumps(forecast));request['forecast']={'path':str(path),
            'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'generated_at':forecast['generated_at']}
        return request
    def test_synthetic_seal_and_changed_bytes_fault(self):
        with TemporaryDirectory() as tmp:
            req=self.fixture(tmp);clock=datetime(2035,1,1,10,tzinfo=timezone.utc)
            with patch.object(ledger,'utc_now',return_value=clock):capture(Path(tmp)/'ledger',req)
            self.assertEqual(ledger.audit(Path(tmp)/'ledger')['entries'],1)
            path=Path(req['inputs']['path']);path.write_text(path.read_text()+' ')
            with self.assertRaises(ContractError),patch.object(ledger,'utc_now',return_value=clock):capture(Path(tmp)/'bad',req)
    def test_unknown_and_late_time_faults(self):
        with TemporaryDirectory() as tmp:
            req=self.fixture(tmp);req['report']['published_at']=None
            with self.assertRaises(ContractError):capture(Path(tmp)/'ledger',req)
            req=self.fixture(tmp);req['report']['retrieved_at']=req['tip_utc']
            with self.assertRaises(ContractError):capture(Path(tmp)/'ledger',req)
    def test_roster_observed_after_forecast_input_fault(self):
        with TemporaryDirectory() as tmp:
            req=self.fixture(tmp);p=Path(req['inputs']['path']);source=json.loads(p.read_text())
            source['roster'][0]['observed_at']='2035-01-01T11:00:00+00:00';p.write_text(json.dumps(source))
            with self.assertRaises(ContractError):capture(Path(tmp)/'ledger',req)

if __name__=='__main__':unittest.main()
