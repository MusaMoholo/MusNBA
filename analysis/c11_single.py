"""C11 E2 single-pass replay: the production learned-minutes engine option, scored on actual participants.

Every arm is the same call chain, `backtest.run_game` -> `Engine.simulate`, on one engine, one set of inputs and one seed. Arms differ only in the engine's
`minute_law`: None (native), 'bridge' (each world's own table re-laid by the decoder) or 'learned' (the dated law). Per-player law inputs come from the C04-form
feature rows (their equality with the serving derivation is audited by analysis/c11_parity.py); roster aggregates, draws and the table rewrite are
scripts/learned_minutes.py's own code, so what is scored is what would ship. Two environments share this module:
  development  fold engine F4 (cutoff-safe for the January-April 2026 development games), C05's fit through 2025-12-31, C04 rows;
  production   engine-v1.3-r3 (nodes trained through 2026-06-30), the dated refit at 2026-11-22, C11 rows; games dated on or after 2026-11-23 only.
Stages (development): reproduce | develop | summarise.
"""
from __future__ import annotations
import argparse,json,sys,time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor,as_completed
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from analysis import c11_fresh as fr,c11_oracle as oracle,c11_minutes_dev as dev,c05_rollout as c05,c04_data as c04,c02_rollout as old,c02_data as c02data,c01_benchmark as bench,c01_metrics as metrics
from analysis.c04_compare import interval,coverage
from analysis.c04_rollout import native as stored_native
from analysis.c01_workbench import read,create_json,read_panel
from analysis.c01_core import ContractError
from basketball_common import sha256_file
from scripts import backtest,foul_out,learned_minutes as lm
WORK=ROOT/'data/derived/experiments/c11_rotation_process_v1'
DEV=WORK/'e2b_dev';CONTRACT=ROOT/'analysis/c11_contract_v4.json'
C05_FIT=c05.data.WORK;C05_THROUGH='2025-12-31'
SCORES=ROOT/'analysis/experiments/20261201_c11_e2b_development_v1.json'

# ---------------------------------------------------------------------------------------------------- one arm
def law_inputs(g,rows):
    """Per-player law inputs for a Game's roster from feature rows (actual participants); refuses a missing player."""
    part=rows[rows.game_id.eq(str(g.game['game_id']))].set_index('player');ids=[str(p) for p in g.ids];missing=[p for p in ids if p not in part.index]
    if missing:raise ContractError(f'feature rows missing for players: {missing[:3]}')
    return {'day':g.day,'players':{p:{k:float(part.loc[p,k]) for k in lm.PLAYER} for p in ids}}

def run_arm(gid,rows,law):
    """One simulation of `gid` with the given minute law (None = native); returns the world arrays the scorer reads and the seconds spent re-laying tables."""
    eng=backtest._W['engine'];original=eng.simulate;saved={};spent=[0.]
    def run(g,worlds,seed):
        if law is not None:g.law_inputs=law_inputs(g,rows)
        out=original(g,worlds,seed);saved['g'],saved['st']=g,eng.last;return out
    previous=eng.minute_law
    if law is not None:
        inner=law.rewrite
        def timed(*args,**kwargs):
            t=time.monotonic();result=inner(*args,**kwargs);spent[0]+=time.monotonic()-t;return result
        eng.minute_law=SimpleNamespace(rewrite=timed)
    else:eng.minute_law=None
    try:
        with patch.object(eng,'simulate',side_effect=run):backtest.run_game(gid)
    finally:eng.minute_law=previous
    return old.capture_arrays(saved['g'],saved['st']),spent[0]

def reference(gid,seg):
    s=seg[seg.game_id==gid];home=str(s.loc[s.off_home,'offense'].iloc[0]);away=str(s.loc[~s.off_home,'offense'].iloc[0])
    return {'game_id':gid,'date_et':str(s.date_et.iloc[0]),'home':home,'away':away,'official_points':{t:int(s.loc[s.offense==t,'points'].sum()) for t in (home,away)}}

# ---------------------------------------------------------------------------------------------------- development environment
STATE={}

REFERENCE='folds/v1.2d_F4_all';CLOCK='data/derived/experiments/20261123_a2_late_clock_confirmation_v1/F4_pools.json';CLOCK_REPORT='analysis/experiments/20261123_a2_late_clock_confirmation_v1.json'

