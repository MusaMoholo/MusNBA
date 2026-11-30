"""Eight-contrast paired coverage-distance confidence bounds."""
import numpy as np
import pandas as pd

def coverage(reference,candidate):
    keys=['game_id','entity','stat','player','side'];r=reference.set_index(keys).sort_index();c=candidate.set_index(keys).sort_index();a=r.reset_index();a['r']=r.covered80.to_numpy();a['c']=c.covered80.to_numpy();g=a.groupby('game_id',sort=True).agg(r=('r','sum'),c=('c','sum'),n=('r','size'),date_et=('date_et','first'));n=len(g);q=[.05/16,1-.05/16]
    def draw(num_r,num_c,den):
        k=len(den);w=np.random.default_rng(20261125).multinomial(k,[1/k]*k,size=10000);return np.abs((w@num_c)/(w@den)-.8)-np.abs((w@num_r)/(w@den)-.8)
    game=draw(g.r.to_numpy(),g.c.to_numpy(),g.n.to_numpy());blocks=pd.to_datetime(g.date_et).map(lambda d:d.date().toordinal()//7).to_numpy();_,code=np.unique(blocks,return_inverse=True);week=draw(np.bincount(code,weights=g.r),np.bincount(code,weights=g.c),np.bincount(code,weights=g.n))
    return {'change':float(abs(c.covered80.mean()-.8)-abs(r.covered80.mean()-.8)),'familywise_game':np.quantile(game,q).tolist(),'familywise_week':np.quantile(week,q).tolist()}
