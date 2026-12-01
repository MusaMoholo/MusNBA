"""C11 E2 actual-participant replay on current-season sources: native capture, bridge and finalist arms.

Reuses the development path unchanged: `backtest.run_game` through `rule3_confirmation.paired_game` (native world capture with per-segment fives),
then C05's exact decoder on stored-schedule tables for the bridge (native minutes) and finalist (learned minutes) arms. Only the data readers are new:
production feature variant, current-season segments/stints/on-court/box. Wire and test on exposed games; scoring a game dated on or after the
first confirmation date before the freeze opens it.
"""
from __future__ import annotations
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from unittest.mock import patch
from basketball_common import DERIVED,read_json,sha256_file
from scripts import backtest,engine,minutes,rotations
from analysis import rule3_confirmation as paired
from analysis.c01_core import ContractError
BOX_MAP={'points':'pts','rebounds':'reb','assists':'ast','field_goals_attempted':'fga','field_goals_made':'fgm','three_point_field_goals_attempted':'fg3a',
         'three_point_field_goals_made':'fg3m','free_throws_attempted':'fta','turnovers':'tov','offensive_rebounds':'oreb'}

def read_tables(first,last):
    """Inputs shaped like backtest.load_inputs for the current season: pregame rows of the production feature variant, segments, stints, on-court, box."""
    spec=read_json(ROOT/'models/v1.3.json');features=Path(spec['default']['features']).parent if spec.get('default',{}).get('features') else DERIVED/'features'
    window=lambda f:f[(f.date_et>=first)&(f.date_et<=last)]
    pre=window(pd.read_parquet(features/'pregame.parquet'));teams=window(pd.read_parquet(features/'team_pregame.parquet'))
    seg=window(pd.read_parquet(DERIVED/'segments.parquet',columns=['game_id','date_et','season','season_type','game_ok','offense','defense','off_home','poss','points','period']))
    stints=pd.concat([pd.read_parquet(DERIVED/'history'/'2026'/'stints.parquet'),pd.read_parquet(DERIVED/'rotations'/'stints.parquet')],ignore_index=True)
    on=pd.read_parquet(DERIVED/'rotations'/'on_court.parquet',columns=['game_id','player','sec'])
    pg=pd.read_csv(DERIVED/'player_games.csv',dtype={'game_id':str,'player_id':str,'team_id':str});pg=pg[(pg.date_et>=first)&(pg.date_et<=last)]
    box=pd.DataFrame({'game_id':pg.game_id,'athlete_id':pg.player_id,'team_id':pg.team_id,'minutes':pg['min'],**{k:pg[v] for k,v in BOX_MAP.items()}})
    box=box.assign(player=box.athlete_id.astype(str),team=box.team_id.astype(str))
    periods=pd.read_csv(DERIVED/'player_periods.csv',usecols=['game_id','team_id','period','pts'],dtype={'game_id':str,'team_id':str})
    return pre,teams,seg,stints,on,box,periods

def init(first,last,worlds=1000,seed_key='c11-e2-v1'):
    """Per-process state mirroring backtest._init with the production engine and current-season readers."""
    backtest._W.clear();pre,teams,seg,stints,on,box,periods=read_tables(first,last)
    eng=engine.Engine();m=minutes.build(first,include_current=True);m['by_game']=m['rows'].set_index(['game_id','player'])
    backtest._W.update({'engine':eng,'mod':engine,'inputs':(pre,teams,seg,stints,on,box),'worlds':worlds,'teams':json.loads((DERIVED/'teams.json').read_text()),'rotation':'targets',
        'known_starters':False,'periods':periods.groupby(['game_id','team_id','period'])['pts'].sum(),'player_periods':None,'flow_diagnostics':False,'stream':None,'seed_key':seed_key,
        'strict_minute_targets':False,'capture_substitution_worlds':False,'minutes':m})
    return eng

def native(gid,folder):
    """Native arm: the production engine with Rule 3 capture of every segment's fives (same call chain as the development references)."""
    folder=Path(folder).resolve();folder.mkdir(parents=True,exist_ok=True);result=paired.paired_game((gid,str(folder)),labels=('control',),corrected=(True,),persist=False);entry=result['outputs']['control']
    return {'capture':entry['capture'],'sha256':entry['sha256'],'result':entry['result']}

def reference(gid,entry,seg,pre):
    """Descriptor in the shape C05's arms consume."""
    s=seg[seg.game_id==gid];home=str(s.loc[s.off_home,'offense'].iloc[0]);away=str(s.loc[~s.off_home,'offense'].iloc[0]);points={t:int(s.loc[s.offense==t,'points'].sum()) for t in (home,away)}
    with np.load(ROOT/entry['capture'],allow_pickle=False) as z:ids=[str(x) for x in z['player_ids']];sides=z['side'].tolist()
    return {'game_id':gid,'date_et':str(s.date_et.iloc[0]),'home':home,'away':away,'official_points':points,'actual_ot':int(s.period.max()>4),'worlds':1000,
        'capture':entry['capture'],'capture_sha256':entry['sha256'],'captured_player_ids':ids,'captured_sides':sides}


