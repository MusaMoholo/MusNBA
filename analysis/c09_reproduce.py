"""Fresh six-attempt selection, refits, probabilities and independent worker replays."""
from __future__ import annotations
import argparse,sys,time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
from analysis import c09_data as data,c09_model as model,c09_rollout as rollout
from analysis.c09_core import COLS
from analysis.c01_workbench import read,create_json
from analysis.c01_core import ContractError
from basketball_common import sha256_file

def replay(task):
    gid,arm,root=task;rollout.init(root);a,t,c,e,n=rollout.generate(gid,[arm]);folder=data.WORK/'games'/gid
    for label in (arm,'control'):
        with np.load(folder/f'{label}.npz',allow_pickle=False) as z:
            if set(z.files)!=set(a[label]) or any(not np.array_equal(z[k],a[label][k],equal_nan=True) if z[k].dtype.kind not in 'US' else not np.array_equal(z[k],a[label][k]) for k in z.files):raise ContractError('C09 independent worker worlds differ')
    return {'game_id':gid,'arm':arm,'exact_arrays':True,'new_worlds':n,'seconds':t}

def receipt_path(receipt):
    if receipt is None:return None
    receipt=Path(receipt).resolve()
    if not receipt.is_relative_to(ROOT/'analysis/experiments') or receipt.suffix!='.json':raise ContractError('aggregate receipt requires a new JSON under analysis/experiments')
    if receipt.exists():raise FileExistsError(receipt)
    return receipt

def save_result(output,result,receipt=None):
    receipt=receipt_path(receipt)
    create_json(Path(output)/'reproduction.json',result)
    if receipt is not None:create_json(receipt,result)

def run(output,receipt=None):
    start=time.monotonic();output=Path(output).resolve()
    if not output.is_relative_to(ROOT/'data'):raise ContractError('private reproduction output required')
    receipt=receipt_path(receipt)
    output.mkdir(parents=True,exist_ok=False);data.verify();fits={}
    for arm in 'ABC':
        meta=model.fit(arm,output/'models');old=read(data.WORK/'models'/arm/'fit.json')
        if meta['chosen']!=old['chosen'] or meta['hashes']!=old['hashes'] or any(a['selection_nll']!=b['selection_nll'] for a,b in zip(meta['attempts'],old['attempts'])):raise ContractError('fresh C09 selection/refit differs')
        fits[arm]={'selection_exact':True,'final_model_exact':True,'seconds':meta['seconds']}
    f=data.load('panel');x=f[COLS].to_numpy(float)
    with np.load(data.WORK/'probabilities.npz',allow_pickle=False) as z:
        for arm in ['A','B','C','league']:
            if not np.array_equal(model.Predictor(arm,output/'models').predict(x),z[arm]):raise ContractError('fresh C09 probabilities differ')
    # Fit pools have shut down before these independent one-thread workers start.
    gid=data.verify()['game_ids'][0]
    with ProcessPoolExecutor(max_workers=2) as pool:replays=list(pool.map(replay,[(gid,arm,output/'models') for arm in ['A','B','C','league']]))
    initial=read(data.WORK/'decision_audit.json');new=initial['accounting']['new_worlds_checked']+sum(r['new_worlds'] for r in replays);fit_seconds=initial['fit_seconds_initial']+sum(r['seconds'] for r in fits.values());budget=read(data.CONTRACT)['budget']
    if new>budget['new_event_worlds'] or fit_seconds>budget['fit_wall_seconds']:raise ContractError('C09 compute budget exceeded')
    result={'fresh_all_six_selection_attempts_and_three_refits':fits,'exact_probabilities':len(f),'independent_worker_replays':replays,'total_new_worlds':new,'total_fit_seconds':fit_seconds,'seconds':time.monotonic()-start,'decision_audit_sha256':sha256_file(data.WORK/'decision_audit.json'),'production_changed':False};save_result(output,result,receipt);print(result,flush=True);return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--receipt',type=Path,help='optional new aggregate JSON; default private output only');a=p.parse_args();run(a.output,a.receipt)
