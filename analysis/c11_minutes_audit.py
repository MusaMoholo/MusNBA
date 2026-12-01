"""Independent accounting for C11 E2 development: separate CRPS arithmetic, legal identities, bootstrap and fresh-process replay."""
from __future__ import annotations
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from analysis import c11_minutes_dev as dev
from analysis.c01_workbench import read,create_json
from basketball_common import sha256_file
OUT=ROOT/'analysis/experiments/20261201_c11_e2_development_audit_v1.json'

def pairwise_crps(x,y):
    x=np.asarray(x,float);return float(np.abs(x-y).mean()-0.5*np.abs(x[:,None]-x[None,:]).mean())

def audit():
    ids=dev.new_ids();refs={r['game_id']:r for r in read(ROOT/'data/derived/experiments/c10_possession_architecture_v1/data.json')['references']}
    c={'games':len(ids),'worlds_checked':0,'max_abs_point_identity':0.0,'crps_cells':0,'max_crps_difference':0.0}
    base,cand=[],[]
    for g in ids:
        f=dev.WORK/'games'/g;r=read(f/'receipt.json')
        if any(sha256_file(f/n)!=h for n,h in r['hashes'].items()):raise RuntimeError('stored E2 game changed')
        sc=pd.read_parquet(f/'scores.parquet');ref=refs[g];truth=np.array([ref['official_points'][ref['home']],ref['official_points'][ref['away']]],float)
        for arm in ('bridge','C'):
            z=np.load(f/f'{arm}.npz',allow_pickle=False);side=z['side']
            for s in (0,1):
                c['max_abs_point_identity']=max(c['max_abs_point_identity'],float(np.abs(z['pts'][:,side==s].sum(1)-z['team'][:,s]).max()))
                if not np.allclose(z['minutes'][:,side==s].sum(1),240+25*(z['final_period']-4),atol=1e-6):raise RuntimeError(f'minute identity failed {g}/{arm}/{s}')
                mine=pairwise_crps(z['team'][:,s],truth[s]);stored=float(sc[(sc.model.eq(arm))&(sc.entity.eq('team'))&(sc.stat.eq('points'))&(sc.side.eq(('home','away')[s]))].crps.iloc[0])
                c['crps_cells']+=1;c['max_crps_difference']=max(c['max_crps_difference'],abs(mine-stored))
            i=int(np.argmax(z['target_minutes'].mean(0)));pid=str(z['player_ids'][i]);row=sc[(sc.model.eq(arm))&(sc.entity.eq('player'))&(sc.stat.eq('pts'))&(sc.player.astype(str).eq(pid))]
            c['crps_cells']+=1;c['max_crps_difference']=max(c['max_crps_difference'],abs(pairwise_crps(z['pts'][:,i],float(row.truth.iloc[0]))-float(row.crps.iloc[0])))
            c['worlds_checked']+=len(z['team'])
        pts=sc[(sc.entity.eq('player'))&(sc.stat.eq('pts'))]
        base.append(float(pts[pts.model.eq('bridge')].crps.mean()));cand.append(float(pts[pts.model.eq('C')].crps.mean()))
    b,k=np.array(base),np.array(cand);rng=np.random.default_rng(2);idx=rng.integers(0,len(b),size=(10000,len(b)));rel=(k[idx].mean(1)-b[idx].mean(1))/b[idx].mean(1)
    c['independent_new_games_player_points_vs_bridge']={'games':len(b),'relative_change_equal_game':float((k.mean()-b.mean())/b.mean()),'ci95_game':np.quantile(rel,[.025,.975]).tolist()}
    return c

def replay(game_id):
    """Regenerate one stored game in this fresh process; every captured array must match exactly."""
    dev.c05.init();arrays,_,_,_=dev.c05.generate(game_id,('bridge','C'));out=[]
    for arm in ('bridge','C'):
        z=np.load(dev.WORK/'games'/game_id/f'{arm}.npz',allow_pickle=False);out.append({'arm':arm,'arrays':len(z.files),'all_identical':all(np.array_equal(z[k],arrays[arm][k]) for k in z.files)})
    return {'game_id':game_id,'arms':out}

if __name__=='__main__':
    if OUT.exists():raise FileExistsError(OUT)
    result={'kind':'C11 E2 development independent accounting','checks':audit(),'fresh_process_replay':replay(dev.new_ids()[0]),'production_changed':False}
    if not all(a['all_identical'] for a in result['fresh_process_replay']['arms']):raise RuntimeError('replay differs')
    create_json(OUT,result);print(json.dumps(result,indent=1))
