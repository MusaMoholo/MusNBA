"""Independent returned-world arithmetic and bounded-stop accounting."""
from __future__ import annotations
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from analysis import c09_data as data,c02_accounting as account
from analysis.c01_workbench import read,create_json
from analysis.c01_core import ContractError
from analysis.c01_metrics import bootstrap_change
from basketball_common import sha256_file

def world_audit(ids):
    count=0;worlds=0;maximum=0.;fault=False
    for gid in ids:
        folder=data.WORK/'games'/gid;r=read(folder/'receipt.json');arrays={}
        if any(sha256_file(folder/k)!=h for k,h in r['hashes'].items()):raise ContractError('C09 world artifacts changed')
        for arm in r['arms']:
            with np.load(folder/f'{arm}.npz',allow_pickle=False) as z:arrays[arm]={k:z[k] for k in z.files}
            if arm!='native':account.check_arrays(arrays[arm])
        if not fault:
            broken={k:v.copy() for k,v in arrays['control'].items()};broken['team'][0,0]+=1
            try:account.check_arrays(broken)
            except ContractError:fault=True
            else:raise ContractError('world scoring fault escaped')
        worlds+=r['new_worlds'];rows=pd.read_parquet(folder/'scores.parquet')
        for row in rows.itertuples():
            a=arrays[row.model]
            if row.entity=='player':i=a['player_ids'].tolist().index(row.player);x=a['minutes' if row.stat=='min' else row.stat][:,i]
            elif row.entity=='team':x=a['team'][:,0 if row.side=='home' else 1]
            else:x=a['team'].sum(1) if row.stat=='total' else a['team'][:,0]-a['team'][:,1]
            for saved,samples in [(row.crps,x),(row.crps_half1,x[:500]),(row.crps_half2,x[500:])]:
                d=abs(saved-account.reference_crps(samples,row.truth));count+=1;maximum=max(maximum,d)
                if d>1e-10:raise ContractError('independent C09 returned CRPS differs')
            if abs(row.bias-(x.mean()-row.truth))>1e-10:raise ContractError('independent C09 bias differs')
            for level in (50,80,95):
                lo,hi=np.quantile(x,[(1-level/100)/2,1-(1-level/100)/2],method='inverted_cdf')
                if bool(getattr(row,f'covered{level}'))!=bool(lo<=row.truth<=hi):raise ContractError('independent C09 coverage differs')
    return {'games':len(ids),'new_worlds_checked':worlds,'scalar_and_half_crps_checked':count,'max_abs_crps_difference':maximum,'score_identity_fault_rejected':fault,'world_invariants_passed':True}

def run():
    p=data.verify();events=read(data.WORK/'events.json');ids=p['game_ids'][:2];kind='component_stop'
    if events['shortlist']:
        short=read(data.WORK/'short.json');ids=p['game_ids'][:20];kind='short_stop'
        if short['shortlist']:ids=p['game_ids'];kind='final';read(data.WORK/'final.json')
    account_result=world_audit(ids)
    if not events['shortlist'] and ((data.WORK/'short.json').exists() or (data.WORK/'final.json').exists()):raise ContractError('forbidden C09 expansion')
    scores=pd.concat([pd.read_parquet(data.WORK/'games'/gid/'scores.parquet') for gid in ids],ignore_index=True)
    summaries={a:{f'{e}/{s}':{'rows':len(g),'crps':float(g.crps.mean()),'coverage80':float(g.covered80.mean())} for (e,s),g in q.groupby(['entity','stat'])} for a,q in scores.groupby('model')}
    event_rows=pd.read_parquet(data.WORK/'events.parquet');sensitivity={}
    for arm in 'ABC':
        q=event_rows[event_rows.model.eq(arm)].set_index('key').sort_index()
        for ref in ('native','league'):
            r=event_rows[event_rows.model.eq(ref)].set_index('key').sort_index();sensitivity[arm+'/'+ref]=bootstrap_change(q[['game_id','date_et']].assign(change=q.loss-r.loss),False)
    fits=sum(read(data.WORK/'models'/a/'fit.json')['seconds'] for a in 'ABC');result={'decision_stage':kind,'component_shortlist':events['shortlist'],'accounting':account_result,'returned_distributions':summaries,'equal_game_component_sensitivity':sensitivity,'mixture_evidence_reused':{'path':'analysis/experiments/20261125_c01_localisation_v1.json','sha256':sha256_file(ROOT/'analysis/experiments/20261125_c01_localisation_v1.json'),'scope':'C01 generated versus observed zone mix/conversion; separate replay, no causal attribution'},'native_package_limit':'Native uses original broader shooter/lineup/opponent profiles; within-C09 slate shares one exact package. No architecture ceiling attribution.','fit_seconds_initial':fits,'budget':read(data.CONTRACT)['budget'],'no_forecast_gain_established':kind=='component_stop','production_changed':False};create_json(data.WORK/'decision_audit.json',result);create_json(ROOT/'analysis/experiments/20261130_c09_decision_audit_v1.json',result);print(result,flush=True);return result

if __name__=='__main__':run()
