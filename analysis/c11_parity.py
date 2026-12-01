"""C11 E2 train/serve parity: the production module must reproduce the frozen research rows, draws and decoder exactly.

features  scripts/learned_minutes.ServingState (history through the day before) against the frozen feature rows, every per-player input and the roster-dependent
          allocation/aggregates, on every day of the 2026-27 development window plus a systematic sample of earlier days (all seasons, season openers included).
law       the production Law.draw against analysis/c05_models.Predictor family C on the same rows and seeds, and the production decoder against c05_core.schedule.
cohort    `features` on the confirmation games' days (run after the cohort completes; delivery requires it).
A deliberate fault (one feature moved by 1e-6) must be detected, so a pass is not an artefact of the comparison.
"""
from __future__ import annotations
import argparse,json,sys,time
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from analysis import c11_refit as refit,c05_core
from analysis.c01_workbench import create_json,read
from analysis.c01_core import ContractError
from basketball_common import sha256_file
from scripts import learned_minutes as lm
WORK=ROOT/'data/derived/experiments/c11_rotation_process_v1';REFIT=WORK/'refit_20261122';CUTOFF='2026-11-22'
OUT=ROOT/'analysis/experiments/20261201_c11_e2_parity_audit_v1.json'
AGGREGATES=['alloc','roster_n','healthy_sum','healthy_rank','mean10_sum','alloc_gap']

def compare(state,rows,law,tweak=None):
    """Largest absolute difference per input between the serving derivation and the frozen rows of one day."""
    worst={k:0. for k in lm.PLAYER+AGGREGATES};seen=0
    for (gid,team),part in rows.groupby(['game_id','team']):
        inputs={p:state.player(p,team) for p in part.player}
        if tweak:inputs[part.player.iloc[0]]=tweak(inputs[part.player.iloc[0]])
        for x in part.itertuples():
            for k in lm.PLAYER:worst[k]=max(worst[k],abs(inputs[x.player][k]-float(getattr(x,k))))
        g=SimpleNamespace(day=state.day,ids=list(part.player),law_inputs={'day':state.day,'players':inputs})
        f=law.roster(g,list(range(len(part)))).set_index('player').loc[part.player]
        for k in AGGREGATES:worst[k]=max(worst[k],float(np.max(np.abs(f[k].to_numpy(float)-part[k].to_numpy(float)))))
        seen+=len(part)
    return worst,seen

def features(days,rows,law):
    out={'days':len(days),'rows':0,'games':0,'max_abs_difference':{k:0. for k in lm.PLAYER+AGGREGATES},'seconds_per_day':0.}
    started=time.monotonic()
    for day in days:
        r=rows[rows.date_et.eq(day)];state=lm.ServingState(day);worst,seen=compare(state,r,law)
        out['rows']+=seen;out['games']+=int(r.game_id.nunique())
        for k,v in worst.items():out['max_abs_difference'][k]=max(out['max_abs_difference'][k],v)
    out['seconds_per_day']=(time.monotonic()-started)/max(1,len(days));out['exact']=all(v==0 for v in out['max_abs_difference'].values());return out

