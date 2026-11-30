"""Full-history separate trees, coupled additive and coupled nonlinear choices."""
from __future__ import annotations
import argparse,gc,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import lightgbm as lgb
from scipy.optimize import minimize
from analysis import c10_data as data
from analysis.c10_core import (compact_features,compact_labels,compact_law,compact_gradient,additive_arrays,additive_law,additive_objective,softmax,profile_law)
from analysis.c03_choices import CONTEXT,PLAYER,check,validate_inputs
from analysis.c03_model import head_arrays
from analysis.c01_workbench import read,create_json
from analysis.c01_core import ContractError
from basketball_common import sha256_file

def tree(x,y,vx,vy,kind,rounds=None):
    cfg=read(data.CONTRACT)['tree'];params={k:cfg[k] for k in ('num_leaves','lambda_l2','learning_rate','min_data_in_leaf','max_bin','num_threads','seed','deterministic')};params.update(verbosity=-1,force_col_wise=True,feature_pre_filter=False)
    if kind=='shared':
        def objective(pred,ds):return compact_gradient(pred,ds.get_label())
        def metric(pred,ds):
            p=compact_law(pred);target=ds.get_label().reshape(-1,6);r,s=np.nonzero(target>=0);labels=np.where(s<5,s*8+target[r,s],40+target[r,s]).astype(int);return 'joint_nll',float(-np.log(p[r,labels]).mean()),False
        params.update(objective=objective,num_class=8,metric='None')
    elif kind=='who':
        def objective(pred,ds):
            p=softmax(np.asarray(pred).reshape(-1,5)).ravel();return p-ds.get_label(),2*np.maximum(p*(1-p),1e-6)
        def metric(pred,ds):
            p=softmax(np.asarray(pred).reshape(-1,5));return 'actor_nll',float(-np.sum(ds.get_label().reshape(-1,5)*np.log(p))/len(p)),False
        params.update(objective=objective,metric='None')
    else:params.update(objective='multiclass',num_class=4 if kind=='event' else 8,metric='multi_logloss');metric=None
    tr=lgb.Dataset(x,label=y);history={}
    if rounds is None:
        va=lgb.Dataset(vx,label=vy,reference=tr);m=lgb.train(params,tr,num_boost_round=cfg['max_rounds'],valid_sets=[tr,va],feval=metric,callbacks=[lgb.early_stopping(cfg['early_stopping'],verbose=False),lgb.record_evaluation(history),lgb.log_evaluation(100)]);curve=next(iter(history['valid_1'].values()));info={'rounds':int(m.best_iteration),'converged':len(curve)<cfg['max_rounds'],'curves':history}
    else:m=lgb.train(params,tr,num_boost_round=rounds);info={'rounds':int(rounds)}
    return m,info

def linear(a):
    c,p,u,norm=additive_arrays(*data.unpack(a));y=a['y'];cfg=read(data.CONTRACT)['recipes']['B'];curve=[];last={};start=time.monotonic()
    def fn(w):
        loss,g=additive_objective(w,c,p,u,y,cfg['l2']);last.update(loss=loss,gradient_inf=float(abs(g).max()));return loss,g
    def cb(w):
        curve.append(dict(last))
        if len(curve)%25==0:print('C10 coupled logit',len(curve),last,'seconds',round(time.monotonic()-start,1),flush=True)
    r=minimize(fn,np.zeros(c.shape[1]*19+p.shape[2]*8),jac=True,method='L-BFGS-B',callback=cb,options={'maxiter':cfg['maxiter'],'ftol':cfg['ftol'],'gtol':cfg['gtol'],'maxls':40});loss,g=fn(r.x)
    return {'normalisation':norm,'weights':r.x.tolist()},{'iterations':int(r.nit),'gradient_inf':float(abs(g).max()),'converged':bool(abs(g).max()<=cfg['gradient_acceptance']),'message':str(r.message),'curve':curve}

