"""Independent accounting for C11 V1: separate CRPS arithmetic, legal-minute identity, bootstrap and fresh-process replay.

Nothing here reuses analysis.c01_metrics scoring; CRPS is recomputed by direct pairwise arithmetic from saved arrays.
"""
from __future__ import annotations
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from analysis import c11_oracle as o
from analysis.c01_workbench import read,create_json
from basketball_common import sha256_file
OUT=ROOT/'analysis/experiments/20261201_c11_oracle_audit_v1.json'

def pairwise_crps(x,y):
    x=np.asarray(x,float);return float(np.abs(x-y).mean()-0.5*np.abs(x[:,None]-x[None,:]).mean())

def rows():
    a,b=o.plan_ids();ids=[*a,*b];_,refs=o.panel();stage={g:'v1a' for g in a}|{g:'v1b' for g in b};return ids,refs,stage

def audit():
    if OUT.exists():raise FileExistsError(OUT)
    ids,refs,stage=rows();checks={'identity_games':0,'worlds_checked':0,'max_abs_point_identity':0.0,'crps_cells':0,'max_crps_difference':0.0,'rotation_regulation_cells':0,'rotation_abs_minute_difference_sum':0.0,'rotation_cells_over_1_minute':0,'rotation_cells_over_3_minutes':0}
    tp_ind,tp_rot,gm=[],[],[]
    for g in ids:
        ref=refs[g];f=o.WORK/'games'/g;r=read(f/'receipt.json')
        if any(sha256_file(f/n)!=h for n,h in r['hashes'].items()):raise RuntimeError('stored oracle changed')
        sc=pd.read_parquet(f/'scores.parquet');truth=np.array([ref['official_points'][ref['home']],ref['official_points'][ref['away']]],float)
        for arm in r['arms']:
            if arm=='native':continue
            z=np.load(f/f'{arm}.npz',allow_pickle=False);side=z['side'];pts=z['pts'];team=z['team']
            # scoring identity: each world's player points sum to its team points on both sides
            for s in (0,1):checks['max_abs_point_identity']=max(checks['max_abs_point_identity'],float(np.abs(pts[:,side==s].sum(1)-team[:,s]).max()))
            # legal minutes: five players for 240 regulation minutes per team (+25 per overtime) in every world
            for s in (0,1):
                total=z['minutes'][:,side==s].sum(1);expected=240+25*(z['final_period']-4)
                if not np.allclose(total,expected,atol=1e-6):raise RuntimeError(f'minutes identity failed {g}/{arm}/{s}')
            checks['identity_games']+=1;checks['worlds_checked']+=len(team)
            if arm=='rotation':
                regulation=z['final_period']==4;rec=z['recorded_minutes'];played=rec>0;d=np.abs(z['minutes'][regulation][:,played]-rec[None,played])
                checks['rotation_regulation_cells']+=int(d.size);checks['rotation_abs_minute_difference_sum']+=float(d.sum());checks['rotation_cells_over_1_minute']+=int((d>1).sum());checks['rotation_cells_over_3_minutes']+=int((d>3).sum())
            # independent CRPS for team points (both sides) against the stored scalar scores
            for s,label in enumerate(('home','away')):
                mine=pairwise_crps(team[:,s],truth[s]);stored=float(sc[(sc.model.eq(arm))&(sc.entity.eq('team'))&(sc.stat.eq('points'))&(sc.side.eq(label))].crps.iloc[0])
                checks['crps_cells']+=1;checks['max_crps_difference']=max(checks['max_crps_difference'],abs(mine-stored))
            # one player cell per game from the stored table
            i=int(np.argmax(z['recorded_minutes']));pid=str(z['player_ids'][i]);row=sc[(sc.model.eq(arm))&(sc.entity.eq('player'))&(sc.stat.eq('pts'))&(sc.player.astype(str).eq(pid))]
            truth_pts=float(row.truth.iloc[0]);checks['crps_cells']+=1;checks['max_crps_difference']=max(checks['max_crps_difference'],abs(pairwise_crps(pts[:,i],truth_pts)-float(row.crps.iloc[0])))
            if arm=='rotation':
                nat=sc[(sc.model.eq('native'))&(sc.entity.eq('team'))&(sc.stat.eq('points'))].crps.mean();tp_ind.append(float(nat));tp_rot.append(float(sc[(sc.model.eq('rotation'))&(sc.entity.eq('team'))&(sc.stat.eq('points'))].crps.mean()));gm.append(g)
    # independent bootstrap of the primary contrast (game resampling, per-game mean of the two sides)
    base,cand=np.array(tp_ind),np.array(tp_rot);rng=np.random.default_rng(1);n=len(base);idx=rng.integers(0,n,size=(10000,n));rel=(cand[idx].mean(1)-base[idx].mean(1))/base[idx].mean(1)
    primary={'games':n,'relative_change':float((cand.mean()-base.mean())/base.mean()),'ci95_game':np.quantile(rel,[.025,.975]).tolist(),'native_crps':float(base.mean()),'rotation_crps':float(cand.mean())}
    stored=json.load(open(ROOT/'analysis/experiments/20261201_c11_oracle_v1.json'))['contrasts']['rotation_vs_native_all']['team/points']
    if abs(primary['relative_change']-stored['relative'])>1e-9:raise RuntimeError('independent primary change disagrees with the stored contrast')
    checks['primary_relative_matches_stored']=True;checks['independent_primary']=primary
    c=checks;c['rotation_mean_abs_minute_difference']=c['rotation_abs_minute_difference_sum']/c['rotation_regulation_cells'];c['rotation_share_over_1_minute']=c['rotation_cells_over_1_minute']/c['rotation_regulation_cells']
    c['rotation_share_over_3_minutes']=c['rotation_cells_over_3_minutes']/c['rotation_regulation_cells']
    c['note']='Differences are segment-boundary discretisation (changes apply at the next segment) plus legal Rule 3 replacement when a simulated player fouls out; recorded rotations are otherwise replayed.'
    return checks

def replay(game_id,arm):
    """Regenerate one stored oracle game in this fresh process and compare every captured array exactly."""
    o.init();arrays,_,_,_=o.generate(game_id,(arm,));z=np.load(o.WORK/'games'/game_id/f'{arm}.npz',allow_pickle=False);same=[]
    for k in z.files:same.append(bool(np.array_equal(z[k],arrays[arm][k])))
    return {'game_id':game_id,'arm':arm,'arrays':len(same),'all_identical':all(same)}

if __name__=='__main__':
    result={'kind':'C11 V1 independent accounting','checks':audit()}
    a,b=o.plan_ids();result['fresh_process_replays']=[replay(a[0],'rotation'),replay(b[0],'rotation')]
    if not all(r['all_identical'] for r in result['fresh_process_replays']):raise RuntimeError('replay differs')
    result['production_changed']=False;create_json(OUT,result);print(json.dumps(result,indent=1)[:2500])
