"""C09 three-outcome law and strictly previous-day shooting histories."""
from __future__ import annotations
import numpy as np
from analysis.c01_core import ContractError

CONTEXT=['zone','distance','lateral','shot_time','period','start_clock','margin','fouls_off','fouls_def','off_home','start_code']
HISTORY=[f'{pool}_{k}' for pool in ('league','shooter','opponent') for k in ('miss','make','and_one','support')]
COLS=CONTEXT+HISTORY
PRIOR=np.array([1.,1.,.02])

def check(p):
    p=np.asarray(p,float)
    if p.ndim!=2 or p.shape[1]!=3 or not np.isfinite(p).all() or (p<=0).any() or not np.allclose(p.sum(1),1,atol=1e-9,rtol=0):
        raise ContractError('invalid shot-result law')
    return p

def normalise(p):
    p=np.asarray(p,float)
    if not np.isfinite(p).all() or (p<0).any():raise ContractError('invalid shot mass')
    p=np.maximum(p,1e-12);return check(p/p.sum(1,keepdims=True))

def validate(f,training=False):
    if f.empty or set(COLS)-set(f) or f.key.duplicated().any():raise ContractError('shot keys/features missing or duplicated')
    if np.isinf(f[COLS].to_numpy(float)).any() or not np.isin(f.y,[0,1,2]).all():raise ContractError('invalid shot inputs/labels')
    if training and (f.date_et.lt('2022-12-01').any() or f.date_et.gt('2025-12-31').any()):raise ContractError('future shot training result')
    if not (f.history_through<f.date_et).all():raise ContractError('same-day/future shot history')
    if not np.isin(f.zone,np.arange(5)).all():raise ContractError('shot zone mapping')

class History:
    def __init__(self,state=None):
        self.state=state or {'through':'2022-11-30','pools':{}}
    def counts(self,day,zone,shooter,opponent):
        if self.state['through']>=day:raise ContractError('same-day/future result injection')
        out=[]
        for pool,ids in [('league',np.repeat('*',len(zone))),('shooter',shooter),('opponent',opponent)]:
            a=[]
            for z,pid in zip(zone,ids):
                v=self.state['pools'].get(f'{pool}/{pid}/{int(z)}')
                age=(np.datetime64(day)-np.datetime64(v[0])).astype(int) if v else 0
                a.append(np.asarray(v[1:],float)*2**(-age/365.) if v else np.zeros(3))
            a=np.asarray(a);out.append(np.column_stack([a,a.sum(1)]))
        return np.concatenate(out,axis=1).astype(np.float32)
    def update(self,f):
        days=f.date_et.unique()
        if len(days)!=1 or days[0]<=self.state['through']:raise ContractError('history update order')
        day=str(days[0])
        for pool,col in [('league',None),('shooter','actor'),('opponent','defense')]:
            q=f.assign(pool_id='*' if col is None else f[col].astype(str))
            for (pid,z),g in q.groupby(['pool_id','zone'],sort=True):
                key=f'{pool}/{pid}/{int(z)}';v=self.state['pools'].get(key)
                old=np.asarray(v[1:],float)*2**(-(np.datetime64(day)-np.datetime64(v[0])).astype(int)/365.) if v else np.zeros(3)
                self.state['pools'][key]=[day,*(old+np.bincount(g.y,minlength=3)).tolist()]
        self.state['through']=day

def count_law(x,strength=100.,league_only=False):
    x=np.asarray(x);l=x[:,len(CONTEXT):len(CONTEXT)+3].astype(float)
    league=normalise(l+PRIOR*10)
    if league_only:return league
    s=x[:,len(CONTEXT)+4:len(CONTEXT)+7];o=x[:,len(CONTEXT)+8:len(CONTEXT)+11]
    shooter=normalise(s+strength*league);opponent=normalise(o+strength*5*league)
    # Log pooling preserves positive three-outcome mass; no score correction.
    return normalise(shooter*np.sqrt(opponent/league))
