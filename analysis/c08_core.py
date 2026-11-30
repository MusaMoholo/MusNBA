"""Exact laws conditional on at least five available players; no roster repair."""
import numpy as np
from analysis.c01_core import ContractError
from analysis.c04_core import legal
from analysis.c05_core import seconds

def conditional(p, worlds, rng):
    p=np.asarray(p,float);n=len(p)
    if n<5 or not np.isfinite(p).all() or ((p<0)|(p>1)).any():raise ContractError('invalid participation probabilities')
    # tail[i,k] = P(at least k successes among i:); exact truncated DP.
    tail=np.zeros((n+1,6));tail[:,0]=1
    for i in range(n-1,-1,-1):tail[i,1:]=(1-p[i])*tail[i+1,1:]+p[i]*tail[i+1,:5]
    normal=tail[0,5]
    if normal<=0:raise ContractError('zero probability of legal roster')
    a=np.zeros((worlds,n),bool);need=np.full(worlds,5)
    for i in range(n):
        den=tail[i,need];q=p[i]*tail[i+1,np.maximum(need-1,0)]/den
        a[:,i]=rng.random(worlds)<q;need=np.maximum(need-a[:,i],0)
    marg=np.zeros(n)
    # Independent leave-one-out exact probability; small NBA roster, no approximation.
    for i in range(n):
        pmf=np.array([1.])
        for j,v in enumerate(p):
            if i!=j:pmf=np.convolve(pmf,[1-v,v])
        marg[i]=p[i]*pmf[4:].sum()/normal
    if not (a.sum(1)>=5).all():raise ContractError('conditional roster fault')
    return a,marg,float(normal)

def empirical(masks, worlds, rng):
    masks=np.asarray(masks,bool)
    if masks.ndim!=2 or masks.shape[1]<5:raise ContractError('invalid empirical roster')
    valid=masks.sum(1)>=5
    if not valid.any():raise ContractError('no legal analogue roster')
    accepted=masks[valid]
    return accepted[rng.integers(len(accepted),size=worlds)],accepted.mean(0),float(valid.mean())

def minute_draws(f, masks, noise, rng):
    masks=np.asarray(masks,bool);out=np.zeros(masks.shape,float)
    mu=f.positive_min5.to_numpy(float)
    for j,m in enumerate(masks):
        if m.sum()<5:raise ContractError('minute allocation lacks five eligible players')
        source=np.asarray(noise[rng.integers(len(noise))],float)
        idx=np.minimum((np.arange(m.sum())+.5)*len(source)/m.sum(),len(source)-1).astype(int)
        out[j,m]=seconds(legal(mu[m]+source[idx]))/60
    if not np.allclose(out.sum(1),240) or (out[~masks]!=0).any():raise ContractError('unavailable minute allocation')
    return out

def binary_scores(p,y):
    p=np.asarray(p,float);y=np.asarray(y,float)
    if p.shape!=y.shape or not np.isfinite(p).all() or ((p<0)|(p>1)).any() or not np.isin(y,[0,1]).all():raise ContractError('unknown binary truth/probability')
    prob=np.where(y==1,p,1-p)
    return (p-y)**2,np.where(prob>0,-np.log(np.maximum(prob,1e-300)),np.inf)
