"""Independent accounting for C11 E2b development: separate CRPS arithmetic, legal identities, bootstrap and fresh-process replay of the single-pass arm."""
from __future__ import annotations
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from analysis import c11_single as sg,c11_minutes_dev as dev,c11_oracle as oracle
from analysis.c01_workbench import read,create_json
from basketball_common import sha256_file
OUT=ROOT/'analysis/experiments/20261201_c11_e2b_development_audit_v1.json'

def pairwise_crps(x,y):
    x=np.asarray(x,float);return float(np.abs(x-y).mean()-0.5*np.abs(x[:,None]-x[None,:]).mean())

def audit():
    ids=dev.new_ids()+dev.old_ids();_,refs=oracle.panel()
    c={'games':len(ids),'worlds_checked':0,'max_abs_point_identity':0.0,'crps_cells':0,'max_crps_difference':0.0,'rewrite_seconds':[],'seconds':[]}
    s,_=dev.tables();native=s[(s.model.eq('native'))&(s.entity.eq('player'))&(s.stat.eq('pts'))].groupby('game_id').crps.mean();cand=[]
    for g in ids:
        f=sg.DEV/'games'/g;r=read(f/'receipt.json')
        if any(sha256_file(f/n)!=h for n,h in r['hashes'].items()):raise RuntimeError('stored E2b game changed')
        sc=pd.read_parquet(f/'scores.parquet');ref=refs[g];truth=np.array([ref['official_points'][ref['home']],ref['official_points'][ref['away']]],float)
        z=np.load(f/'S.npz',allow_pickle=False);side=z['side'];c['rewrite_seconds'].append(r['rewrite_seconds']);c['seconds'].append(r['seconds'])
        for k in (0,1):
            c['max_abs_point_identity']=max(c['max_abs_point_identity'],float(np.abs(z['pts'][:,side==k].sum(1)-z['team'][:,k]).max()))
            if not np.allclose(z['minutes'][:,side==k].sum(1),240+25*(z['final_period']-4),atol=1e-6):raise RuntimeError(f'minute identity failed {g}/{k}')
            mine=pairwise_crps(z['team'][:,k],truth[k]);stored=float(sc[(sc.entity.eq('team'))&(sc.stat.eq('points'))&(sc.side.eq(('home','away')[k]))].crps.iloc[0])
            c['crps_cells']+=1;c['max_crps_difference']=max(c['max_crps_difference'],abs(mine-stored))
        i=int(np.argmax(z['minutes'].mean(0)));pid=str(z['player_ids'][i]);row=sc[(sc.entity.eq('player'))&(sc.stat.eq('pts'))&(sc.player.astype(str).eq(pid))]
        c['crps_cells']+=1;c['max_crps_difference']=max(c['max_crps_difference'],abs(pairwise_crps(z['pts'][:,i],float(row.truth.iloc[0]))-float(row.crps.iloc[0])))
        c['worlds_checked']+=len(z['team']);pts=sc[(sc.entity.eq('player'))&(sc.stat.eq('pts'))];cand.append(float(pts.crps.mean()))
    base=native.loc[ids].to_numpy();k=np.array(cand);rng=np.random.default_rng(2);idx=rng.integers(0,len(k),size=(10000,len(k)))
    c['independent_player_points_vs_native']={'games':len(k),'relative_change_equal_game':float((k.mean()-base.mean())/base.mean()),'ci95_game':np.quantile((k[idx].mean(1)-base[idx].mean(1))/base[idx].mean(1),[.025,.975]).tolist()}
    c['mean_rewrite_seconds_per_1000_worlds']=float(np.mean(c['rewrite_seconds']));c['mean_game_seconds_one_arm']=float(np.mean(c['seconds']));del c['rewrite_seconds'],c['seconds'];return c

def replay(gid):
    """Regenerate one stored game in this fresh process; every stored array must match exactly."""
    sg.init_development();arrays,_=sg.run_arm(gid,sg.STATE['rows'],sg.STATE['laws']['learned']);z=np.load(sg.DEV/'games'/gid/'S.npz',allow_pickle=False)
    return {'game_id':gid,'arrays':len(z.files),'all_identical':all(np.array_equal(z[k],arrays[k]) for k in z.files)}

if __name__=='__main__':
    if OUT.exists():raise FileExistsError(OUT)
    result={'kind':'C11 E2b development independent accounting','checks':audit(),'fresh_process_replay':replay(dev.new_ids()[0]),'production_changed':False}
    if not result['fresh_process_replay']['all_identical']:raise RuntimeError('replay differs')
    create_json(OUT,result);print(json.dumps(result,indent=1))