def init_development(worlds=1000):
    """The fold engine exactly as the retained native references were produced (analysis/c2_engine_runner.py, reference arm): F4 nodes, r3 runtime,
    F4 clock pools, seed key v1.2d_F4, one table per world, Rule 3 observer; plus C05's fit and the C04 rows."""
    import pyarrow as pa
    from analysis import rule3_confirmation as paired
    from basketball_common import read_json
    from scripts import engine
    from scripts.late_clock import ContextClock
    pa.set_cpu_count(1);backtest._W.clear()
    backtest._init(REFERENCE,str(ROOT/'models/v1.2d.json'),'F4',worlds,rotation='targets',pool=0,seed_key='v1.2d_F4')
    eng=backtest._W['engine'];report=read_json(ROOT/CLOCK_REPORT)['folds']['F4']['training']
    eng.clock_policy=ContextClock(read_json(ROOT/CLOCK),report['cells'])
    eng.runtime={**engine.ENGINE,'models':REFERENCE,'id':'engine-v1.3-r3','clock_recipe':CLOCK};eng.rotation_policy=paired.Observer(True)
    p=read(c02data.WORK/'data.json');ids=p['game_ids']
    old.STATE.update(refs={r['game_id']:r for r in p['references']},causal=read_panel(c02data.PROFILE,ids),
        box={g:f for g,f in pd.read_parquet(bench.WORK/'box.parquet').groupby('game_id')},on={g:f for g,f in pd.read_parquet(bench.WORK/'on.parquet').groupby('game_id')})
    STATE.update(rows=pd.read_parquet(c04.WORK/'rows.parquet'),laws={m:lm.Law(C05_FIT,C05_THROUGH,m) for m in lm.MODES})

def develop_job(gid,sig):
    folder=DEV/'games'/gid;folder.mkdir(parents=True,exist_ok=False);started=time.monotonic()
    arrays,rewrite=run_arm(gid,STATE['rows'],STATE['laws']['learned']);path=folder/'S.npz'
    with path.open('xb') as stream:np.savez_compressed(stream,**arrays)
    scores,joint=c05.score(gid,{'S':arrays});hashes={'S.npz':sha256_file(path)}
    for name,f in (('scores.parquet',scores),('joint.parquet',joint)):f.to_parquet(folder/name,index=False);hashes[name]=sha256_file(folder/name)
    r={'game_id':gid,'worlds':arrays['team'].shape[0],'seconds':time.monotonic()-started,'rewrite_seconds':rewrite,'hashes':hashes,'signature':sig};create_json(folder/'receipt.json',r);return r

def signature():
    paths=[ROOT/'analysis/c11_single.py',CONTRACT,ROOT/'scripts/learned_minutes.py',ROOT/'scripts/engine.py',ROOT/'analysis/c05_rollout.py',C05_FIT/'model.json',C05_FIT/'fit.json']
    return {str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p):sha256_file(p) for p in paths}

def develop(jobs):
    ids=dev.new_ids()+dev.old_ids();sig=signature();DEV.mkdir(parents=True,exist_ok=True);plan=DEV/'plan.json';expected={'game_ids':ids,'arm':'S','worlds':1000,'signature':sig,'new_world_ceiling':1000*len(ids)}
    if not plan.exists():create_json(plan,expected)
    elif read(plan)!=expected:raise ContractError('E2b development plan/sources changed since freeze')
    pending=[g for g in ids if not (DEV/'games'/g/'receipt.json').exists()]
    if any((DEV/'games'/g).exists() for g in pending):raise ContractError('partial E2b development game requires inspection')
    start=time.monotonic();done=len(ids)-len(pending)
    with ProcessPoolExecutor(max_workers=jobs,initializer=init_development) as pool:
        for f in as_completed([pool.submit(develop_job,g,sig) for g in pending]):
            r=f.result();done+=1;print('C11 E2b development',done,'/',len(ids),round(time.monotonic()-start,1),'s',round(r['seconds'],1),flush=True)

def reproduce(game_ids):
    """Native arm (option off) must equal the retained native capture exactly; only the arrays the scorer reads are compared."""
    init_development();out=[]
    for gid in game_ids:
        ref=old.STATE['refs'][gid];got,_=run_arm(gid,STATE['rows'],None);want=stored_native(ref)
        out.append({'game_id':gid,'identical':all(np.array_equal(got[k],want[k]) for k in want),'compared':sorted(want)})
    return out

# ---------------------------------------------------------------------------------------------------- production environment
def init_production(first,last,rows_path,refit_dir,cutoff,guard=True,worlds=1000):
    """engine-v1.3-r3 and current-season readers (c11_fresh.init), the frozen rows and the dated law in both modes."""
    import pyarrow as pa
    pa.set_cpu_count(1);fr.init(first,last,worlds)
    STATE.update(rows=pd.read_parquet(rows_path),laws={m:lm.Law(refit_dir,cutoff,m,guard=guard) for m in lm.MODES})

def replay_game(gid,folder):
    """One game, three arms through the same call chain, scored: native, bridge, finalist ('C'). Writes arrays, scores and a hashed receipt."""
    folder=Path(folder).resolve();folder.mkdir(parents=True,exist_ok=False);pre,teams,seg,stints,on,box=backtest._W['inputs'];ref=reference(gid,seg);started=time.monotonic()
    arrays,hashes,rewrite={},{},{}
    for arm,law in (('native',None),('bridge',STATE['laws']['bridge']),('C',STATE['laws']['learned'])):
        arrays[arm],rewrite[arm]=run_arm(gid,STATE['rows'],law)
        with (folder/f'{arm}.npz').open('xb') as stream:np.savez_compressed(stream,**arrays[arm])
        hashes[f'{arm}.npz']=sha256_file(folder/f'{arm}.npz')
    scores,joint=fr.score_game(gid,ref,arrays,box,on,pre)
    for name,f in (('scores.parquet',scores),('joint.parquet',joint)):f.to_parquet(folder/name,index=False);hashes[name]=sha256_file(folder/name)
    receipt={'game_id':gid,'reference':ref,'hashes':hashes,'worlds':1000,'rewrite_seconds':rewrite,'seconds':time.monotonic()-started};create_json(folder/'receipt.json',receipt);return receipt