def fit(family,root=None):
    data.verify();start=time.monotonic();folder=Path(root or data.WORK/'models')/family;folder.mkdir(parents=True,exist_ok=False);info={};hashes={};sizes={}
    if family=='A':
        for name in ('event','who','what'):
            a=data.load('train');v=data.load('selection');sizes.update(train=len(a['y']),selection=len(v['y']));x,y,_,_=head_arrays(a,name);vx,vy,_,_=head_arrays(v,name);del a,v;gc.collect();print('C10 select A',name,'all rows',len(y),flush=True);m,selection=tree(x,y,vx,vy,name);del x,y,vx,vy,m;gc.collect();a=data.load('final');sizes['final']=len(a['y']);x,y,_,_=head_arrays(a,name);del a;gc.collect();print('C10 refit A',name,flush=True);m,final=tree(x,y,None,None,name,selection['rounds']);path=folder/f'{name}.txt';m.save_model(str(path));hashes[path.name]=sha256_file(path);info[name]={'selection':selection,'final':final};del m,x,y;gc.collect()
        converged=all(i['selection']['converged'] for i in info.values())
    elif family=='B':
        a=data.load('train');sizes['train']=len(a['y']);print('C10 select B all rows',sizes['train'],flush=True);m,selection=linear(a);del a;gc.collect();v=data.load('selection');sizes['selection']=len(v['y']);c,p,u,_=additive_arrays(*data.unpack(v),m['normalisation']);prob=additive_law(np.array(m['weights']),c,p,u);selection['selection_nll']=float(-np.log(prob[np.arange(len(prob)),v['y']]).mean());del c,p,u,prob,v,m;gc.collect();a=data.load('final');sizes['final']=len(a['y']);print('C10 refit B',sizes['final'],flush=True);m,final=linear(a);path=folder/'model.json';create_json(path,m);hashes[path.name]=sha256_file(path);info={'selection':selection,'final':final};converged=selection['converged'] and final['converged']
    else:
        a=data.load('train');v=data.load('selection');sizes.update(train=len(a['y']),selection=len(v['y']));x=compact_features(*data.unpack(a));y=compact_labels(a['y']);vx=compact_features(*data.unpack(v));vy=compact_labels(v['y']);del a,v;gc.collect();print('C10 select C groups',sizes,'compact rows',len(y),flush=True);m,selection=tree(x,y,vx,vy,'shared');del m,x,y,vx,vy;gc.collect();a=data.load('final');sizes['final']=len(a['y']);x=compact_features(*data.unpack(a));y=compact_labels(a['y']);del a;gc.collect();print('C10 refit C groups',sizes['final'],flush=True);m,final=tree(x,y,None,None,'shared',selection['rounds']);path=folder/'shared.txt';m.save_model(str(path));hashes[path.name]=sha256_file(path);info={'selection':selection,'final':final};converged=selection['converged']
    meta={'family':family,'training_through':'2025-12-31','sizes':sizes,'heads':info,'converged':bool(converged),'hashes':hashes,'sources':{str(p.relative_to(ROOT)):sha256_file(p) for p in (Path(__file__),data.CONTRACT,data.WORK/'data.json')},'seconds':time.monotonic()-start};create_json(folder/'fit.json',meta);print('C10 fitted',family,'seconds',meta['seconds'],'converged',converged,flush=True);return meta

def fit_profile():
    a=data.load('final');y=a['y'];event=np.where(y<40,0,y-39);ec=np.bincount(event,minlength=4)+1;ac=np.bincount(y[y<40]%8,minlength=8)+1;fit={'event':(ec/ec.sum()).tolist(),'action':(ac/ac.sum()).tolist(),'training_through':'2025-12-31'};create_json(data.WORK/'profile.json',fit);return fit

class Predictor:
    def __init__(self,family,root=None):
        self.family=family
        if family=='profile':self.fit=read(data.WORK/'profile.json');self.meta={'training_through':'2025-12-31'};return
        folder=Path(root or data.WORK/'models')/family;self.meta=read(folder/'fit.json')
        if any(sha256_file(ROOT/n)!=h for n,h in self.meta['sources'].items()) or any(sha256_file(folder/n)!=h for n,h in self.meta['hashes'].items()):raise ContractError('C10 fit provenance changed')
        self.models={n.split('.')[0]:read(folder/n) if n.endswith('.json') else lgb.Booster(model_file=str(folder/n)) for n in self.meta['hashes']}
    def predict(self,ctx,players):
        n=validate_inputs(ctx,players)
        if self.family=='profile':return profile_law(ctx,players,self.fit)
        if self.family=='B':
            m=self.models['model'];c,p,u,_=additive_arrays(ctx,players,m['normalisation']);return additive_law(np.array(m['weights']),c,p,u)
        if self.family=='C':return compact_law(self.models['shared'].predict(compact_features(ctx,players),raw_score=True,num_threads=1))
        c=np.column_stack([ctx[k] for k in CONTEXT]);p=np.stack([players[k] for k in PLAYER],axis=2);x=np.concatenate([np.repeat(c[:,None,:],5,axis=1),p],axis=2).reshape(n*5,-1);e=self.models['event'].predict(c,num_threads=1);w=softmax(self.models['who'].predict(x,raw_score=True,num_threads=1).reshape(n,5));act=self.models['what'].predict(x,num_threads=1).reshape(n,5,8);out=np.column_stack([(e[:,0,None,None]*w[:,:,None]*act).reshape(n,40),e[:,1:]]);out=np.maximum(out,1e-12);return check(out/out.sum(1,keepdims=True))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('family',choices=['A','B','C','all','profile']);p.add_argument('--output',type=Path);a=p.parse_args()
    if a.family=='profile':fit_profile()
    else:
        for family in ('ABC' if a.family=='all' else a.family):fit(family,a.output)
