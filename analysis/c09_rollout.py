"""Shooting-only legal world generation with immutable resumable game receipts."""
from __future__ import annotations
import argparse,sys,time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor,as_completed
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from analysis import c09_data as data,c09_model as model,c02_rollout as old,c01_contexts as context
from analysis.c09_runtime import View,attached
from analysis.c04_rollout import native,score
from analysis.c06_rollout import retained_control
from analysis.c01_workbench import read,create_json,read_panel,FEATURES,TEAMS
from analysis.c01_core import ContractError
from basketball_common import sha256_file
STATE={}

def signature():
    paths=[ROOT/f'analysis/c09_{n}.py' for n in ('core','data','model','runtime','rollout','compare','evaluate')]+[data.CONTRACT,data.WORK/'data.json']+[data.WORK/'models'/a/'fit.json' for a in 'ABC']
    return {'sources':{str(p.relative_to(ROOT)):sha256_file(p) for p in paths},'fixed_engine':old.signature()}

def init(root=None):
    # Reuse only the C02 engine/data initialization, not its unused candidate fit.
    from analysis import c01_benchmark as bench,c02_data as c02
    p=read(data.WORK/'data.json');ids=p['game_ids'];e,_=context.load_engine(ids)
    old.STATE.update(engine=e,refs={r['game_id']:r for r in p['references']},pre=read_panel(ROOT/FEATURES,ids),teams=read_panel(ROOT/TEAMS,ids),causal=read_panel(c02.PROFILE,ids),box={g:f for g,f in pd.read_parquet(bench.WORK/'box.parquet').groupby('game_id')},on={g:f for g,f in pd.read_parquet(bench.WORK/'on.parquet').groupby('game_id')})
    STATE.update(models={a:model.Predictor(a,root) for a in ['A','B','C','league']},history=read(data.WORK/'history.json'))

def generate(gid,arms,fresh=None):
    s=old.STATE;ref=s['refs'][gid];g=context.make_game(ref,s['pre'],s['teams']);tables,combo,error=context.stored_schedules(ROOT/ref['capture']);g.lineup_tables=lambda available,rng,fit_offsets=None:(tables,combo[:1000]);view=View(g,STATE['history']);e=s['engine'];arrays={'native':native(ref)};times={};calls={};new=0
    control=retained_control(gid)
    if control is None:
        t=time.monotonic();e.world_observer=context.ZoneObserver();e.simulate(g,1000,old.seed(gid));control=old.capture_arrays(g,e.last);times['control']=time.monotonic()-t;new+=1000
    else:times['control']=None
    arrays['control']=control
    for arm in arms:
        t=time.monotonic();e.world_observer=context.ZoneObserver()
        with attached(e,g,view,(fresh or STATE['models'])[arm]) as used:e.simulate(g,1000,old.seed(gid));arrays[arm]=old.capture_arrays(g,e.last)
        if used['shot_result']<=0:raise ContractError('unused shooting adapter')
        times[arm]=time.monotonic()-t;calls[arm]=used;new+=1000
    return arrays,times,calls,error,new

def job(gid,arms,sig):
    folder=data.WORK/'games'/gid;folder.mkdir(parents=True,exist_ok=False);arrays,times,calls,error,new=generate(gid,arms);hashes={}
    for arm,a in arrays.items():
        with (folder/f'{arm}.npz').open('xb') as stream:np.savez_compressed(stream,**a)
        hashes[f'{arm}.npz']=sha256_file(folder/f'{arm}.npz')
    rows,joint=score(gid,arrays)
    for name,f in [('scores.parquet',rows),('joint.parquet',joint)]:f.to_parquet(folder/name,index=False);hashes[name]=sha256_file(folder/name)
    result={'game_id':gid,'arms':list(arrays),'worlds_per_arm':1000,'new_worlds':new,'seconds_by_arm':times,'head_calls':calls,'schedule_discretisation':error,'legal_and_scoring_checks':True,'hashes':hashes,'signature':sig};create_json(folder/'receipt.json',result);return result

def run(stage,jobs=10):
    from analysis.c09_compare import summarise
    p=data.verify();arms=['A','B','C','league'] if stage=='wiring' else read(data.WORK/'events.json')['shortlist'] if stage=='short' else read(data.WORK/'short.json')['shortlist'];ids=p['game_ids'][:2] if stage=='wiring' else p['game_ids'][:20] if stage=='short' else p['game_ids'];sig=signature();out=data.WORK/f'{stage}.json';plan=data.WORK/f'{stage}_plan.json'
    if out.exists():raise FileExistsError(out)
    if not arms:raise ContractError('component/short gate forbids expansion')
    if plan.exists():
        if read(plan)['signature']!=sig:raise ContractError('C09 resume signature changed')
    else:create_json(plan,{'game_ids':ids,'arms':arms,'signature':sig})
    pending=[];done=0;start=time.monotonic()
    for gid in ids:
        folder=data.WORK/'games'/gid
        if (folder/'receipt.json').exists():
            r=read(folder/'receipt.json')
            if r['signature']!=sig or any(sha256_file(folder/n)!=h for n,h in r['hashes'].items()) or set(arms)-set(r['arms']):raise ContractError('completed shooting game differs')
            done+=1
        elif folder.exists():raise ContractError('retain/inspect partial C09 game')
        else:pending.append(gid)
    with ProcessPoolExecutor(max_workers=jobs,initializer=init) as pool:
        for future in as_completed([pool.submit(job,gid,arms,sig) for gid in pending]):
            r=future.result();done+=1;print('C09 legal games',done,'/',len(ids),'seconds',round(time.monotonic()-start,1),r['seconds_by_arm'],flush=True)
    result={'games':len(ids),'arms':arms,'seconds':time.monotonic()-start,'signature':sig,'production_changed':False}
    if stage!='wiring':result.update(summarise(ids,arms))
    create_json(out,result);create_json(ROOT/f'analysis/experiments/20261130_c09_{stage}_v1.json',result);return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['wiring','short','final']);p.add_argument('--jobs',type=int,default=10);a=p.parse_args()
    if not 1<=a.jobs<=10:raise ContractError('C09 worker budget')
    run(a.stage,a.jobs)
