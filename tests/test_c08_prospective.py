"""Synthetic pre-tip source admission faults, separate from NBA predictive evidence."""
import unittest
from datetime import datetime,timezone
from analysis.c08_prospective import registrations,roster_keys
from analysis.c01_core import ContractError

class Admission(unittest.TestCase):
    def fixture(self):
        rosters={str(t):{'team':{'id':str(t)},'athletes':[{'id':str(t*100+i)} for i in range(8)]} for t in (1,2)}
        board={'events':[{'id':'123','date':'2026-11-30T23:00Z','season':{'type':2},
            'competitions':[{'id':'123','timeValid':True,'competitors':[
                {'homeAway':'home','team':{'id':'1'},'score':'POISON'},
                {'homeAway':'away','team':{'id':'2'},'score':'POISON'}]}]}]}
        return board,rosters
    def test_valid_and_outcome_invariance(self):
        b,r=self.fixture();clock=datetime(2026,11,30,12,tzinfo=timezone.utc)
        a,rejected=registrations(b,r,clock,'2026-11-30');self.assertEqual(len(a),1);self.assertEqual(rejected,[])
        b['events'][0]['competitions'][0]['competitors'][0]['score']='FUTURE_CHANGED'
        self.assertEqual(registrations(b,r,clock,'2026-11-30')[0],a)
    def test_late_and_unknown_tip_faults(self):
        b,r=self.fixture();a,rejected=registrations(b,r,datetime(2026,12,1,tzinfo=timezone.utc),'2026-11-30')
        self.assertEqual(a,[]);self.assertEqual(rejected[0]['reason'],'late_source')
        b['events'][0]['competitions'][0]['timeValid']=False
        self.assertEqual(registrations(b,r,datetime(2026,11,30,tzinfo=timezone.utc),'2026-11-30')[0],[])
    def test_conflicting_rosters_fault(self):
        b,r=self.fixture();r['2']['athletes'][0]=r['1']['athletes'][0]
        a,rejected=registrations(b,r,datetime(2026,11,30,tzinfo=timezone.utc),'2026-11-30')
        self.assertEqual(a,[]);self.assertEqual(rejected[0]['reason'],'cross_team_duplicate_player')
    def test_duplicate_and_wrong_team_fault(self):
        _,r=self.fixture();r['1']['athletes'][0]=r['1']['athletes'][1]
        with self.assertRaises(ContractError):roster_keys(r['1'],'1')
        with self.assertRaises(ContractError):roster_keys(r['2'],'1')

if __name__=='__main__':unittest.main()
