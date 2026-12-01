"""C11 viability: how much forecast skill could perfect rotation knowledge ever buy?

Two realised-input oracles run through the unchanged event engine on exposed development games:
  rotation: the recorded on-court five at every regulation second (full timing/lineup structure);
  minutes:  the recorded regulation minutes only, decoded by C05's exact decoder from native shapes.
Both are upper bounds, not forecasts: recorded rotations carry information about the realised game (blowouts, fouls).
References are the stored native worlds and, on the 20 C05 games, C05's retained bridge/learned-minute arms.
Nothing here fits, tunes or promotes a model.
"""
from __future__ import annotations
import argparse,sys,time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor,as_completed
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from analysis import c10_data as panel_data,c02_rollout as old,c01_contexts as context,c01_metrics as metrics
from analysis.c04_rollout import native,score
from analysis.c05_rollout import decoder
from analysis.c04_compare import interval
from analysis.c01_workbench import read,create_json,read_panel,FEATURES,TEAMS
from analysis.c01_core import ContractError
from basketball_common import sha256_file
WORK=ROOT/'data/derived/experiments/c11_rotation_process_v1/oracle'
C05=ROOT/'data/derived/experiments/c05_joint_role_laws_v1'
STINTS=ROOT/'data/derived/history/2026/stints.parquet'
STATE={}

def panel():
    """Pinned 200 exposed development games in ET date/game ID order (development only; never confirmation)."""
    p=panel_data.verify();refs=sorted(p['references'],key=lambda r:(r['date_et'],r['game_id']))
    return [r['game_id'] for r in refs],{r['game_id']:r for r in refs}

def plan_ids():
    """V1a: the 20 C05 games (retained bridge/learned-minute arms). V1b: every fifth of the other 180 in ET date/game ID order."""
    ids,_=panel();first=read(C05/'short_plan.json')['game_ids'];rest=[g for g in ids if g not in set(first)]
    if len(first)!=20 or set(first)-set(ids):raise ContractError('C05 retained games not inside the development panel')
    return first,rest[::5]

def actual_schedule(ref,stints):
    """Recorded fives per regulation second as (2,2880,5) global player indices, plus recorded regulation minutes.
    Fails closed on unmappable players or any second without exactly five players; nothing is repaired."""
    ids=ref['captured_player_ids'];side=np.array(ref['captured_sides']);index={p:i for i,p in enumerate(ids)}
    s=stints[stints.game_id.eq(ref['game_id'])]
    if s.empty:raise ContractError('no recorded stints')
    missing=set(s.player.astype(str))-set(index)
    if missing:raise ContractError(f'recorded player absent from engine roster: {sorted(missing)}')
    teams={'home':ref['home'],'away':ref['away']};table=np.empty((2,2880,5),np.int16);seconds=np.zeros(len(ids))
    for k,label in enumerate(('home','away')):
        t=s[s.team.astype(str).eq(str(teams[label]))]
        if t.empty:raise ContractError('team stints missing')
        on=np.zeros((len(ids),2880),bool)
        for pid,a,b in zip(t.player.astype(str),t.start_t.clip(0,2880),t.end_t.clip(0,2880)):
            lo,hi=int(np.ceil(a-1e-9)),int(np.ceil(b-1e-9))
            if (on[index[pid],lo:hi]).any():raise ContractError('overlapping recorded stints')
            on[index[pid],lo:hi]=True
        if (side[[index[p] for p in t.player.astype(str).unique()]]!=k).any():raise ContractError('recorded player on wrong side')
        if not (on.sum(0)==5).all():raise ContractError('recorded second without exactly five players')
        # np.nonzero on the transposed mask lists each second's five in index order; table rows are second-aligned.
        table[k]=np.nonzero(on.T)[1].reshape(2880,5).astype(np.int16);seconds+=on.sum(1)
    return table,seconds/60

def init():
    from analysis import c01_benchmark as bench
    bench.pinned();p=panel_data.verify();ids=p['game_ids'];e,_=context.load_engine(ids)
    old.STATE.update(engine=e,refs={r['game_id']:r for r in p['references']},pre=read_panel(ROOT/FEATURES,ids),teams=read_panel(ROOT/TEAMS,ids),
        causal=read_panel(old.data.PROFILE,ids),causal_teams=read_panel(old.data.PROFILE.parent/'team_pregame.parquet',ids),
        box={g:f for g,f in pd.read_parquet(bench.WORK/'box.parquet').groupby('game_id')},on={g:f for g,f in pd.read_parquet(bench.WORK/'on.parquet').groupby('game_id')})
    STATE['stints']=pd.read_parquet(STINTS).assign(game_id=lambda f:f.game_id.astype(str))

