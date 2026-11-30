"""Replace only shot_result; keep all remaining head calls and RNG semantics."""
from contextlib import contextmanager
import numpy as np
from analysis.c09_core import History,CONTEXT,check
from analysis.c01_core import ContractError

class View:
    def __init__(self,g,state):
        if state['through']>='2026-01-01' or g.day<='2025-12-31':raise ContractError('future shooting runtime history')
        self.g=g;h=History(state);cache=[]
        for i,pid in enumerate(g.ids):
            opponent=g.game['away_id' if g.side[i]==0 else 'home_id']
            cache.append(h.counts('2026-01-01',np.arange(5),[pid]*5,[opponent]*5))
        self.cache=np.asarray(cache)
    def features(self,cols,n):
        ids=np.asarray(cols['c09_shooter'],int);zone=np.asarray(cols['zone'],int)
        if len(ids)!=n or not np.isin(zone,np.arange(5)).all() or (ids<0).any() or (ids>=len(self.g.ids)).any():raise ContractError('runtime shooter/zone mapping')
        return np.column_stack([*(cols[k] for k in CONTEXT),self.cache[ids,zone]])

@contextmanager
def attached(e,g,view,predictor):
    if predictor.meta['training_through']>=g.day:raise ContractError('future shooting fit')
    old_five,old_actor,old_predict=e._five,e._actor,e.m.predict;calls={'shot_result':0}
    def five(game,st,A,lineup,relative):return {**old_five(game,st,A,lineup,relative),'c09_index':lineup}
    def actor(f,slot):return {**old_actor(f,slot),'c09_shooter':f['c09_index'][np.arange(len(slot)),slot]}
    def predict(name,cols,n):
        if name!='shot_result':return old_predict(name,cols,n)
        law=check(predictor.predict(view.features(cols,n)))
        if len(law)!=n:raise ContractError('runtime shooting probability rows')
        calls[name]+=n;return law
    e._five,e._actor,e.m.predict=five,actor,predict
    try:yield calls
    finally:e._five,e._actor,e.m.predict=old_five,old_actor,old_predict
