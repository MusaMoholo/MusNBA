"""Matched chronological joint-choice scoring; native runtime phase is explicit."""
from __future__ import annotations
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from analysis import c10_data as data,c10_model as model,c01_contexts as context
from analysis.c03_choices import PLAYER,CONTEXT,decode,check
from analysis.c10_core import softmax
from analysis.c04_compare import interval
from analysis.c01_metrics import bootstrap_change
from analysis.c01_workbench import read,create_json
from analysis.c01_core import ContractError
from basketball_common import sha256_file

def metadata(a):
    _,players=data.unpack(a);star=players['usage']>=.25;known=np.isfinite(players['usage']).all(1);action=a['y']<40;truth=np.zeros(len(action));truth[action]=star[action][np.arange(action.sum()),a['y'][action]//8];return star,known,action,truth

def native(a):
    ids=data.verify()['game_ids'];chain,ds,_=context.load_chain(ids);e,_=context.load_engine(ids);parts={};raw_parts={};detail={};y=a['y'];action=y<40;ey=np.where(action,0,y-39);star,known,_,truth=metadata(a);out=pd.DataFrame({k:a[k] for k in ('seg_id','game_id','date_et')});out['model']='native';out['critical_known']=known&action
    for name in ('event','who','what'):
        d=ds[name];x=d['X'][e.m.nodes[name]['columns']].copy();groups=d['group'] if 'group' in d else d['seg_id'];sec='sec_so_far' if name=='who' else 'actor_sec_so_far';phases={}
        for phase in ('original','runtime'):
            xx=x.copy()
            if name!='event' and phase=='runtime' and sec in xx:xx[sec]+=d['X'].shot_time.to_numpy()
            raw=e.m.boosters[name].predict(xx.to_numpy(np.float32),raw_score=name=='who',num_threads=1)
            if name=='who':
                p=softmax(raw.reshape(-1,5)/float(e.m.nodes[name]['temperature']));target=d['y'].reshape(-1,5);keys=groups.reshape(-1,5)[:,0];offensive=~d['X'].foul_event.to_numpy().reshape(-1,5)[:,0].astype(bool);chosen=(p*target).sum(1)
                phases[phase]=pd.Series(chosen[offensive],index=keys[offensive]);index=pd.Series(np.arange(len(keys)),index=keys[offensive]) if offensive.all() else pd.Series(np.flatnonzero(offensive),index=keys[offensive])
                if phase=='runtime':
                    ix=index.reindex(a['seg_id'][action])
                    if ix.isna().any():raise ContractError('native runtime actor support missing')
                    ix=ix.to_numpy(int)
                    if not np.all(target[ix].sum(1)==1) or not np.array_equal(target[ix].argmax(1),y[action]//8):raise ContractError('native/candidate actor order differs')
                    detail['actor_probability']=np.zeros((len(y),5));detail['actor_probability'][action]=p[ix]
                    mass=(p[ix]*star[action]).sum(1);cb=np.full(len(y),np.nan);gap=cb.copy();cb[action]=(mass-truth[action])**2;gap[action]=mass-truth[action];out['critical_brier']=np.where(known,cb,np.nan);out['critical_bias']=np.where(known,gap,np.nan)
            else:
                p=np.asarray(raw);chosen=p[np.arange(len(p)),d['y']];keys=groups;phases[phase]=pd.Series(chosen,index=keys)
                if name=='event' and phase=='runtime':
                    index=pd.Series(np.arange(len(keys)),index=keys).reindex(a['seg_id'])
                    if index.isna().any():raise ContractError('native event support missing')
                    ix=index.to_numpy(int)
                    if not np.array_equal(d['y'][ix],ey):raise ContractError('native event labels differ')
                    out['event_brier']=np.square(p[ix]-np.eye(4)[ey]).sum(1);out['event_loss']=-np.log(p[ix,ey]);detail['event_probability']=p[ix]
                if name=='what':
                    index=pd.Series(np.arange(len(keys)),index=keys).reindex(a['seg_id'][action])
                    if index.isna().any() or not np.array_equal(d['y'][index.to_numpy(int)],y[action]%8):raise ContractError('native action label differs')
        parts[name]=phases['runtime'];raw_parts[name]=phases['original']
    for phase,pp in [('runtime',parts),('original',raw_parts)]:
        prob=pp['event'].reindex(a['seg_id']).to_numpy().copy();prob[action]*=pp['who'].reindex(a['seg_id'][action]).to_numpy()*pp['what'].reindex(a['seg_id'][action]).to_numpy()
        if not np.isfinite(prob).all() or (prob<=0).any() or (prob>1).any():raise ContractError('native joint-label probability invalid')
        out['loss' if phase=='runtime' else 'original_phase_loss']=-np.log(prob);detail[phase+'_chosen_probability']=prob
    out['joint_brier']=np.nan;return out,detail

def prepare_native():
    from analysis.c02_rollout import signature
    a=data.load('panel');rows,detail=native(a);folder=data.WORK/'native';folder.mkdir(parents=True,exist_ok=False);rows.to_parquet(folder/'scores.parquet',index=False)
    with (folder/'probabilities.npz').open('xb') as stream:np.savez_compressed(stream,**detail)
    receipt={'data_sha256':sha256_file(data.WORK/'data.json'),'native_signature':signature(),'hashes':{n:sha256_file(folder/n) for n in ('scores.parquet','probabilities.npz')},'events':len(a['y']),'native_runtime_nll':float(rows.loss.mean()),'original_phase_nll':float(rows.original_phase_loss.mean())};create_json(folder/'receipt.json',receipt);print('C10 native runtime-phase probabilities cached',len(rows),flush=True);return receipt

def record(a,p,arm):
    check(p);y=a['y'];event,who,what=decode(p);ey=np.where(y<40,0,y-39);star,known,action,truth=metadata(a);mass=(who*star).sum(1);out=pd.DataFrame({k:a[k] for k in ('seg_id','game_id','date_et')});out['model']=arm;out['loss']=-np.log(p[np.arange(len(y)),y]);out['joint_brier']=np.square(p).sum(1)+1-2*p[np.arange(len(y)),y];out['event_brier']=np.square(event-np.eye(4)[ey]).sum(1);out['event_loss']=-np.log(event[np.arange(len(y)),ey]);out['critical_known']=known&action;out['critical_brier']=np.where(known&action,(mass-truth)**2,np.nan);out['critical_bias']=np.where(known&action,mass-truth,np.nan);return out

def decision(a,rows,metas):
    star,known,action,truth=metadata(a);contexts={'close':abs(a['context'][:,CONTEXT.index('margin')])<=5,'no_high_usage':known&~star.any(1)};out={'models':{},'changes':{},'eligible':{},'architecture':{}};refs={arm:rows[rows.model.eq(arm)].reset_index(drop=True) for arm in ['native','profile','A']}
    for arm,q in rows.groupby('model',sort=True):
        out['models'][arm]={'events':len(q),'games':q.game_id.nunique(),'nll':float(q.loss.mean()),'event_brier':float(q.event_brier.mean()),'joint_brier':None if arm=='native' else float(q.joint_brier.mean()),'critical_actor_brier':float(q.critical_brier.mean()),'critical_actor_bias':float(q.critical_bias.mean()),'critical_supported_actions':int(q.critical_known.sum())}
        if arm=='native':out['models'][arm]['original_training_phase_nll']=float(q.original_phase_loss.mean())
    for arm in 'ABC':
        q=rows[rows.model.eq(arm)].reset_index(drop=True);checks={};changes={}
        for ref in ('native','profile'):
            r=refs[ref]
            if not np.array_equal(q.seg_id,r.seg_id):raise ContractError('choice score keys differ')
            pair=q[['game_id','date_et']].assign(change=q.loss-r.loss);z=interval(pair,8);z['equal_game']=bootstrap_change(pair,False);changes[ref]=z;checks[ref+'/benefit']=z['change']<=-.005;checks[ref+'/support']=max(z['familywise_game'][1],z['familywise_week'][1])<0
        r=refs['native'];checks['event_brier']=q.event_brier.mean()-r.event_brier.mean()<=.002;checks['critical_brier']=q.critical_brier.mean()-r.critical_brier.mean()<=.005;checks['critical_calibration']=abs(q.critical_bias.mean())<=.03
        for label,use in contexts.items():checks[label]=bool(use.any()) and float((q.loss-r.loss)[use].mean())<=.01
        checks['training_convergence']=metas[arm]['converged'];checks['population']=q.game_id.nunique()>=100;out['changes'][arm]=changes;out['eligible'][arm]={'eligible':bool(all(checks.values())),'checks':{k:bool(v) for k,v in checks.items()}}
        if arm in 'BC':
            z=interval(q[['game_id','date_et']].assign(change=q.loss-refs['A'].loss),8);out['architecture'][arm+'/A']=z
    out['shortlist']=sorted([arm for arm in 'ABC' if out['eligible'][arm]['eligible']],key=lambda arm:out['models'][arm]['nll'])[:2];return out

def run():
    data.verify();out=data.WORK/'events.json'
    if out.exists():raise FileExistsError(out)
    a=data.load('panel');folder=data.WORK/'native'
    if (folder/'receipt.json').exists():
        from analysis.c02_rollout import signature
        r=read(folder/'receipt.json')
        if r['data_sha256']!=sha256_file(data.WORK/'data.json') or r['native_signature']!=signature() or any(sha256_file(folder/n)!=h for n,h in r['hashes'].items()):raise ContractError('native probability cache provenance changed')
        native_rows=pd.read_parquet(folder/'scores.parquet')
        with np.load(folder/'probabilities.npz',allow_pickle=False) as z:detail={k:z[k] for k in z.files}
    else:native_rows,detail=native(a)
    rows=[native_rows];predictions={};metas={}
    for arm in ['profile','A','B','C']:
        p=model.Predictor(arm);metas[arm]=p.meta;predictions[arm]=np.concatenate([p.predict(*data.unpack(data.subset(a,slice(i,i+2000)))) for i in range(0,len(a['y']),2000)]);rows.append(record(a,predictions[arm],arm));print('C10 probabilities',arm,flush=True)
    rows=pd.concat(rows,ignore_index=True);rows.to_parquet(data.WORK/'events.parquet',index=False)
    with (data.WORK/'probabilities.npz').open('xb') as stream:np.savez_compressed(stream,**predictions,**{'native_'+k:v for k,v in detail.items()})
    result=decision(a,rows,metas);result.update(kind='C10 matched known-participant development choice screen',critical_scope='conditional actor mass on observed supported action rows; missing profiles excluded explicitly',training={arm:{k:metas[arm][k] for k in ('sizes','seconds','converged')} for arm in 'ABC'},hashes={n:sha256_file(data.WORK/n) for n in ('events.parquet','probabilities.npz')},production_changed=False);create_json(out,result);create_json(ROOT/'analysis/experiments/20261130_c10_events_v1.json',result);print(result,flush=True);return result

if __name__=='__main__':prepare_native() if '--prepare-native' in sys.argv else run()