def generate(gid,arms,worlds=1000):
    s=old.STATE;ref=s['refs'][gid];g=context.make_game(ref,s['pre'],s['teams']);tables,combo,error=context.stored_schedules(ROOT/ref['capture'])
    table,minutes=actual_schedule(ref,STATE['stints']);e=s['engine'];out={'native':native(ref)};times={};fits={}
    for arm in arms:
        t=time.monotonic()
        if arm=='rotation':tab,comb=table,np.tile(np.array([[0,1]]),(worlds,1));fit={'mean_absolute_minutes':0.0}
        elif arm=='minutes':tab,comb,fit=decoder(g,tables,combo,np.tile(minutes,(worlds,1)))
        else:raise ContractError('unknown oracle arm')
        g.expected=minutes.copy();g.lineup_tables=lambda available,rng,fit_offsets=None,tab=tab,comb=comb:(tab,comb)
        e.world_observer=context.ZoneObserver();e.simulate(g,worlds,old.seed(gid));a=old.capture_arrays(g,e.last);a['recorded_minutes']=minutes;out[arm]=a;times[arm]=time.monotonic()-t;fits[arm]=fit
    return out,times,fits,error

def job(gid,arms,sig):
    folder=WORK/'games'/gid;folder.mkdir(parents=True,exist_ok=False)
    try:arrays,times,fits,error=generate(gid,arms)
    except ContractError as exc:
        create_json(folder/'receipt.json',{'game_id':gid,'excluded':str(exc),'signature':sig});return {'game_id':gid,'excluded':str(exc)}
    hashes={}
    for arm,a in arrays.items():
        if arm=='native':continue
        with (folder/f'{arm}.npz').open('xb') as stream:np.savez_compressed(stream,**a)
        hashes[f'{arm}.npz']=sha256_file(folder/f'{arm}.npz')
    rows,joint=score(gid,arrays)
    for name,f in [('scores.parquet',rows),('joint.parquet',joint)]:f.to_parquet(folder/name,index=False);hashes[name]=sha256_file(folder/name)
    r={'game_id':gid,'arms':list(arrays),'new_worlds':1000*len(arms),'seconds_by_arm':times,'decoder_fit_errors':fits,'schedule_discretisation':error,'hashes':hashes,'signature':sig}
    create_json(folder/'receipt.json',r);return r

def signature():
    paths=[ROOT/'analysis/c11_oracle.py',STINTS,ROOT/'scripts/engine.py',ROOT/'scripts/foul_out.py',C05/'short_plan.json']
    return {'sources':{str(p.relative_to(ROOT)):sha256_file(p) for p in paths},'fixed_engine':old.signature()}

def run(jobs):
    a,b=plan_ids();sig=signature();WORK.mkdir(parents=True,exist_ok=True);plan=WORK/'plan.json'
    expected={'v1a_games':a,'v1b_games':b,'arms':{'v1a':['rotation','minutes'],'v1b':['rotation']},'signature':sig,'new_world_ceiling':1000*(2*len(a)+len(b))}
    if not plan.exists():create_json(plan,expected)
    elif read(plan)!=expected:raise ContractError('oracle plan/sources changed since freeze')
    work=[(g,('rotation','minutes')) for g in a]+[(g,('rotation',)) for g in b]
    pending=[(g,x) for g,x in work if not (WORK/'games'/g/'receipt.json').exists()];start=time.monotonic();done=len(work)-len(pending)
    for g,_ in pending:
        if (WORK/'games'/g).exists():raise ContractError('partial oracle game requires inspection')
    with ProcessPoolExecutor(max_workers=jobs,initializer=init) as pool:
        for f in as_completed([pool.submit(job,g,x,sig) for g,x in pending]):
            r=f.result();done+=1;print('C11 oracle',done,'/',len(work),round(time.monotonic()-start,1),'s',r.get('excluded') or r['seconds_by_arm'],flush=True)

