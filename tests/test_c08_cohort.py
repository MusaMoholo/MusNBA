"""Synthetic exact-ID truth and missing-label faults; no real source rows."""
import copy,unittest,json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from datetime import datetime,timezone
from analysis.c08_cohort import parse,requestable,prefix
from analysis.c01_core import ContractError
from analysis import c08_cohort as cohort

class Truth(unittest.TestCase):
    def fixture(self):
        reg={'game_id':'123','date_et':'2026-11-30','tip_utc':'2026-12-01T00:00:00+00:00','home':'1','away':'2',
             'roster':{'1':[str(100+i) for i in range(8)],'2':[str(200+i) for i in range(8)]}}
        keys=['minutes','points','fieldGoalsMade-fieldGoalsAttempted','threePointFieldGoalsMade-threePointFieldGoalsAttempted',
              'freeThrowsMade-freeThrowsAttempted','rebounds','assists']
        blocks=[]
        for tid in (1,2):
            athletes=[]
            for i in range(5):
                p=str(tid*100+i);pts=1 if p=='100' else 0
                athletes.append({'athlete':{'id':p},'starter':True,'didNotPlay':False,
                    'stats':['48',str(pts),'0-0','0-0','1-1' if pts else '0-0','0','0']})
            athletes += [{'athlete':{'id':str(tid*100+5)},'didNotPlay':True,'stats':[]}]
            blocks.append({'team':{'id':str(tid)},'statistics':[{'keys':keys,'athletes':athletes}]})
        events=[{'sequenceNumber':'1','period':{'number':1},'clock':{'displayValue':'12:00'},'type':{'id':'1','text':'Free Throw'},
            'participants':[{'athlete':{'id':'100'}}],'team':{'id':'1'},'shootingPlay':True,'scoringPlay':True,'pointsAttempted':1,'scoreValue':1}]
        events += [{'sequenceNumber':str(p+1),'period':{'number':p},'clock':{'displayValue':'0:00'},
                    'type':{'id':'0','text':'End Period'}} for p in range(1,5)]
        summary={'header':{'season':{'year':2027,'type':2},'competitions':[{'id':'123','date':reg['tip_utc'],
            'status':{'type':{'completed':True,'name':'STATUS_FINAL'}},'competitors':[
                {'homeAway':'home','team':{'id':'1'},'score':'1'},{'homeAway':'away','team':{'id':'2'},'score':'0'}]}]},
            'boxscore':{'players':blocks},'plays':events}
        return reg,summary
    def test_explicit_dnp_missing_and_unlisted(self):
        reg,s=self.fixture();result=parse(s,reg);r={x['player']:x for x in result['cohort']}
        self.assertTrue(result['team_clock_reconciled']);self.assertTrue(result['team_points_reconciled'])
        self.assertEqual(r['100']['played'],1);self.assertEqual(r['100']['regulation_minutes'],48)
        self.assertEqual(r['105']['played'],0);self.assertEqual(r['105']['counts']['pts'],0)
        self.assertIsNone(r['106']['played']);self.assertIsNone(r['107']['played']);self.assertEqual(result['unknown'],4)
    def test_contradictory_dnp_is_unknown(self):
        reg,s=self.fixture();s['boxscore']['players'][0]['statistics'][0]['athletes'][0]['didNotPlay']=True
        result=parse(s,reg);r={x['player']:x for x in result['cohort']};self.assertIsNone(r['100']['played']);self.assertEqual(result['conflicting_players'],1)
    def test_blank_stats_without_explicit_dnp_stay_unknown(self):
        reg,s=self.fixture();s['boxscore']['players'][0]['statistics'][0]['athletes'].append({'athlete':{'id':'106'},'stats':[]})
        result=parse(s,reg);r={x['player']:x for x in result['cohort']}
        self.assertIsNone(r['106']['played']);self.assertFalse(result['team_points_reconciled'])
    def test_incomplete_clock_cannot_certify_play(self):
        reg,s=self.fixture();s['plays']=s['plays'][:2]
        result=parse(s,reg);self.assertFalse(result['team_clock_reconciled'])
        self.assertTrue(all(x['played'] is None for x in result['cohort'] if x['player'] in ('100','200')))
    def test_not_final_and_duplicate_rejected(self):
        reg,s=self.fixture();s['header']['competitions'][0]['status']['type']['completed']=False
        with self.assertRaises(ContractError):parse(s,reg)
        reg,s=self.fixture();g=s['boxscore']['players'][0]['statistics'][0];g['athletes'].append(copy.deepcopy(g['athletes'][0]))
        with self.assertRaises(ContractError):parse(s,reg)
    def test_only_exact_registered_later_ids(self):
        reg,_=self.fixture();index={'entries':[reg]}
        with self.assertRaises(ContractError):requestable(index,'999',datetime(2026,12,2,tzinfo=timezone.utc))
        with self.assertRaises(ContractError):requestable(index,'123',datetime(2026,12,1,7,tzinfo=timezone.utc))
        self.assertEqual(requestable(index,'123',datetime(2026,12,1,8,tzinfo=timezone.utc)),reg)
    def test_sealed_roles_cannot_be_reset(self):
        a=[dict(game_id='123',role='training',roster={'1':['a']})]
        b=[dict(a[0],role='selection')]
        with self.assertRaises(ContractError):prefix(a,b)
    def test_latest_index_cannot_be_omitted(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'initial').mkdir()
            (root/'initial/index.json').write_text(json.dumps({'sealed_at':'2026-11-30T12:00:00+00:00','entries':[]}))
            with patch.object(cohort,'INDEX_WORK',root),self.assertRaises(ContractError):cohort.freeze(root/'next')

if __name__=='__main__':unittest.main()
