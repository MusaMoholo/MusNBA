"""Uncapped source-bound shooting task; no protected/current-season reads."""
from __future__ import annotations
import argparse,gc,sys,time
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
import pyarrow as pa
from analysis import c03_data as old,c01_benchmark as bench
from analysis.c09_core import COLS,HISTORY,History,validate
from analysis.c01_core import ContractError
from analysis.c01_workbench import read,create_json
from basketball_common import sha256_file
from scripts import nodes
WORK=ROOT/'data/derived/experiments/c09_shot_conversion_v1'
CONTRACT=ROOT/'analysis/c09_contract_v1.json'

def sources():
    paths=[CONTRACT,Path(__file__),ROOT/'analysis/c09_core.py',ROOT/'scripts/nodes.py',ROOT/'analysis/c03_data.py',ROOT/'analysis/c01_contexts.py',bench.WORK/'plan.json']
    paths += [ROOT/f'data/derived/history/{y}/segments.parquet' for y in range(2023,2027)]
    return {str(p.relative_to(ROOT)):sha256_file(p) for p in paths}

def supported(s):
    s=s.copy();s['key']=s.game_id+':'+s.groupby('game_id',sort=False).cumcount().astype(str)
    shot=s.end_type.eq('shot');actor=pd.DataFrame({i:s.actor.eq(s[f'off_{i}']) for i in range(1,6)}).any(axis=1)
    known=s.made.notna()&s.and_one.notna()&s.zone.isin(nodes.ZONES)
    identity=s.points.eq(s.value*s.made+s.ftm)&s.ftm.between(0,s.fta)&s.value.eq(np.where(s.zone.isin(['above3','corner3']),3,2))
    identity &= (~s.and_one.fillna(False)| (s.made.eq(1)&s.fta.eq(1)))
    identity &= s.and_one.fillna(False)|s.fta.eq(0)
    keep=shot&actor&known&identity&~s.heave.fillna(False)
    audit={'segments':len(s),'full_games':s.game_id.nunique(),'shots':int(shot.sum()),'supported':int(keep.sum()),'actor_unsupported':int((shot&~actor).sum()),'unknown_outcome_zone':int((shot&~known).sum()),'identity_unsupported':int((shot&~identity).sum()),'heaves':int((shot&s.heave.fillna(False)).sum()),'missing_coordinates_supported':int((keep&s[['x','y']].isna().any(axis=1)).sum())}
    q=s[keep].copy();q['y']=np.where(q.made.eq(1),np.where(q.and_one,2,1),0);q['zone']=q.zone.map(dict(zip(nodes.ZONES,range(5)))).astype(int)
    return q,audit

def raw(year,ids,mode):
    access=old.Boundary(ids,mode)
    with access.installed(),patch.object(nodes,'segment_files',return_value=[ROOT/f'data/derived/history/{year}/segments.parquet']):
        s=nodes.load_segments();q,a=supported(s)
    return q,a,access.reads

def prepare():
    start=time.monotonic();p=bench.pinned();sig=sources();WORK.mkdir(parents=True,exist_ok=False);parts=[];audits=[];reads=[]
    for year in range(2023,2027):
        f,a,r=raw(year,p['game_ids'],'training');parts.append(f);audits.append({'year':year,**a});reads+=r;print('C09 source',year,a,flush=True)
    f=pd.concat(parts,ignore_index=True).sort_values(['date_et','game_id','key'],kind='stable');del parts;gc.collect();h=History();blocks=[]
    for day,q in f.groupby('date_et',sort=True):
        q=q.copy();q[HISTORY]=h.counts(day,q.zone,q.actor,q.defense);q['history_through']=h.state['through'];blocks.append(q);h.update(q)
    f=pd.concat(blocks,ignore_index=True);validate(f,True);keep=['key','game_id','date_et','actor','defense','y','history_through',*COLS];f=f[keep];f.to_parquet(WORK/'training.parquet',index=False);create_json(WORK/'history.json',h.state)
    q,a,r=raw(2026,p['game_ids'],'panel');reads+=r;q=q.sort_values(['date_et','game_id','key'],kind='stable');q[HISTORY]=h.counts('2026-01-01',q.zone,q.actor,q.defense);q['history_through']=h.state['through']
    # Dec-31 state is deliberately frozen for all panel games: no panel labels feed another prediction.
    validate(q);q[keep].to_parquet(WORK/'panel.parquet',index=False)
    refs=sorted(p['references'],key=lambda r:(r['date_et'],r['game_id']));ids=[r['game_id'] for r in refs]
    if sig!=sources():raise ContractError('C09 source changed during build')
    result={'sources':sig,'artifacts':{n:sha256_file(WORK/n) for n in ('training.parquet','panel.parquet','history.json')},'game_ids':ids,'references':refs,'source_reads':reads,'training_audit':audits,'panel_audit':a,'splits':{name:{'rows':len(g),'games':g.game_id.nunique(),'first':str(g.date_et.min()),'last':str(g.date_et.max())} for name,g in [('train',f[f.date_et.le('2025-09-30')]),('selection',f[f.date_et.between('2025-10-01','2025-11-30')]),('final',f),('panel',q)]},'sample_cap':None,'panel_history':'frozen Dec-31, aged to Jan-01 for common supported history and exact runtime parity','production_changed':False,'seconds':time.monotonic()-start}
    create_json(WORK/'data.json',result);create_json(ROOT/'analysis/experiments/20261130_c09_source_v1.json',{k:v for k,v in result.items() if k not in ('references','source_reads')})

def verify():
    p=read(WORK/'data.json')
    if p['sources']!=sources() or any(sha256_file(WORK/k)!=h for k,h in p['artifacts'].items()):raise ContractError('C09 source/arrays changed')
    return p

def load(name):
    f=pd.read_parquet(WORK/('panel.parquet' if name=='panel' else 'training.parquet'))
    if name=='train':f=f[f.date_et.le('2025-09-30')]
    elif name=='selection':f=f[f.date_et.between('2025-10-01','2025-11-30')]
    elif name not in ('final','panel'):raise ContractError('unknown C09 split')
    validate(f,name!='panel');return f.reset_index(drop=True)

if __name__=='__main__':
    pa.set_cpu_count(1);pa.set_io_thread_count(1);p=argparse.ArgumentParser();p.add_argument('stage',choices=['prepare','verify']);a=p.parse_args();prepare() if a.stage=='prepare' else print(verify()['splits'])