def relative(base,cand,bootstrap=True):
    pair=metrics.paired_frame(base,cand);z=metrics.bootstrap_change(pair);z['relative']=z['change']/float(base.crps.mean());z['relative_ci95_game']=[x/float(base.crps.mean()) for x in z['ci95_game']]
    z['base_crps']=float(base.crps.mean());z['candidate_crps']=float(cand.crps.mean());return z

def summarise():
    """Paired CRPS changes (negative = oracle better). Primary: rotation oracle vs native, team points, all included games."""
    a,b=plan_ids();rows={};excluded={}
    for stage,ids in (('v1a',a),('v1b',b)):
        for g in ids:
            f=WORK/'games'/g;r=read(f/'receipt.json')
            if 'excluded' in r:excluded[g]=r['excluded'];continue
            if any(sha256_file(f/n)!=h for n,h in r['hashes'].items()):raise ContractError('completed oracle game changed')
            rows[g]=(stage,pd.read_parquet(f/'scores.parquet'))
    frames=[s.assign(stage=st) for st,s in rows.values()]
    scores=pd.concat(frames,ignore_index=True)
    # C05's retained arms on the V1a games share truth, keys and scoring code.
    extra=[]
    for g,(st,_) in rows.items():
        if st=='v1a':
            c=pd.read_parquet(C05/'games'/g/'scores.parquet');extra.append(c[c.model.isin(['bridge','C'])].assign(stage='v1a'))
    scores=pd.concat([scores]+extra,ignore_index=True);scores['entity_stat']=scores.entity+'/'+scores.stat
    out={'games_included':{'v1a':sum(s=='v1a' for s,_ in rows.values()),'v1b':sum(s=='v1b' for s,_ in rows.values())},'excluded':excluded,'contrasts':{}}
    keys=['team/points','game/total','game/margin','player/pts','player/min','player/reb','player/ast','player/fg3m']
    def contrast(name,cand,ref,stage=None):
        res={}
        for k in keys:
            q=scores[scores.entity_stat.eq(k)]
            if stage:q=q[q.stage.eq(stage)]
            base=q[q.model.eq(ref)];c=q[q.model.eq(cand)];common=set(base.game_id)&set(c.game_id)
            base,c=base[base.game_id.isin(common)],c[c.game_id.isin(common)]
            if len(common)<2:continue
            res[k]=relative(base,c)
            res[k]['halves']={h:float(c[h].mean()-base[h].mean()) for h in ('crps_half1','crps_half2')}
        out['contrasts'][name]=res
    contrast('rotation_vs_native_all','rotation','native');contrast('rotation_vs_native_v1a','rotation','native','v1a');contrast('rotation_vs_native_v1b','rotation','native','v1b')
    contrast('minutes_vs_native_v1a','minutes','native','v1a');contrast('rotation_vs_bridge_v1a','rotation','bridge','v1a');contrast('minutes_vs_bridge_v1a','minutes','bridge','v1a')
    contrast('rotation_vs_minutes_v1a','rotation','minutes','v1a');contrast('rotation_vs_learned_minutes_C_v1a','rotation','C','v1a');contrast('learned_minutes_C_vs_native_v1a','C','native','v1a')
    contrast('bridge_vs_native_v1a','bridge','native','v1a')
    primary=out['contrasts']['rotation_vs_native_all']['team/points']['relative'];timing=out['contrasts']['rotation_vs_minutes_v1a']['team/points']['relative']
    out['decision']={'primary_rotation_vs_native_team_points_relative':primary,'timing_beyond_minutes_team_points_relative_v1a':timing,
        'rule':'GO iff primary <= -0.025 AND timing beyond minutes <= -0.010','go':bool(primary<=-0.025 and timing<=-0.010)}
    return out

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('stage',choices=['run','summarise']);a.add_argument('--jobs',type=int,default=10);x=a.parse_args()
    if not 1<=x.jobs<=10:raise ContractError('worker budget')
    if x.stage=='run':run(x.jobs)
    else:
        import json;out=summarise();target=ROOT/'analysis/experiments/20261201_c11_oracle_v1.json'
        if target.exists():raise FileExistsError(target)
        create_json(target,out);print(json.dumps(out['decision'],indent=1))
