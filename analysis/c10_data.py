"""Uncapped C03 source/phase representation, independently pinned for C10."""
from __future__ import annotations
import argparse,gc,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import pyarrow as pa
pa.set_cpu_count(1);pa.set_io_thread_count(1)
from analysis import c03_data as old,c01_benchmark as bench
from analysis.c03_data import unpack,subset,combine,save
from analysis.c03_choices import CONTEXT,PLAYER,validate_inputs
from analysis.c01_workbench import read,create_json
from analysis.c01_core import ContractError
from basketball_common import sha256_file
WORK=ROOT/'data/derived/experiments/c10_possession_architecture_v1';CONTRACT=ROOT/'analysis/c10_contract_v1.json'

def sources():
    return {**old.sources(),**{str(p.relative_to(ROOT)):sha256_file(p) for p in (CONTRACT,Path(__file__),ROOT/'analysis/c10_core.py')}}

def prepare():
    start=time.monotonic();old.verify();p=bench.pinned();sig=sources();WORK.mkdir(parents=True,exist_ok=False);hashes={};audits=[];reads=[]
    for year in range(2023,2027):
        a,s,r=old.build(year,p['game_ids'],'training');save(WORK/f'year{year}.npz',a);hashes[f'year{year}.npz']=sha256_file(WORK/f'year{year}.npz');audits.append(s);reads+=r;print('C10 uncapped source',s,flush=True);del a;gc.collect()
    a=old.load('panel');save(WORK/'panel.npz',a);hashes['panel.npz']=sha256_file(WORK/'panel.npz');refs=sorted(p['references'],key=lambda r:(r['date_et'],r['game_id']));result={'sources':sig,'artifacts':hashes,'game_ids':[r['game_id'] for r in refs],'references':refs,'source_reads':reads,'blocks':audits,'panel':{'events':len(a['y']),'games':len(np.unique(a['game_id']))},'sample_cap':None,'columns':{'context':CONTEXT,'player':PLAYER},'source_support':'C03 regular game_ok, current offensive five or supported actorless, nonheave known zone; full truth retained independently','seconds':time.monotonic()-start,'production_changed':False}
    if sources()!=sig:raise ContractError('C10 source changed during build')
    create_json(WORK/'data.json',result);create_json(ROOT/'analysis/experiments/20261130_c10_source_v1.json',{k:v for k,v in result.items() if k not in ('references','source_reads')})

def verify():
    p=read(WORK/'data.json')
    if p['sources']!=sources() or any(sha256_file(WORK/n)!=h for n,h in p['artifacts'].items()):raise ContractError('C10 source/arrays changed')
    return p

def load(name):
    parts=[]
    names=['panel.npz'] if name=='panel' else [f'year{y}.npz' for y in range(2023,2027)]
    for filename in names:
        with np.load(WORK/filename,allow_pickle=False) as z:a={k:z[k] for k in z.files}
        day=a['date_et'];mask=np.ones(len(day),bool) if name in ('panel','final') else day<='2025-09-30' if name=='train' else (day>='2025-10-01')&(day<='2025-11-30') if name=='selection' else None
        if mask is None:raise ContractError('unknown C10 split')
        if mask.any():parts.append(subset(a,mask))
    out=combine(parts);validate_inputs(*unpack(out),out['date_et'],name!='panel');return out

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['prepare','verify']);a=p.parse_args();prepare() if a.stage=='prepare' else print(verify()['blocks'])
