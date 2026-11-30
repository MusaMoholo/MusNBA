"""Independent returned team-law scores from immutable world arrays."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from analysis import c09_data as data
from analysis.c01_workbench import read,create_json
from analysis.c01_core import ContractError

def audit(root,refs):
    checked=0;maximum=0.
    for ref in refs:
        folder=Path(root)/'games'/ref['game_id'];truth=np.array([ref['official_points'][ref[k]] for k in ('home','away')]);rows=pd.read_parquet(folder/'joint.parquet')
        for row in rows.itertuples():
            with np.load(folder/f'{row.model}.npz',allow_pickle=False) as z:x=z['team']
            if (x[:,0]==x[:,1]).any():raise ContractError('tied returned final game')
            prob=np.count_nonzero(x[:,0]>x[:,1])/len(x);brier=(prob-float(truth[0]>truth[1]))**2
            first=np.sqrt(np.square(x-truth).sum(1)).mean();lag=[]
            for shift in range(1,33):
                y=np.concatenate([x[-shift:],x[:-shift]])
                lag.append(np.sqrt(np.square(x-y).sum(1)).mean())
            energy=first-np.mean(lag)/2
            for saved,value in [(row.p_home,prob),(row.win_brier,brier),(row.energy,energy)]:
                delta=abs(saved-value);maximum=max(maximum,delta);checked+=1
                if delta>1e-10:raise ContractError('independent joint score differs')
    return {'games':len(refs),'joint_scores_checked':checked,'max_abs_difference':maximum,'all_returned_finals_untied':True}

if __name__=='__main__':
    p=data.verify();result=audit(data.WORK,p['references'][:2]);create_json(data.WORK/'joint_audit.json',result);create_json(ROOT/'analysis/experiments/20261130_c09_joint_audit_v1.json',result);print(result)