def minute_draws(gid,ref,rows,predictor,guard=True):
    """Native regulation minutes per world (from the capture) and the finalist's learned-minute draws, same seeds as C05's draws."""
    from analysis.c05_screen import seed
    with np.load(ROOT/ref['capture'],allow_pickle=False) as z:native_minutes=z['minutes'][:1000,:,:4].sum(2).astype(float);side=z['side'];ids=[str(x) for x in z['player_ids']]
    part=rows[rows.game_id.eq(gid)].set_index('player');missing=set(ids)-set(part.index)
    if missing:raise ContractError(f'feature rows missing for captured players: {sorted(missing)[:3]}')
    part=part.loc[ids].reset_index();learned=np.zeros_like(native_minutes)
    for s in (0,1):
        take=np.flatnonzero(side==s);rng=np.random.default_rng(seed(gid,s))
        learned[:,take]=predictor.draw(part.iloc[take],len(native_minutes),rng,**({} if guard else {'training':True}))
    return native_minutes,learned

def arms(gid,ref,pre,teams,engine_,native_minutes,learned,worlds=1000):
    """Bridge (native minutes) and finalist (learned minutes) through C05's decoder on the native capture's stored schedules; same engine, seeds, observer."""
    from analysis import c01_contexts as context,c02_rollout as old
    from analysis.c05_rollout import decoder
    g=context.make_game(ref,pre,teams);tables,combo,error=context.stored_schedules(ROOT/ref['capture']);out={};fits={}
    for arm,target in (('bridge',native_minutes),('C',learned)):
        tab,comb,fit=decoder(g,tables,combo,target);g.expected=target.mean(0);g.lineup_tables=lambda available,rng,fit_offsets=None,tab=tab,comb=comb:(tab,comb)
        engine_.world_observer=context.ZoneObserver();engine_.simulate(g,worlds,old.seed(gid));a=old.capture_arrays(g,engine_.last);a['target_minutes']=target;a['scheduled_minutes']=np.stack([(tab[comb[:,g.side[i]]]==i).sum((1,2))/60 for i in range(g.n)],axis=1);out[arm]=a;fits[arm]=fit
    return out,fits,error

def native_arrays(ref):
    from analysis.c04_rollout import native as stored
    return stored(ref)

def score_game(gid,ref,arrays,box,on,pre):
    """C05's scorer on current-season truth: box scores, reconstructed on-court seconds and prior roles."""
    from analysis import c02_rollout as old
    from analysis.c05_rollout import score
    b=box[box.game_id==gid];b=b.assign(athlete_id=b.athlete_id.astype('int64'))
    old.STATE.update(refs={gid:ref},box={gid:b},on={gid:on[on.game_id==gid]},causal=pre[pre.game_id==gid])
    return score(gid,arrays)


def replay_game(gid,folder,predictor,rows,worlds=1000,guard=True):
    """One game, three arms, scored: native capture, bridge, finalist. `init()` must have run in this process. Writes arrays, scores and a hashed receipt."""
    from analysis.c01_workbench import create_json
    folder=Path(folder).resolve();folder.mkdir(parents=True,exist_ok=False);pre,teams,seg,stints,on,box=backtest._W['inputs']
    entry=native(gid,folder);ref=reference(gid,entry,seg,pre);native_minutes,learned=minute_draws(gid,ref,rows,predictor,guard)
    if len(native_minutes)!=worlds:raise ContractError('native capture world count differs from the plan')
    out,fits,error=arms(gid,ref,pre,teams,backtest._W['engine'],native_minutes,learned,worlds);arrays={'native':native_arrays(ref),**out};hashes={'native.npz':entry['sha256']}
    for arm,a in out.items():
        with (folder/f'{arm}.npz').open('xb') as stream:np.savez_compressed(stream,**a)
        hashes[f'{arm}.npz']=sha256_file(folder/f'{arm}.npz')
    scores,joint=score_game(gid,ref,arrays,pd.concat([backtest._W['inputs'][5]]),backtest._W['inputs'][4],pre)
    for name,f in (('scores.parquet',scores),('joint.parquet',joint)):f.to_parquet(folder/name,index=False);hashes[name]=sha256_file(folder/name)
    receipt={'game_id':gid,'reference':ref,'decoder_fit_errors':fits,'schedule_discretisation':error,'hashes':hashes,'worlds':worlds}
    create_json(folder/'receipt.json',receipt);return receipt


if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser(description='Replay one finished game with the native, bridge and finalist arms (one fresh process).')
    ap.add_argument('--game',required=True);ap.add_argument('--first',required=True);ap.add_argument('--last',required=True);ap.add_argument('--rows',type=Path,required=True)
    ap.add_argument('--refit',type=Path,required=True);ap.add_argument('--cutoff',required=True);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--worlds',type=int,default=1000)
    ap.add_argument('--no-guard',action='store_true',help='wiring on an already-fitted game only');a=ap.parse_args()
    from analysis import c11_refit as refit
    init(a.first,a.last,a.worlds);r=replay_game(a.game,a.output,refit.predictor(a.refit,a.cutoff),pd.read_parquet(a.rows),a.worlds,guard=not a.no_guard);print(r['hashes'])
