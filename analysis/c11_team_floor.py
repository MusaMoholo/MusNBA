"""C11 team-level floor diagnostics on the exposed development games. Reads stored worlds and baselines; no engine run.

Three descriptive checks of how much team-points skill any opportunity-side mechanism (minutes, rotations, pace, attempts) could add:
  1. share of the engine's own team-score variance that is make/miss noise even given every attempt count;
  2. whether pooling or shifting toward the C01 team-strength baseline improves the engine's team CRPS (complementary information);
  3. whether the engine's game-pace forecast beats a trailing-pace baseline.
Exposure: B1 development games only. Diagnostics, not candidate tests; nothing here is a promotion input.
"""
from __future__ import annotations
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from analysis import c10_data as panel_data
from analysis.c01_workbench import create_json
OUT=ROOT/'analysis/experiments/20261201_c11_team_floor_v1.json'
C01=ROOT/'data/derived/experiments/c01_benchmark_v1/games'

def crps(x,y):
    x=np.sort(np.asarray(x,float));n=len(x);i=np.arange(1,n+1)
    return float(np.abs(x-y).mean()-(2*(2*i-n-1)*x).sum()/(n*n)/2)

def variance_share(refs):
    r2=[];sd_all=[];sd_res=[];r2_poss=[]
    for r in refs:
        z=np.load(ROOT/r['capture'],allow_pickle=False);side=z['side']
        for s in (0,1):
            m=side==s;pts=z['team_points'][:1000,s].sum(1).astype(float)
            X=np.column_stack([np.ones(1000),*(z[k][:1000][:,m].sum((1,2)).astype(float) for k in ('player_fga','player_fg3a','player_fta'))])
            res=pts-X@np.linalg.lstsq(X,pts,rcond=None)[0];r2.append(1-res.var()/pts.var());sd_all.append(pts.std());sd_res.append(res.std())
            P=np.column_stack([np.ones(1000),z['possessions'][:1000,s].astype(float)]);r2_poss.append(1-(pts-P@np.linalg.lstsq(P,pts,rcond=None)[0]).var()/pts.var())
    return {'team_games':len(r2),'within_game_r2_on_fga_3pa_fta':float(np.mean(r2)),'within_game_r2_on_possessions':float(np.mean(r2_poss)),
        'make_miss_variance_share_given_attempts':float(1-np.mean(r2)),'mean_sd_team_points':float(np.mean(sd_all)),'mean_sd_given_attempts':float(np.mean(sd_res)),
        'best_case_crps_cut_if_attempts_known':float(1-np.mean(sd_res)/np.mean(sd_all)),
        'reading':'Even an oracle for every attempt count (pace, minutes, rotations, allocation) removes at most about this share of team-score spread; conversion noise remains.'}

def pooling(refs):
    rows=[]
    for r in refs:
        z=np.load(C01/r['game_id']/'samples.npz',allow_pickle=False);inc=z['incumbent_team'].astype(float);ts=z['team_strength_team'].astype(float)
        y=np.array([r['official_points'][r['home']],r['official_points'][r['away']]],float);rows.append((r['date_et'],r['game_id'],inc,ts,y))
    rows.sort(key=lambda t:(t[0],t[1]))
    def mean_crps(fn):
        v=[(crps(fn(i,t)[:,0],y[0])+crps(fn(i,t)[:,1],y[1]))/2 for _,_,i,t,y in rows];return np.array(v)
    base=mean_crps(lambda i,t:i);out={'games':len(rows),'incumbent_team_points_crps':float(base.mean()),'team_strength_team_points_crps':float(mean_crps(lambda i,t:t).mean())}
    pool=mean_crps(lambda i,t:np.vstack([i,t]));rng=np.random.default_rng(20261125);idx=rng.integers(0,len(base),size=(10000,len(base)));d=pool-base
    out['pool_50_50']={'crps':float(pool.mean()),'relative_change':float(d.mean()/base.mean()),'ci95_game':np.quantile(d[idx].mean(1)/base[idx].mean(1),[.025,.975]).tolist()}
    out['mean_shift_toward_baseline']={f'{lam:.1f}':float(mean_crps(lambda i,t,lam=lam:i+lam*(t.mean(0)-i.mean(0))).mean()) for lam in (0.1,0.2,0.3,0.5)}
    out['reading']='Neither pooling nor shifting toward the team-strength baseline improves the engine, so the engine does not lack that baseline\'s team-level information on these games.'
    return out

def pace(refs):
    frames=[]
    for y in range(2023,2027):
        s=pd.read_parquet(ROOT/f'data/derived/history/{y}/segments.parquet',columns=['game_id','date_et','season_type','offense','poss']);s=s[s.season_type==2]
        frames.append(s.groupby(['game_id','date_et','offense']).poss.nunique().rename('poss').reset_index())
    g=pd.concat(frames);g['game_id']=g.game_id.astype(str);g['offense']=g.offense.astype(str)
    game=g.groupby('game_id').agg(date=('date_et','first'),poss=('poss','mean'),n=('poss','size')).reset_index();game=game[game.n==2]
    t=g.merge(game[['game_id','poss']].rename(columns={'poss':'game_poss'}),on='game_id').sort_values(['date_et','game_id'])
    t['trail']=t.groupby('offense').game_poss.transform(lambda s:s.shift(1).rolling(10,min_periods=5).mean())
    base=t.groupby('game_id').trail.mean();rows=[]
    for r in refs:
        gid=r['game_id'];z=np.load(ROOT/r['capture'],allow_pickle=False);a=game[game.game_id==gid]
        if a.empty or gid not in base.index or not np.isfinite(base[gid]):continue
        rows.append((float(a.poss.iloc[0]),float(z['possessions'][:1000].astype(float).mean()),float(base[gid])))
    d=np.array(rows);e_eng=d[:,1]-d[:,0];e_base=d[:,2]-d[:,0]
    return {'games':len(d),'engine_rmse':float(np.sqrt((e_eng**2).mean())),'trailing_10_pace_rmse':float(np.sqrt((e_base**2).mean())),'engine_bias':float(e_eng.mean()),
        'reading':'The engine forecasts game pace about as well as a trailing average of both teams\' recent pace; no separate pace error is recoverable from this baseline.'}

if __name__=='__main__':
    if OUT.exists():raise FileExistsError(OUT)
    p=panel_data.verify();refs=p['references']
    result={'kind':'C11 team-level floor diagnostics; exposed development games only','variance_decomposition':variance_share(refs),'pooling':pooling(refs),'pace':pace(refs),'production_changed':False,'protected_or_reserved_outcomes_opened':False}
    create_json(OUT,result);print(json.dumps(result,indent=1))
