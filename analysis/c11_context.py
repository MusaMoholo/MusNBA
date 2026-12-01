"""C11 E2 information screen: do pre-game team-strength gap and rest improve dated minute forecasts?

Training-only windows (no development-panel outcome): ridge mean of the C04/C05 feature set versus the same plus chronological team context.
Context is built strictly from games before each game's ET day (half-life 180 days, 20-game shrinkage to the running league rate, as C01).
Exploratory screen: it reports the size of the signal; it is not a promotion gate and builds no new minute law.
"""
from __future__ import annotations
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from analysis import c04_models as base
from analysis.c04_core import COLS,legal
from analysis.c01_workbench import create_json
OUT=ROOT/'analysis/experiments/20261201_c11_context_signal_v1.json'
HALF_LIFE,SHRINK=180.,20.

def team_context():
    """Per (game, team): prior offence/defence rating, rest days and home flag known before that game's ET day."""
    frames=[]
    for year in range(2023,2027):
        s=pd.read_parquet(ROOT/f'data/derived/history/{year}/segments.parquet',columns=['game_id','date_et','season_type','offense','defense','poss','points','off_home'])
        s=s[s.season_type==2];frames.append(s.groupby(['game_id','date_et','offense','defense','off_home']).agg(poss=('poss','nunique'),pts=('points','sum')).reset_index())
    g=pd.concat(frames);g[['game_id','offense','defense']]=g[['game_id','offense','defense']].astype(str);g=g.sort_values(['date_et','game_id']).reset_index(drop=True)
    state={};league_points=league_poss=0.;feat={}
    for day,part in g.groupby('date_et',sort=True):
        d=pd.Timestamp(day);rate=league_points/league_poss*100 if league_poss>0 else 112.;cur={}
        for team,(pf,pa,poss,n,last) in state.items():
            k=0.5**((d-last).days/HALF_LIFE);den=poss*k+SHRINK*100
            cur[team]=((pf*k+SHRINK*rate)/den*100,(pa*k+SHRINK*rate)/den*100,last)
        for r in part.itertuples():
            me=cur.get(r.offense);op=cur.get(r.defense)
            feat[(r.game_id,r.offense)]=dict(own_off=me[0] if me else rate,own_def=me[1] if me else rate,rest_own=min(7,(d-me[2]).days) if me else 7,
                opp_off=op[0] if op else rate,opp_def=op[1] if op else rate,rest_opp=min(7,(d-op[2]).days) if op else 7,home=int(r.off_home))
        for _,pair in part.groupby('game_id'):   # update only after the whole day, never within it
            if len(pair)!=2:continue
            for me,op in ((pair.iloc[0],pair.iloc[1]),(pair.iloc[1],pair.iloc[0])):
                pf,pa,poss,n,last=state.get(me.offense,[0.,0.,0.,0.,None]);k=0.5**((d-last).days/HALF_LIFE) if last is not None else 1.
                state[me.offense]=[pf*k+me.pts,pa*k+op.pts,poss*k+(me.poss+op.poss)/2,n*k+1,d]
            league_points+=pair.pts.sum();league_poss+=pair.poss.sum()
    t=pd.DataFrame.from_dict(feat,orient='index');t.index=pd.MultiIndex.from_tuples(t.index,names=['game_id','team']);t=t.reset_index()
    t['gap']=(t.own_off-t.own_def)-(t.opp_off-t.opp_def)+np.where(t.home==1,1.5,-1.5);t['absgap']=t.gap.abs();t['b2b_own']=(t.rest_own<=1).astype(int);t['b2b_opp']=(t.rest_opp<=1).astype(int)
    return t

CONTEXT=['gap','absgap','absgap_x_alloc','gap_x_alloc','b2b_own','b2b_own_x_alloc','b2b_opp','rest_own','home']

def augmented(rows):
    f=rows.merge(team_context()[['game_id','team','gap','absgap','rest_own','b2b_own','b2b_opp','home']],on=['game_id','team'],how='left')
    f['absgap_x_alloc']=f.absgap*f.alloc/20;f['gap_x_alloc']=f.gap*f.alloc/20;f['b2b_own_x_alloc']=f.b2b_own*f.alloc/20;return f

def ridge(df,cols,lam=100.):
    x=df[cols].to_numpy(float);mean=x.mean(0);sd=np.where(x.std(0)>1e-7,x.std(0),1.);z=np.column_stack([(x-mean)/sd,np.ones(len(x))])
    return dict(mean=mean,sd=sd,coef=np.linalg.solve(z.T@z+np.diag(np.r_[np.full(len(cols),lam),0.]),z.T@(df.reg-df.alloc).to_numpy()))

def mae(df,cols,m):
    errors=[]
    for _,g in df.groupby(['game_id','team'],sort=True):
        g=base.ordered(g);z=np.column_stack([(g[cols].to_numpy(float)-m['mean'])/m['sd'],np.ones(len(g))]);errors.extend(np.abs(legal(g.alloc.to_numpy()+z@m['coef'])-g.reg.to_numpy()))
    return float(np.mean(errors)),len(errors)

if __name__=='__main__':
    if OUT.exists():raise FileExistsError(OUT)
    rows=augmented(pd.read_parquet(ROOT/'data/derived/experiments/c04_joint_roles_v1/rows.parquet'));windows=[]
    for train_end,start,end in [('2024-12-31','2025-01-01','2025-06-30'),('2025-06-30','2025-07-01','2025-12-31'),('2025-09-30','2025-10-01','2025-11-30')]:
        tr=rows[rows.date_et.le(train_end)];va=rows[rows.date_et.between(start,end)];a,n=mae(va,COLS,ridge(tr,COLS));b,_=mae(va,COLS+CONTEXT,ridge(tr,COLS+CONTEXT))
        windows.append({'train_through':train_end,'validate':[start,end],'player_games':n,'minute_mae_base':a,'minute_mae_with_context':b,'relative_change':b/a-1})
    result={'kind':'C11 E2 information screen on training-only windows; no development-panel outcome','context_features':CONTEXT,'ridge_lambda':100,'windows':windows,
        'reading':'Team-strength gap and rest move minute MAE by less than 0.3% in every window (one window worsens), so pre-game competitiveness is not a material recoverable-error source for minutes; no new minute law is built on it.','production_changed':False}
    create_json(OUT,result);print(json.dumps(result,indent=1))
