"""Dated prior-box cohorts. Unlisted players remain unknown, never negative labels."""
from __future__ import annotations
import argparse
from collections import defaultdict
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
import pyarrow as pa
from analysis.c01_core import ContractError
from analysis.c01_workbench import create_json, read
from analysis.c04_data import CUPS
from scripts.a1_availability_cohort import participation
from basketball_common import NBA_TEAM_IDS, sha256_file

WORK = ROOT/'data/derived/experiments/c08_dated_participation_v1'
CONTRACT = ROOT/'analysis/c08_contract_v1.json'
COLS = ['last_play','rate3','rate10','run','days_since','positive_min5','last_positive_min',
        'start5','n_history','team_changed','roster_n','membership_age']
STATS = ['points','rebounds','assists','three_point_field_goals_made']

def feature(h, day, team, n, prior_day):
    if not h or max(v['date_et'] for v in h) >= day or prior_day >= day:
        raise ContractError('same-day/future cohort history')
    known = [v for v in h if np.isfinite(v['played'])]
    y = [v['played'] for v in known]
    pos = [v['reg'] for v in h if v['played']==1 and np.isfinite(v['reg'])]
    run = 0
    for value in y[::-1]:
        if value != y[-1]: break
        run += 1
    return dict(last_play=y[-1] if y else .8, rate3=np.mean(y[-3:]) if y else .8,
                rate10=np.mean(y[-10:]) if y else .8, run=min(run,20)*(1 if y and y[-1] else -1),
                days_since=min(365,(pd.Timestamp(day)-pd.Timestamp(h[-1]['date_et'])).days),
                positive_min5=np.mean(pos[-5:]) if pos else 8.,last_positive_min=pos[-1] if pos else 8.,
                start5=np.mean([float(v['starter']) for v in h[-5:]]),n_history=min(len(h),200),
                team_changed=float(h[-1]['team']!=team),roster_n=n,
                membership_age=min(365,(pd.Timestamp(day)-pd.Timestamp(prior_day)).days))

def sources():
    paths = [Path(__file__),ROOT/'scripts/a1_availability_cohort.py',
             ROOT/'data/derived/experiments/c07_coherent_experts_v1/data.json']
    paths += [p for y in range(2023,2027) for p in
              (ROOT/f'data/raw/hoopr/player_box_{y}.parquet',ROOT/f'data/derived/history/{y}/on_court.parquet')]
    return {str(p.relative_to(ROOT)):sha256_file(p) for p in paths}

def load():
    """Only historical years; January+ rows support causal inputs and the known B1 panel."""
    plan=read(ROOT/'data/derived/experiments/c07_coherent_experts_v1/data.json')
    last=max(r['date_et'] for r in plan['references']); frames=[]; audits=[]
    for year in range(2023,2027):
        raw=pd.read_parquet(ROOT/f'data/raw/hoopr/player_box_{year}.parquet',
            filters=[('season_type','==',2),('game_date','<=',pd.Timestamp(last).date())],
            columns=['game_id','game_date','athlete_id','team_id','did_not_play','minutes','starter',*STATS,
                     'field_goals_made','free_throws_made','team_score'])
        missing=raw[['game_id','game_date','athlete_id','team_id']].isna().any(axis=1)
        missing_count=int(missing.sum())
        raw=raw.loc[~missing].copy()  # Cannot construct a player key; retain source count.
        for a,b in [('game_id','game_id'),('athlete_id','player'),('team_id','team')]:raw[b]=raw[a].astype('int64').astype(str)
        raw['date_et']=pd.to_datetime(raw.game_date).dt.strftime('%Y-%m-%d')
        raw=raw[raw.team.isin(NBA_TEAM_IDS)&~raw.game_id.isin(CUPS)].copy()
        if raw.duplicated(['game_id','player']).any():raise ContractError('duplicate source identity')
        raw['played']=participation(raw);raw['season']=year
        on=pd.read_parquet(ROOT/f'data/derived/history/{year}/on_court.parquet',
             filters=[('season_type','==',2),('date_et','<=',last)],
             columns=['game_id','date_et','team','player','sec',*[f'm{i:02d}' for i in range(1,49)]])
        for k in ('game_id','team','player'):on[k]=on[k].astype(str)
        on['reg']=on[[f'm{i:02d}' for i in range(1,49)]].sum(axis=1)
        if on.duplicated(['game_id','player']).any():raise ContractError('duplicate reconstruction')
        raw=raw.merge(on[['game_id','team','player','date_et','sec','reg']],
            on=['game_id','team','player','date_et'],how='left',validate='one_to_one')
        # Strictly separate play truth from a rounded box minute approximation.
        conflict=(raw.played.eq(0)&raw.sec.fillna(0).gt(0)) | (raw.played.eq(1)&
                 (raw.sec.isna()|raw.sec.le(0)|(raw.sec/60-raw.minutes).abs().gt(1)))
        identity=raw.played.eq(1)&raw.points.ne(2*raw.field_goals_made+raw.three_point_field_goals_made+raw.free_throws_made)
        raw['source_conflict']=conflict|identity
        raw.loc[raw.source_conflict,'played']=np.nan
        for k in ('sec','reg',*STATS): raw.loc[raw.played.eq(0),k]=0.
        audits.append({'year':year,'rows':len(raw),'games':int(raw.game_id.nunique()),
                       'conflicts':int(conflict.sum()),'point_identity_conflicts':int(identity.sum()),
                       'rows_without_identity':missing_count})
        frames.append(raw)
    return pd.concat(frames,ignore_index=True),plan,audits

