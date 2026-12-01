"""C11 E2 development expansion: C05's learned-minute law (family C) and its bridge control on 36 further exposed games.

Same engine, seeds, decoder and stored native worlds as C05; only the game set is new. Arms C and bridge, 1,000 worlds each.
Decision rule is frozen in analysis/c11_contract_v2.json before any outcome. Development evidence only; never confirmation.
"""
from __future__ import annotations
import argparse,sys,time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor,as_completed
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from analysis import c05_rollout as c05,c01_metrics as metrics,c11_oracle as oracle
from analysis.c04_compare import interval,coverage
from analysis.c01_workbench import read,create_json
from analysis.c01_core import ContractError
from basketball_common import sha256_file
WORK=ROOT/'data/derived/experiments/c11_rotation_process_v1/e2_dev'
C05_WORK=c05.data.WORK
CONTRACT=ROOT/'analysis/c11_contract_v2.json'
KEYS=['player/pts','player/min','player/reb','player/ast','player/fg3m','team/points','game/total','game/margin']
COVERAGE=['player/min','player/pts','team/points','game/total','game/margin']

def new_ids():return oracle.plan_ids()[1]
def old_ids():return oracle.plan_ids()[0]

def signature():
    return {'sources':{str(p.relative_to(ROOT)):sha256_file(p) for p in (ROOT/'analysis/c11_minutes_dev.py',CONTRACT,ROOT/'analysis/c05_rollout.py',ROOT/'analysis/c05_models.py')},'c05':c05.signature()}

def job(gid,sig):
    folder=WORK/'games'/gid;folder.mkdir(parents=True,exist_ok=False);arrays,times,fits,error=c05.generate(gid,('bridge','C'));hashes={}
    for arm,a in arrays.items():
        if arm=='native':continue
        with (folder/f'{arm}.npz').open('xb') as stream:np.savez_compressed(stream,**a)
        hashes[f'{arm}.npz']=sha256_file(folder/f'{arm}.npz')
    rows,joint=c05.score(gid,arrays)
    for name,f in (('scores.parquet',rows),('joint.parquet',joint)):f.to_parquet(folder/name,index=False);hashes[name]=sha256_file(folder/name)
    r={'game_id':gid,'arms':list(arrays),'new_worlds':2000,'seconds_by_arm':times,'decoder_fit_errors':fits,'schedule_discretisation':error,'hashes':hashes,'signature':sig}
    create_json(folder/'receipt.json',r);return r

def run(jobs):
    ids=new_ids();sig=signature();WORK.mkdir(parents=True,exist_ok=True);plan=WORK/'plan.json';expected={'game_ids':ids,'arms':['bridge','C'],'signature':sig,'new_world_ceiling':2000*len(ids)}
    if not plan.exists():create_json(plan,expected)
    elif read(plan)!=expected:raise ContractError('E2 development plan/sources changed since freeze')
    pending=[g for g in ids if not (WORK/'games'/g/'receipt.json').exists()]
    if any((WORK/'games'/g).exists() for g in pending):raise ContractError('partial E2 development game requires inspection')
    start=time.monotonic();done=len(ids)-len(pending)
    with ProcessPoolExecutor(max_workers=jobs,initializer=c05.init) as pool:
        for f in as_completed([pool.submit(job,g,sig) for g in pending]):
            r=f.result();done+=1;print('C11 E2 development',done,'/',len(ids),round(time.monotonic()-start,1),'s',r['seconds_by_arm'],flush=True)

def tables():
    scores=[];joints=[]
    for g in new_ids():
        f=WORK/'games'/g;r=read(f/'receipt.json')
        if any(sha256_file(f/n)!=h for n,h in r['hashes'].items()):raise ContractError('completed E2 game changed')
        scores.append(pd.read_parquet(f/'scores.parquet').assign(stage='new'));joints.append(pd.read_parquet(f/'joint.parquet').assign(stage='new'))
    for g in old_ids():
        scores.append(pd.read_parquet(C05_WORK/'games'/g/'scores.parquet').query("model in ['native','bridge','C']").assign(stage='c05'))
        joints.append(pd.read_parquet(C05_WORK/'games'/g/'joint.parquet').query("model in ['native','bridge','C']").assign(stage='c05'))
    s=pd.concat(scores,ignore_index=True);s['key']=s.entity+'/'+s.stat;return s,pd.concat(joints,ignore_index=True)

