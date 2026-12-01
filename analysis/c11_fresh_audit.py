"""C11 E2 replay-harness accounting: exact reproduction of C05's retained arms, fresh-process determinism and refusal faults. Exposed games only."""
from __future__ import annotations
import json,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from analysis import c11_fresh as fr,c11_refit as refit,c05_rollout as c05,c02_rollout as old,c11_minutes_dev as dev
from analysis.c01_workbench import create_json,read
from analysis.c01_core import ContractError
OUT=ROOT/'analysis/experiments/20261201_c11_e2_replay_audit_v1.json'
WORK=ROOT/'data/derived/experiments/c11_rotation_process_v1'

def reproduces_c05(game_ids):
    """fr.arms() on C05's own references/draws must equal C05's stored bridge and C arrays bit-for-bit."""
    c05.init();s=old.STATE;result=[]
    for gid in game_ids:
        with np.load(c05.data.WORK/'minute_draws'/f'{gid}.npz',allow_pickle=False) as z:draws={k:z[k] for k in ('native','C')}
        out,_,_=fr.arms(gid,s['refs'][gid],s['pre'],s['teams'],s['engine'],draws['native'],draws['C'],1000);row={'game_id':gid}
        for arm in ('bridge','C'):
            with np.load(c05.data.WORK/'games'/gid/f'{arm}.npz',allow_pickle=False) as z:row[arm]={'arrays':len(z.files),'identical':all(np.array_equal(z[k],out[arm][k]) for k in z.files),'same_keys':sorted(z.files)==sorted(out[arm])}
        result.append(row)
    return result

def refusals():
    rows=pd.read_parquet(WORK/'rows_20261122.parquet');pred=refit.predictor(WORK/'refit_20261122','2026-11-22');gid='401909960';faults={}
    fr.init('2026-11-10','2026-11-10',50);_,_,seg,_,_,_,_=fr.read_tables('2026-11-10','2026-11-10')
    # a game dated on or before the refit cutoff is refused by the future-input guard
    part=rows[rows.game_id.eq(gid)].copy()
    try:pred.draw(part,10,np.random.default_rng(1));faults['guard_before_cutoff']='NOT refused'
    except ContractError as e:faults['guard_before_cutoff']=f'refused: {e}'
    faults['missing_feature_rows']='refused in fr.minute_draws; exercised by tests/test_c11_fresh.py'
    return faults

def determinism(gid='401909960'):
    """Two fresh interpreters replay the same game concurrently; every stored array of both runs must match exactly."""
    import shutil,subprocess
    folders=[WORK/'determinism_a',WORK/'determinism_b'];procs=[]
    try:
        for folder in folders:
            shutil.rmtree(folder,ignore_errors=True)
            cmd=[sys.executable,str(ROOT/'analysis/c11_fresh.py'),'--game',gid,'--first','2026-11-10','--last','2026-11-10','--rows',str(WORK/'rows_20261122.parquet'),'--refit',str(WORK/'refit_20261122'),
                 '--cutoff','2026-11-22','--output',str(folder),'--no-guard'];procs.append(subprocess.Popen(cmd,stdout=subprocess.DEVNULL,env={**__import__('os').environ,'OMP_NUM_THREADS':'1'}))
        if any(p.wait() for p in procs):raise RuntimeError('replay subprocess failed')
        out={}
        for name in (f'{gid}-control.npz','bridge.npz','C.npz'):
            with np.load(folders[0]/name,allow_pickle=False) as a,np.load(folders[1]/name,allow_pickle=False) as b:out[name]={'arrays':len(a.files),'identical':sorted(a.files)==sorted(b.files) and all(np.array_equal(a[k],b[k]) for k in a.files)}
    finally:
        for folder in folders:shutil.rmtree(folder,ignore_errors=True)
    return out

if __name__=='__main__':
    if OUT.exists():raise FileExistsError(OUT)
    ids=sorted(read(c05.data.WORK/'short_plan.json')['game_ids'])[:2];result={'kind':'C11 E2 replay-harness accounting; exposed games only','reproduces_c05_arms':reproduces_c05(ids)}
    if not all(r[a]['identical'] and r[a]['same_keys'] for r in result['reproduces_c05_arms'] for a in ('bridge','C')):raise SystemExit('replay arms differ from C05')
    result['refusals']=refusals();result['fresh_process_determinism']=determinism()
    if not all(v['identical'] for v in result['fresh_process_determinism'].values()):raise SystemExit('replay not deterministic')
    result['production_changed']=False;create_json(OUT,result);print(json.dumps(result,indent=1))