# ---------------------------------------------------------------------------------------------------- reading
def frames():
    """Retained native/bridge/two-pass finalist scores on the 56 games, plus the new single-pass arm labelled as the candidate."""
    s,j=dev.tables();keep=s[s.model.isin(['native','bridge'])];jk=j[j.model.isin(['native','bridge'])]
    new_s=[];new_j=[]
    for g in dev.new_ids()+dev.old_ids():
        f=DEV/'games'/g;r=read(f/'receipt.json')
        if any(sha256_file(f/n)!=h for n,h in r['hashes'].items()):raise ContractError('completed E2b game changed')
        new_s.append(pd.read_parquet(f/'scores.parquet'));new_j.append(pd.read_parquet(f/'joint.parquet'))
    new_s=pd.concat(new_s,ignore_index=True).assign(model='C',stage='single');new_j=pd.concat(new_j,ignore_index=True).assign(model='C',stage='single')
    two=s[s.model.eq('C')].assign(model='two_pass');jt=j[j.model.eq('C')].assign(model='two_pass')
    both=pd.concat([keep,new_s],ignore_index=True);bj=pd.concat([jk,new_j],ignore_index=True)
    both['key']=both.entity+'/'+both.stat;return both,bj,two.assign(key=two.entity+'/'+two.stat),jt

def summarise():
    s,j,two,_=frames();out={'games':int(s.game_id.nunique()),'comparisons':{}}
    for ref in ('native','bridge'):
        res={'changes':{},'critical':{},'coverage80':{},'joint':{}}
        for k in dev.KEYS:
            q=s[s.key.eq(k)];b,c=q[q.model.eq(ref)],q[q.model.eq('C')];z=interval(metrics.paired_frame(b,c),15);z['relative']=z['change']/float(b.crps.mean())
            z['base_crps']=float(b.crps.mean());z['candidate_crps']=float(c.crps.mean());z['halves']={h:float(c[h].mean()-b[h].mean()) for h in ('crps_half1','crps_half2')};res['changes'][k]=z
        for k in ('player/pts','player/fg3m','player/min'):
            q=s[s.key.eq(k)&s.role.eq('star')];b,c=q[q.model.eq(ref)],q[q.model.eq('C')];z=interval(metrics.paired_frame(b,c),15);z['relative']=z['change']/float(b.crps.mean());z['rows']=len(b);z['games']=int(b.game_id.nunique());res['critical'][k]=z
        for k in dev.COVERAGE:
            q=s[s.key.eq(k)];res['coverage80'][k]=float(coverage(q[q.model.eq(ref)],q[q.model.eq('C')])['change'])
        for k in ('win_brier','energy'):
            a=j[j.model.eq('C')].set_index('game_id').sort_index();b=j[j.model.eq(ref)].set_index('game_id').sort_index();d=(a[k]-b[k]);res['joint'][k]={'mean_change':float(d.mean()),'games':len(d)}
        out['comparisons'][ref]=res
    equivalence={}
    for k in dev.KEYS:     # information only: single-pass finalist against the two-pass finalist E2 already passed
        b=two[two.key.eq(k)];c=s[s.key.eq(k)&s.model.eq('C')];z=metrics.paired_frame(b,c);equivalence[k]={'relative_change_vs_two_pass':float((c.crps.mean()-b.crps.mean())/b.crps.mean()),'mean_change':float(z['change'].mean())}
    out['single_vs_two_pass']=equivalence;out['decision']=dev.decide({'comparisons':out['comparisons']});return out

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['reproduce','develop','summarise']);p.add_argument('--jobs',type=int,default=10);p.add_argument('--games',type=int,default=2);p.add_argument('--receipt',type=Path);a=p.parse_args()
    if not 1<=a.jobs<=10:raise ContractError('worker budget')
    if a.stage=='reproduce':
        result=reproduce(oracle.plan_ids()[0][:a.games]);print(json.dumps(result,indent=1))
        if a.receipt:
            if a.receipt.exists():raise FileExistsError(a.receipt)
            create_json(a.receipt,{'kind':'C11 E2b native reproduction: option off equals the retained native worlds','games':result,'all_identical':all(r['identical'] for r in result),
                'engine':'folds/v1.2d_F4_all, r3 runtime, F4 clock pools, seed key v1.2d_F4, one table per world, Rule 3 observer (analysis/c2_engine_runner.py reference arm)','worlds_spent':1000*len(result),
                'sources':{p:sha256_file(ROOT/p) for p in ('analysis/c11_single.py','scripts/learned_minutes.py','scripts/engine.py')},'production_changed':False})
    elif a.stage=='develop':develop(a.jobs)
    else:
        if SCORES.exists():raise FileExistsError(SCORES)
        out=summarise();out['production_changed']=False;create_json(SCORES,out);print(json.dumps(out['decision'],indent=1))