def fault_detected(rows,law):
    """Move one input of one player by 1e-6: the comparison must see it."""
    day=rows.date_et.iloc[len(rows)//2];r=rows[rows.date_et.eq(day)];state=lm.ServingState(day)
    worst,_=compare(state,r,law,tweak=lambda d:{**d,'mean10':d['mean10']+1e-6})
    return {'day':day,'detected':worst['mean10']>=0.9e-6,'observed_difference':worst['mean10']}

def law_parity(rows,law,games=40):
    pred=refit.predictor(REFIT,CUTOFF);groups=sorted(rows[rows.date_et.ge('2026-10-20')].groupby(['game_id','team']).groups);teams=groups[::max(1,len(groups)//games)][:games]
    equal=0
    for i,key in enumerate(teams):
        part=rows[rows.game_id.eq(key[0])&rows.team.eq(key[1])].reset_index(drop=True)
        g=SimpleNamespace(day='2026-11-30',ids=list(part.player),law_inputs={'day':'2026-11-30','players':{x.player:{k:float(getattr(x,k)) for k in lm.PLAYER} for x in part.itertuples()}})
        mine=law.draw(law.roster(g,list(range(len(part)))),300,np.random.default_rng(i));theirs=pred.draw(part.assign(date_et='2026-11-30'),300,np.random.default_rng(i))
        equal+=int(np.array_equal(mine,theirs))
    rng=np.random.default_rng(1);same=0;cases=100
    for _ in range(cases):
        n=int(rng.integers(8,15));target=lm.quantise(lm.legal(rng.uniform(0,42,n))[None,:])[0];pref=(rng.random((n,2880))<.4).astype(float)
        same+=int(np.array_equal(c05_core.schedule(target,pref),lm.schedule(target,pref)))
    return {'team_games':len(teams),'draws_identical':equal,'worlds_per_draw':300,'decoder_cases':cases,'decoder_identical':same,'exact':equal==len(teams) and same==cases}

def roster_sensitivity(rows,law,team_games=12):
    """No worlds: how the fitted law's mean minutes move when non-playing bench players are added to a real participant roster (a production roster includes them)."""
    groups=sorted(rows[rows.date_et.ge('2026-10-20')].groupby(['game_id','team']).groups);picked=groups[::max(1,len(groups)//team_games)][:team_games];out={k:[] for k in (0,2,4,6)}
    def minutes(part,extra):
        inputs={r.player:{k:float(getattr(r,k)) for k in lm.PLAYER} for r in part.itertuples()}
        for j in range(extra):inputs[f'bench{j}']={**{k:0. for k in lm.PLAYER},'n_history':30.,'last1':1.,'mean3':1.,'mean10':1.5,'sd10':2.,'ewm5':1.5,'ewm20':1.5,'days_since':2.,'healthy':2.,'cap':8.,'priority':2.}
        g=SimpleNamespace(day='2026-12-01',ids=list(inputs),law_inputs={'day':'2026-12-01','players':inputs});f=law.roster(g,list(range(len(g.ids))))
        return pd.Series(lm.legal(lm.ridge_mean(f,law.mean)),index=f.player)
    for gid,team in picked:
        part=rows[rows.game_id.eq(gid)&rows.team.eq(team)].reset_index(drop=True);base=minutes(part,0);top=base.sort_values(ascending=False).index[:5]
        for k in out:out[k].append(float((minutes(part,k).loc[top]-base.loc[top]).mean()))
    m=law.mean;coef=np.array(m['coef']);sd=np.array(m['normalisation']['sd']);size=rows.groupby(['game_id','team']).roster_n.first()
    return {'team_games':len(picked),'mean_change_in_top5_minutes_per_added_non_playing_players':{str(k):float(np.mean(v)) for k,v in out.items()},
            'roster_block_minutes_per_raw_unit':{k:float(coef[lm.COLS.index(k)]/sd[lm.COLS.index(k)]) for k in ['roster_n','healthy_sum','healthy_rank','mean10_sum','alloc_gap','alloc']},
            'participants_per_team_game':{'mean':float(size.mean()),'sd':float(size.std()),'p10':float(size.quantile(.1)),'p90':float(size.quantile(.9))},
            'reading':'The law was fitted on participants only; a production roster adds players who may not play. Added bench players pull top-five minutes down by the amounts above. Rank labels in the integration receipt (deep_bench_mean_minutes) span both teams, so they are rotation players, not the deep bench.'}

def days_sample(rows):
    dates=sorted(rows.date_et.unique());window=[d for d in dates if d>='2026-10-20'];earlier=[d for d in dates if d<'2026-10-20'][::12];return earlier,window

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('stage',choices=['audit','cohort','roster']);ap.add_argument('--rows',type=Path);a=ap.parse_args()
    law=lm.Law(REFIT,CUTOFF)
    if a.stage=='audit':
        if OUT.exists():raise FileExistsError(OUT)
        rows=pd.read_parquet(WORK/'rows_20261122.parquet');earlier,window=days_sample(rows)
        result={'kind':'C11 E2 train/serve parity audit','recipe':'serving derivation and production law against the frozen research rows and code','earlier_days':features(earlier,rows,law),
                'development_window_days':features(window,rows,law),'fault_check':fault_detected(rows,law),'law':law_parity(rows,law),
                'sources':{p:sha256_file(ROOT/p) for p in ('scripts/learned_minutes.py','analysis/c11_parity.py','analysis/c05_core.py','analysis/c05_models.py','analysis/c04_data.py')},
                'rows_sha256':sha256_file(WORK/'rows_20261122.parquet'),'production_changed':False}
        result['exact']=bool(result['earlier_days']['exact'] and result['development_window_days']['exact'] and result['fault_check']['detected'] and result['law']['exact'])
        create_json(OUT,result);print(json.dumps({k:result[k] for k in ('exact','fault_check','law')},indent=1))
        if not result['exact']:raise SystemExit(1)
    elif a.stage=='roster':
        target=ROOT/'analysis/experiments/20261201_c11_e2_roster_sensitivity_v1.json'
        if target.exists():raise FileExistsError(target)
        out=roster_sensitivity(pd.read_parquet(WORK/'rows_20261122.parquet'),law);out['sources']={p:sha256_file(ROOT/p) for p in ('scripts/learned_minutes.py','analysis/c11_parity.py')};out['production_changed']=False
        create_json(target,out);print(json.dumps(out,indent=1))
    else:
        if not a.rows:raise ContractError('cohort stage needs the confirmation rows')
        rows=pd.read_parquet(a.rows);plan=read(WORK/'confirmation/plan.json');days=sorted(rows[rows.game_id.isin(plan['game_ids'])].date_et.unique())
        result=features(days,rows[rows.game_id.isin(plan['game_ids'])],law);target=ROOT/'analysis/experiments/c11_e2_confirmation_parity_v1.json'
        if target.exists():raise FileExistsError(target)
        create_json(target,{'kind':'C11 E2 confirmation serving parity','result':result,'production_changed':False});print(json.dumps(result,indent=1))
        if not result['exact']:raise SystemExit(1)
