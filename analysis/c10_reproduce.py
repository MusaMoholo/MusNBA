"""Hash-resumable full selection/refits, probabilities and four worker replays."""
from __future__ import annotations
import argparse,gc,sys,time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor,as_completed
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
from analysis import c10_data as data,c10_model as model,c10_rollout as rollout
from analysis.c01_workbench import read,create_json
from analysis.c01_core import ContractError
from basketball_common import sha256_file

def replay(task):
    gid,arm,root=task;root=Path(root);folder=root/'replays'/arm;folder.mkdir(parents=True,exist_ok=False);create_json(folder/'attempt.json',{'game_id':gid,'arm':arm,'new_world_ceiling':2000 if arm!='control' else 1000});rollout.init(root/'models');arrays,times,calls,error,new=rollout.generate(gid,[] if arm=='control' else [arm],force_control=arm=='control')
    for label in ('control',) if arm=='control' else (arm,'control'):
        with np.load(data.WORK/'games'/gid/f'{label}.npz',allow_pickle=False) as z:
            if set(z.files)!=set(arrays[label]):raise ContractError('C10 replay array schema differs')
            for key in z.files:
                same=np.array_equal(z[key],arrays[label][key]) if z[key].dtype.kind in 'US' else np.array_equal(z[key],arrays[label][key],equal_nan=True)
                if not same:raise ContractError('C10 independent worker worlds differ')
    result={'game_id':gid,'arm':arm,'all_arrays_exact':True,'new_worlds':new,'seconds':times};create_json(folder/'receipt.json',result);return result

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

def run(output,resume=False,receipt=None):
    start=time.monotonic();output=Path(output).resolve()
    if not output.is_relative_to(ROOT/'data'):raise ContractError('private C10 reproduction output required')
    if (output/'reproduction.json').exists():raise FileExistsError('completed C10 reproduction refuses overwrite')
    receipt=receipt_path(receipt)
    output.mkdir(parents=True,exist_ok=resume);data.verify();signature={'generation':rollout.signature(),'driver':sha256_file(Path(__file__))};plan=output/'plan.json'
    if read(data.WORK/'wiring.json')['signature']!=signature['generation']:raise ContractError('completed C10 generation sources changed before reproduction')
    if plan.exists():
        if read(plan)!=signature:raise ContractError('C10 reproduction resume provenance differs')
    else:create_json(plan,signature)
    fits={}
    for arm in 'ABC':
        path=output/'models'/arm/'fit.json'
        if resume and path.exists():meta=read(path)
        else:meta=model.fit(arm,output/'models')
        original=read(data.WORK/'models'/arm/'fit.json')
        if meta['hashes']!=original['hashes'] or meta['heads']!=original['heads']:raise ContractError('C10 fresh selection/refit differs')
        model.Predictor(arm,output/'models');fits[arm]={'selection_and_learning_curves_exact':True,'model_files_exact':True,'seconds':meta['seconds']};print('C10 fresh selection/refit identical',arm,flush=True);gc.collect()
    # Rebuild the baseline from independent integer counting rather than reusing its fit.
    baseline_start=time.monotonic();a=data.load('final');ec=Counter(int(0 if y<40 else y-39) for y in a['y']);ac=Counter(int(y%8) for y in a['y'] if y<40);ev=np.array([ec[i]+1 for i in range(4)]);act=np.array([ac[i]+1 for i in range(8)]);profile={'event':(ev/ev.sum()).tolist(),'action':(act/act.sum()).tolist(),'training_through':'2025-12-31'}
    if profile!=read(data.WORK/'profile.json'):raise ContractError('fresh profile baseline differs')
    if not (output/'profile.json').exists():create_json(output/'profile.json',profile)
    baseline_seconds=time.monotonic()-baseline_start;del a;gc.collect();a=data.load('panel');probability_rows=0
    with np.load(data.WORK/'probabilities.npz',allow_pickle=False) as z:
        for arm in ['profile','A','B','C']:
            predictor=model.Predictor(arm,output/'models')
            if arm=='profile':predictor.fit=profile
            for i in range(0,len(a['y']),2000):
                p=predictor.predict(*data.unpack(data.subset(a,slice(i,i+2000))))
                if not np.array_equal(p,z[arm][i:i+2000]):raise ContractError('C10 fresh probabilities differ')
                probability_rows+=len(p)
    del a;gc.collect();gid=data.verify()['game_ids'][0];tasks=[];replays=[]
    for arm in ['A','B','C','control']:
        path=output/'replays'/arm/'receipt.json'
        if resume and path.exists():replays.append(read(path))
        elif (output/'replays'/arm).exists():raise ContractError('retain partial C10 replay before resuming')
        else:tasks.append((gid,arm,output))
    # All fit pools are shut down; each replay explicitly predicts on one thread.
    with ProcessPoolExecutor(max_workers=2) as pool:
        for future in as_completed([pool.submit(replay,t) for t in tasks]):
            r=future.result();replays.append(r);print('C10 worker replay exact',r['arm'],len(replays),'/4',flush=True)
    audit=read(data.WORK/'decision_audit.json');new=audit['returned_world_accounting']['new_worlds_checked']+audit['failed_world_attempt_ceiling']+sum(r['new_worlds'] for r in replays);fit_seconds=audit['initial_fit_seconds']+audit['baseline_fit_wall_upper_seconds']+baseline_seconds+sum(v['seconds'] for v in fits.values());budget=read(data.CONTRACT)['budget']
    if new>budget['new_event_worlds'] or fit_seconds>budget['fit_wall_seconds']:raise ContractError('C10 compute budget exceeded')
    result={'fresh_selection_refits':fits,'baseline_independent_count_refit_exact':True,'baseline_refit_seconds':baseline_seconds,'probability_vectors_exact':probability_rows,'independent_worker_replays':sorted(replays,key=lambda r:r['arm']),'total_new_worlds':new,'total_fit_wall_upper_seconds':fit_seconds,'seconds_this_invocation':time.monotonic()-start,'production_changed':False};save_result(output,result,receipt);print(result,flush=True);return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--resume',action='store_true');p.add_argument('--receipt',type=Path,help='optional new aggregate JSON; default private output only');a=p.parse_args();run(a.output,a.resume,a.receipt)
