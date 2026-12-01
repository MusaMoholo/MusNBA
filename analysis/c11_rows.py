"""C11 E2 feature rows extended to the 2026-27 season with the unchanged C04 `features()` code.

Rows through 2026-04-12 must equal the audited C04 cache exactly (future history cannot change origin features); later rows add only
regular-season and Cup-group games. No outcome of a game dated on or after the cutoff enters any earlier row.
"""
from __future__ import annotations
import argparse,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
import pyarrow as pa
from analysis import c04_data as c04
from analysis.c01_workbench import read,create_json
from analysis.c01_core import ContractError
from basketball_common import NBA_TEAM_IDS,sha256_file
WORK=ROOT/'data/derived/experiments/c11_rotation_process_v1'
MINUTES=[f'm{k:02d}' for k in range(1,49)]
COLUMNS=['game_id','date_et','season','season_type','team','player','pos','starter','sec']+MINUTES
ELIGIBLE={'regular','group'}   # competitions whose games count; Cup knockouts/finals are different games

def _frame(on_court,segments,first,last,exclude=()):
    seg=segments[(segments.date_et>=first)&(segments.date_et<=last)&(segments.season_type==2)]
    ids=seg.loc[seg.game_ok&seg.offense.isin(NBA_TEAM_IDS)&seg.defense.isin(NBA_TEAM_IDS)&~seg.game_id.isin(c04.CUPS)&~seg.game_id.isin(exclude),'game_id'].unique().tolist()
    f=on_court[on_court.game_id.isin(ids)&(on_court.date_et>=first)&(on_court.date_et<=last)&(on_court.season_type==2)].copy()
    for k in ('game_id','team','player'):f[k]=f[k].astype(str)
    f=f[f.team.isin(NBA_TEAM_IDS)&f.sec.gt(0)].copy();f['reg']=f[MINUTES].sum(axis=1);return f.drop(columns=MINUTES)

def player_games(last):
    """Regular-season/Cup-group player-games from 2022-12-01 through `last` (history seasons, then the current season)."""
    frames=[]
    for year in range(2023,2027):
        seg=pd.read_parquet(ROOT/f'data/derived/history/{year}/segments.parquet',columns=['game_id','date_et','season_type','game_ok','offense','defense'],filters=[('date_et','>=','2022-12-01'),('date_et','<=',last),('season_type','==',2)])
        on=pd.read_parquet(ROOT/f'data/derived/history/{year}/on_court.parquet',columns=COLUMNS,filters=[('date_et','>=','2022-12-01'),('date_et','<=',last),('season_type','==',2)])
        frames.append(_frame(on,seg,'2022-12-01',last))
    if last>='2026-10-01':
        fixtures=pd.read_csv(ROOT/'data/master_fixtures.csv',dtype={'game_id':str});other=set(fixtures[(fixtures.season=='2026-27')&~fixtures.competition.isin(ELIGIBLE)].game_id)
        seg=pd.read_parquet(ROOT/'data/derived/segments.parquet',columns=['game_id','date_et','season_type','game_ok','offense','defense']);on=pd.read_parquet(ROOT/'data/derived/rotations/on_court.parquet',columns=COLUMNS)
        frames.append(_frame(on,seg,'2026-10-01',last,exclude=other))
    pg=pd.concat(frames,ignore_index=True).sort_values(['date_et','game_id','team','player'])
    if pg.duplicated(['game_id','player']).any() or not pg.reg.between(0,48).all():raise ContractError('invalid minute source rows')
    return pg

def build(last,rosters=None):
    pa.set_cpu_count(1);pa.set_io_thread_count(1);return c04.features(player_games(last),rosters)

def equivalence():
    """Rebuild through 2026-04-12 with the panel roster restriction and compare with the audited C04 cache exactly."""
    old=pd.read_parquet(c04.WORK/'rows.parquet');p=read(c04.WORK/'data.json');rosters={r['game_id']:r['captured_player_ids'] for r in p['references']}
    new=build('2026-04-12',rosters);keys=['game_id','team','player'];a=old.sort_values(keys).reset_index(drop=True);b=new.sort_values(keys).reset_index(drop=True)
    same_keys=a[keys].equals(b[keys]);worst=0.;bad=[]
    if same_keys:
        for c in a.columns:
            if a[c].dtype.kind in 'fi':
                d=float(np.nanmax(np.abs(a[c].to_numpy(float)-b[c].to_numpy(float))));worst=max(worst,d)
                if d>0:bad.append(c)
            elif not a[c].equals(b[c]):bad.append(c)
    return {'rows_cached':len(a),'rows_rebuilt':len(b),'same_keys':bool(same_keys),'max_abs_difference':worst,'differing_columns':bad,'exact':bool(same_keys and not bad)}

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('stage',choices=['equivalence','build']);ap.add_argument('--last');ap.add_argument('--output',type=Path);a=ap.parse_args()
    if a.stage=='equivalence':
        r=equivalence();print(r)
        if not r['exact']:raise SystemExit(1)
    else:
        if not a.last or not a.output or a.output.exists():raise ContractError('build needs --last and a new --output')
        rows=build(a.last);a.output.parent.mkdir(parents=True,exist_ok=True);rows.to_parquet(a.output,index=False)
        print({'rows':len(rows),'games':rows.game_id.nunique(),'last_date':rows.date_et.max(),'sha256':sha256_file(a.output)})