def build(raw, eval_ids):
    history=defaultdict(list); members={};season=None;rows=[];outside=[]
    raw=raw.sort_values(['date_et','game_id','team','player'],kind='stable')
    for (day,gid,yr),game in raw.groupby(['date_et','game_id','season'],sort=True):
        if season!=yr:members={};season=yr
        # Prior membership only; current box team is used solely to identify the scheduled sides.
        for team,truth in game.groupby('team',sort=True):
            cohort=sorted(p for p,(t,d) in members.items() if t==team)
            if day>'2025-12-31' and gid not in eval_ids:
                continue  # Outcomes outside B1 are historical updates, never scored examples.
            target=truth.set_index('player')
            for p in cohort:
                f=feature(history[p],day,team,len(cohort),members[p][1]);r=target.loc[p] if p in target.index else None
                rows.append({**f,'game_id':gid,'date_et':day,'team':team,'player':p,'prior_day':members[p][1],
                    'played':float(r.played) if r is not None else np.nan,
                    'reg':float(r.reg) if r is not None else np.nan,
                    'sec':float(r.sec) if r is not None else np.nan,
                    **{k:float(r[k]) if r is not None else np.nan for k in STATS}})
            for p,r in target.iterrows():
                if p not in cohort:
                    outside.append({'game_id':gid,'date_et':day,'team':team,'player':p,
                                    'played':float(r.played),'reg':float(r.reg),'sec':float(r.sec),
                                    **{k:float(r[k]) for k in STATS}})
        for r in game.to_dict('records'):
            history[r['player']].append(r);members[r['player']]=(r['team'],day)
    return pd.DataFrame(rows),pd.DataFrame(outside)

def prepare():
    pa.set_cpu_count(1);pa.set_io_thread_count(1)
    if WORK.exists():raise FileExistsError(WORK)
    sig=sources();raw,p,audits=load();f,outside=build(raw,set(p['eval_ids']))
    if f.duplicated(['game_id','player']).any() or not f.prior_day.lt(f.date_et).all():raise ContractError('cohort keys/time')
    ev=f[f.game_id.isin(p['eval_ids'])];out=outside[outside.game_id.isin(p['eval_ids'])]
    work={'source_audit':audits,'eval_games':len(p['eval_ids']),'candidate_player_games':len(ev),
          'known':int(ev.played.notna().sum()),'unknown':int(ev.played.isna().sum()),
          'played':int(ev.played.eq(1).sum()),'dnp':int(ev.played.eq(0).sum()),
          'omitted_positive_players':int(out.played.eq(1).sum()),
          'games_with_omitted_positive':int(out.loc[out.played.eq(1),'game_id'].nunique()),
          'training_known':int((f.date_et.le('2025-12-31')&f.played.notna()).sum()),
          'limitation':'Retrospective no-report prior-box diagnostic; no official timed roster/report or original forecast claim.'}
    WORK.mkdir(parents=True);f.to_parquet(WORK/'rows.parquet',index=False);outside.to_parquet(WORK/'outside.parquet',index=False)
    # Retain only allowed examples/truth, not unused non-panel evaluation outcomes.
    raw[raw.date_et.le('2025-12-31')|raw.game_id.isin(p['eval_ids'])].to_parquet(WORK/'truth.parquet',index=False)
    report={**work,'sources':sig,'eval_ids':p['eval_ids'],'references':[r for r in p['references'] if r['game_id'] in p['eval_ids']],
            'hashes':{n:sha256_file(WORK/n) for n in ('rows.parquet','outside.parquet','truth.parquet')},'features':COLS}
    if sources()!=sig:raise ContractError('source changed during cohort build')
    create_json(WORK/'data.json',report);create_json(ROOT/'analysis/experiments/20261130_c08_data_v1.json',work)
    print(work,flush=True)

def verify():
    p=read(WORK/'data.json')
    if p['sources']!=sources() or any(sha256_file(WORK/n)!=h for n,h in p['hashes'].items()):raise ContractError('C08 source/data changed')
    return p

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('stage',choices=['prepare','verify']);a=ap.parse_args()
    prepare() if a.stage=='prepare' else print(verify()['known'])