def summarise(which='all'):
    s,j=tables()
    if which!='all':s=s[s.stage.eq(which)];j=j[j.stage.eq(which)]
    out={'games':int(s.game_id.nunique()),'models':{},'comparisons':{}}
    for ref in ('native','bridge'):
        res={'changes':{},'critical':{},'coverage80':{},'joint':{}}
        for k in KEYS:
            q=s[s.key.eq(k)];base,c=q[q.model.eq(ref)],q[q.model.eq('C')];pair=metrics.paired_frame(base,c);z=interval(pair,15);z['relative']=z['change']/float(base.crps.mean())
            z['base_crps']=float(base.crps.mean());z['candidate_crps']=float(c.crps.mean());z['halves']={h:float(c[h].mean()-base[h].mean()) for h in ('crps_half1','crps_half2')};res['changes'][k]=z
        for k in ('player/pts','player/fg3m','player/min'):
            q=s[s.key.eq(k)&s.role.eq('star')];base,c=q[q.model.eq(ref)],q[q.model.eq('C')];z=interval(metrics.paired_frame(base,c),15);z['relative']=z['change']/float(base.crps.mean());z['rows']=len(base);z['games']=int(base.game_id.nunique());res['critical'][k]=z
        for k in COVERAGE:
            q=s[s.key.eq(k)];res['coverage80'][k]=float(coverage(q[q.model.eq(ref)],q[q.model.eq('C')])['change'])
        for k in ('win_brier','energy'):
            a=j[j.model.eq('C')].set_index('game_id').sort_index();b=j[j.model.eq(ref)].set_index('game_id').sort_index();d=(a[k]-b[k]);res['joint'][k]={'mean_change':float(d.mean()),'games':len(d)}
        out['comparisons'][ref]=res
    return out

def decide(out):
    n,b=out['comparisons']['native'],out['comparisons']['bridge'];checks={}
    for ref,r in (('native',n),('bridge',b)):
        c=r['changes'];checks[f'{ref}/player_points_gain']=c['player/pts']['relative']<=-0.01
        checks[f'{ref}/halves']=all(v<0 for v in c['player/pts']['halves'].values())
        checks[f'{ref}/reb_ast']=c['player/reb']['change']<=0.05 and c['player/ast']['change']<=0.05
        checks[f'{ref}/fg3m']=c['player/fg3m']['change']<=0.02
        checks[f'{ref}/team_points']=c['team/points']['relative']<=0.01
        checks[f'{ref}/total_margin']=c['game/total']['change']<=0.15 and c['game/margin']['change']<=0.15
        checks[f'{ref}/win_brier_energy']=r['joint']['win_brier']['mean_change']<=0.01 and r['joint']['energy']['mean_change']<=0.15
        checks[f'{ref}/coverage80']=all(v<=0.03 for v in r['coverage80'].values())
        checks[f'{ref}/critical']=r['critical']['player/pts']['relative']<=0.02 and r['critical']['player/fg3m']['relative']<=0.02
    checks['native/minutes_gain']=n['changes']['player/min']['relative']<=-0.03
    return {'checks':{k:bool(v) for k,v in checks.items()},'proceed_to_confirmation_freeze':bool(all(checks.values()))}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['run','summarise']);p.add_argument('--jobs',type=int,default=10);a=p.parse_args()
    if not 1<=a.jobs<=10:raise ContractError('worker budget')
    if a.stage=='run':run(a.jobs)
    else:
        import json;target=ROOT/'analysis/experiments/20261201_c11_e2_development_v1.json'
        if target.exists():raise FileExistsError(target)
        out={'pooled':summarise('all'),'new_games_only':summarise('new'),'c05_games_only':summarise('c05')};out['decision']=decide(out['pooled']);out['production_changed']=False;create_json(target,out);print(json.dumps(out['decision'],indent=1))
