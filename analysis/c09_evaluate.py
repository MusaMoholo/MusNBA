"""Frozen dual-reference shooting score and component expansion decision."""
from __future__ import annotations
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from analysis import c09_data as data,c09_model as model,c01_contexts as context
from analysis.c09_core import COLS,check
from analysis.c04_compare import interval
from analysis.c01_workbench import read,create_json
from analysis.c01_core import ContractError
from basketball_common import sha256_file

def incumbent(f):
    ids=read(data.WORK/'data.json')['game_ids'];chain,ds,_=context.load_chain(ids);e,_=context.load_engine(ids);s=chain.seg;s['key']=s.game_id+':'+s.groupby('game_id',sort=False).cumcount().astype(str);d=ds['shot_result'];keys=s.set_index('seg_id').loc[d['seg_id'],'key'];idx=pd.Series(np.arange(len(keys)),index=keys).reindex(f.key)
    if idx.isna().any() or not np.array_equal(d['y'][idx.to_numpy(int)],f.y):raise ContractError('native shooting population differs')
    x=d['X'][e.m.nodes['shot_result']['columns']].to_numpy(np.float32);return check(e.m.boosters['shot_result'].predict(x,num_threads=1)[idx.to_numpy(int)])

def record(f,p,arm):
    check(p);out=f[['key','game_id','date_et','zone']].copy();y=f.y.to_numpy();out['model']=arm;out['loss']=-np.log(p[np.arange(len(y)),y]);out['brier']=np.square(p-np.eye(3)[y]).sum(1);out['make_probability']=p[:,1:].sum(1);out['made']=y>0;out['and_one_probability']=p[:,2];out['and_one']=y==2;return out

def decision(rows,metas):
    out={'models':{},'changes':{},'eligible':{}};refs={r:rows[rows.model.eq(r)].set_index('key').sort_index() for r in ('native','league')}
    for arm,q in rows.groupby('model'):
        out['models'][arm]={'shots':len(q),'games':q.game_id.nunique(),'nll':float(q.loss.mean()),'brier':float(q.brier.mean()),'make_bias':float((q.make_probability-q.made).mean()),'zones':{str(z):{'shots':len(g),'nll':float(g.loss.mean()),'make_bias':float((g.make_probability-g.made).mean()),'and_one_bias':float((g.and_one_probability-g.and_one).mean())} for z,g in q.groupby('zone')}}
    for arm in 'ABC':
        q=rows[rows.model.eq(arm)].set_index('key').sort_index();checks={};changes={}
        for ref,r in refs.items():
            if not q.index.equals(r.index):raise ContractError('shot comparison support differs')
            z=interval(q[['game_id','date_et']].assign(change=q.loss-r.loss).reset_index(drop=True),6);changes[ref]=z;changes[ref]['brier_change']=float(q.brier.mean()-r.brier.mean());checks[ref+'/benefit']=z['change']<=-.005;checks[ref+'/support']=max(z['familywise_game'][1],z['familywise_week'][1])<0;checks[ref+'/brier']=changes[ref]['brier_change']<=.002
        checks['training_convergence']=bool(metas[arm]['converged']);checks['population']=q.game_id.nunique()>=100;out['changes'][arm]=changes;out['eligible'][arm]={'eligible':bool(all(checks.values())),'checks':{k:bool(v) for k,v in checks.items()}}
    out['shortlist']=sorted([f for f in 'ABC' if out['eligible'][f]['eligible']],key=lambda f:out['models'][f]['nll'])[:2];return out

def run():
    data.verify();out=data.WORK/'events.json'
    if out.exists():raise FileExistsError(out)
    f=data.load('panel');x=f[COLS].to_numpy(float);probs={'native':incumbent(f),'league':model.Predictor('league').predict(x)};metas={}
    for arm in 'ABC':
        p=model.Predictor(arm);metas[arm]=p.meta;probs[arm]=p.predict(x)
    rows=pd.concat([record(f,p,a) for a,p in probs.items()],ignore_index=True);rows.to_parquet(data.WORK/'events.parquet',index=False)
    with (data.WORK/'probabilities.npz').open('xb') as stream:np.savez_compressed(stream,**probs)
    result=decision(rows,metas);result.update(kind='C09 matched shot conversion development screen',training={a:{k:v[k] for k in ('sizes','chosen','converged','seconds')} for a,v in metas.items()},hashes={n:sha256_file(data.WORK/n) for n in ('events.parquet','probabilities.npz')},production_changed=False);create_json(out,result);create_json(ROOT/'analysis/experiments/20261130_c09_events_v1.json',result);print(result,flush=True);return result

if __name__=='__main__':run()
