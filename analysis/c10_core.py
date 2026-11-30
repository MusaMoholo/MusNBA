"""Globally coupled 43-choice law, compact six-row encoding and derivatives."""
from __future__ import annotations
import numpy as np
from analysis.c03_choices import CONTEXT,PLAYER,check,decode,validate_inputs
from analysis.c01_core import ContractError

def softmax(z):
    z=np.asarray(z,float);z=z-z.max(1,keepdims=True);p=np.maximum(np.exp(z),1e-12);return p/p.sum(1,keepdims=True)

def compact_features(ctx,players):
    n=validate_inputs(ctx,players);c=np.column_stack([ctx[k] for k in CONTEXT]);p=np.stack([players[k] for k in PLAYER],axis=2)
    out=np.empty((n,6,len(CONTEXT)+len(PLAYER)+1),np.float32);out[:,:,:len(CONTEXT)]=c[:,None,:];out[:,:5,len(CONTEXT):-1]=p;out[:,5,len(CONTEXT):-1]=np.nan;out[:,:5,-1]=0;out[:,5,-1]=1
    return out.reshape(n*6,-1)

def compact_labels(y):
    y=np.asarray(y,int)
    if not np.isin(y,np.arange(43)).all():raise ContractError('invalid compact choice label')
    out=np.full((len(y),6),-1.,np.float32);slot=np.where(y<40,y//8,5);channel=np.where(y<40,y%8,y-40);out[np.arange(len(y)),slot]=channel
    return out.ravel()

def compact_law(raw):
    z=np.asarray(raw,float).reshape(-1,6,8)
    # These five positions are padding, not outcome-dependent masks.
    logits=np.concatenate([z[:,:5,:].reshape(-1,40),z[:,5,:3]],axis=1)
    return check(softmax(logits))

def compact_gradient(raw,labels):
    z=np.asarray(raw).reshape(-1,6,8);p=compact_law(z);target=np.asarray(labels).reshape(-1,6);valid=target>=0
    if not np.isin(target,np.arange(-1,8)).all() or not (valid.sum(1)==1).all() or ((target[:,5]>2)&valid[:,5]).any():raise ContractError('invalid compact supervision')
    grad=np.zeros(z.shape);grad[:,:5,:]=p[:,:40].reshape(-1,5,8);grad[:,5,:3]=p[:,40:];hess=2*np.maximum(grad*(1-grad),1e-6);r,s=np.nonzero(valid);grad[r,s,target[valid].astype(int)]-=1
    return grad.reshape(-1,8),hess.reshape(-1,8)

def normalisation(x,fit=None):
    x=np.asarray(x,float)
    if fit is None:
        mu=np.nan_to_num(np.nanmean(x,axis=0));sd=np.nanstd(x,axis=0);fit={'mean':mu.tolist(),'sd':np.where(np.isfinite(sd)&(sd>1e-7),sd,1).tolist()}
    z=np.clip(np.nan_to_num((x-fit['mean'])/fit['sd']),-8,8)
    return np.column_stack([z,np.isnan(x),np.ones(len(x))]),fit

def additive_arrays(ctx,players,norm=None):
    n=validate_inputs(ctx,players);c=np.column_stack([ctx[k] for k in CONTEXT]);p=np.stack([players[k] for k in PLAYER],axis=2);u=np.nan_to_num(players['usage_share'],nan=.2);u=u-u.mean(1,keepdims=True)
    c,cn=normalisation(c,None if norm is None else norm['context']);p,pn=normalisation(p.reshape(n*5,-1),None if norm is None else norm['player'])
    return c,p.reshape(n,5,-1),u,{'context':cn,'player':pn}

def additive_parts(w,nc,np_):
    a=nc*11;b=a+np_*8
    return w[:a].reshape(nc,11),w[a:b].reshape(np_,8),w[b:].reshape(nc,8)

def additive_law(w,c,p,u):
    cw,pw,iw=additive_parts(w,c.shape[1],p.shape[2]);base=c@cw;actor=base[:,None,:8]+p@pw+(c@iw)[:,None,:]*u[:,:,None]
    return check(softmax(np.column_stack([actor.reshape(-1,40),base[:,8:]])))

def additive_objective(w,c,p,u,y,l2):
    law=additive_law(w,c,p,u);loss=float(-np.log(law[np.arange(len(y)),y]).mean()+.5*l2*(w@w));d=law;d[np.arange(len(y)),y]-=1;d/=len(y);a=d[:,:40].reshape(-1,5,8);gc=c.T@np.column_stack([a.sum(1),d[:,40:]]);gp=p.reshape(-1,p.shape[2]).T@a.reshape(-1,8);gi=c.T@(a*u[:,:,None]).sum(1)
    return loss,np.concatenate([gc.ravel(),gp.ravel(),gi.ravel()])+l2*w

def profile_law(ctx,players,fit):
    n=validate_inputs(ctx,players);usage=np.asarray(players['usage_share'],float);usage=np.where(np.isfinite(usage),np.maximum(usage,1e-8),.2);usage/=usage.sum(1,keepdims=True)
    mixes=np.stack([players[f'mix_{z}'] for z in ('rim','paint','mid','corner3','above3')],axis=2);mixes=np.where(np.isfinite(mixes),np.maximum(mixes,1e-6),.2);mixes/=mixes.sum(2,keepdims=True);action=np.broadcast_to(np.asarray(fit['action']),(n,5,8)).copy();shot=action[:,:,:5].sum(2);action[:,:,:5]=mixes*shot[:,:,None];event=np.asarray(fit['event']);out=np.column_stack([(event[0]*usage[:,:,None]*action).reshape(n,40),np.broadcast_to(event[1:],(n,3))]);return check(out/out.sum(1,keepdims=True))
