"""Independent source/phase accounting and scoring for C09."""
from __future__ import annotations
import argparse,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from analysis import c09_data as data,c01_contexts as context
from analysis.c09_core import COLS,CONTEXT,check
from analysis.c09_runtime import View
from analysis.c01_workbench import read,create_json,read_panel,FEATURES,TEAMS
from analysis.c01_core import ContractError

def source():
    p=data.verify();f=data.load('final');panel=data.load('panel');contract=read(data.CONTRACT)
    if p['game_ids']!=contract['game_ids'] or set(f.game_id)&set(panel.game_id):raise ContractError('split overlap/ordering')
    # Independent raw parquet truth accounting before the learned probabilities exist.
    faults={};fault=f.head(1).copy();fault['history_through']=fault.date_et
    from analysis.c09_core import validate
    for name,mutant in [('future_history',fault),('future_label',f.head(1).assign(date_et='2026-01-01')),('bad_zone',f.head(1).assign(zone=5))]:
        try:validate(mutant,True)
        except ContractError:faults[name]=True
        else:raise ContractError('source fault escaped: '+name)
    ids=p['game_ids'];chain,ds,_=context.load_chain(ids);e,_=context.load_engine(ids);chain.seg['key']=chain.seg.game_id+':'+chain.seg.groupby('game_id',sort=False).cumcount().astype(str)
    shots=ds['shot_result'];mapping=chain.seg.set_index('seg_id').loc[shots['seg_id']];idx=pd.Series(np.arange(len(mapping)),index=mapping.key).reindex(panel.key)
    if idx.isna().any() or not np.array_equal(shots['y'][idx.to_numpy(int)],panel.y):raise ContractError('independent native/source shot labels differ')
    native=shots['X'].iloc[idx.to_numpy(int)];differences={}
    for col in CONTEXT:
        a=native[col].to_numpy(float);b=panel[col].to_numpy(float)
        differences[col]=int((~np.isclose(a,b,atol=1e-5,rtol=1e-5,equal_nan=True)).sum())
    if any(differences.values()):raise ContractError('native/common shot context mismatch')
    state=read(data.WORK/'history.json');parity=[];pre=read_panel(ROOT/FEATURES,ids);teams=read_panel(ROOT/TEAMS,ids)
    for ref in p['references'][:2]:
        g=context.make_game(ref,pre,teams);v=View(g,state);q=panel[panel.game_id.eq(ref['game_id'])];cols={k:q[k].to_numpy() for k in CONTEXT};cols['c09_shooter']=np.array([g.ids.index(pid) for pid in q.actor]);x=v.features(cols,len(q))
        if not np.array_equal(x,q[COLS].to_numpy(float),equal_nan=True):raise ContractError('shot history training/runtime mismatch')
        parity.append({'game_id':ref['game_id'],'rows':len(q),'exact_features':True})
    result={'sources_verified':True,'splits':p['splits'],'native_common_feature_mismatches':differences,'independent_native_labels_matched':len(panel),'runtime_phase_parity':parity,'deliberate_faults':faults,'protected_outcomes_opened':False,'production_changed':False}
    create_json(data.WORK/'source_audit.json',result);create_json(ROOT/'analysis/experiments/20261130_c09_source_audit_v1.json',result);return result

def scores():
    p=data.verify();f=data.load('panel');report=read(data.WORK/'events.json');rows=pd.read_parquet(data.WORK/'events.parquet');out={}
    from analysis.c04_compare import interval
    with np.load(data.WORK/'probabilities.npz',allow_pickle=False) as z:
        losses={};briers={}
        for arm in ['native','league','A','B','C']:
            prob=check(z[arm]);truth=f.y.to_numpy();loss=-np.log(prob[np.arange(len(f)),truth]);brier=np.sum(prob**2,axis=1)-2*prob[np.arange(len(f)),truth]+1;saved=rows[rows.model.eq(arm)]
            if not np.array_equal(saved.key,f.key) or not np.allclose(saved.loss,loss,atol=1e-12,rtol=0) or not np.allclose(saved.brier,brier,atol=1e-12,rtol=0):raise ContractError('independent shot score mismatch')
            losses[arm]=loss;briers[arm]=brier
        for arm in 'ABC':
            checks={};changes={}
            for ref in ('native','league'):
                changes[ref]=interval(f[['game_id','date_et']].assign(change=losses[arm]-losses[ref]),6);s=changes[ref]
                checks[ref+'/benefit']=s['change']<=-.005;checks[ref+'/support']=max(s['familywise_game'][1],s['familywise_week'][1])<0;checks[ref+'/brier']=float(np.mean(briers[arm]-briers[ref]))<=.002
            checks['training_convergence']=read(data.WORK/'models'/arm/'fit.json')['converged'];checks['population']=f.game_id.nunique()>=100
            if checks!=report['eligible'][arm]['checks']:raise ContractError('independent shot gate differs')
            out[arm]={'checks':checks,'nll':float(losses[arm].mean()),'changes':changes}
    result={'rows':len(f),'games':f.game_id.nunique(),'all_scores_and_decisions_matched':True,'families':out,'shortlist':report['shortlist']};create_json(data.WORK/'score_audit.json',result);create_json(ROOT/'analysis/experiments/20261130_c09_score_audit_v1.json',result);return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['source','scores']);a=p.parse_args();print(source() if a.stage=='source' else scores())
