"""Three credible conversion MVPs with full-history training-only selection."""
from __future__ import annotations
import argparse,gc,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import lightgbm as lgb
from scipy.optimize import minimize
from analysis import c09_data as data
from analysis.c09_core import COLS,CONTEXT,count_law,normalise
from analysis.c01_core import ContractError
from analysis.c01_workbench import read,create_json
from basketball_common import sha256_file

def nll(p,y):return float(-np.log(p[np.arange(len(y)),y]).mean())

def transform(x,fit=None):
    # Counts are transformed identically for every model; count MVP uses raw counts separately.
    x=x.copy().astype(float);x[:,len(CONTEXT):]=np.log1p(x[:,len(CONTEXT):]);zone=x[:,0].astype(int);x=x[:,1:]
    if fit is None:
        mean=np.nanmean(x,axis=0);sd=np.nanstd(x,axis=0);fit={'mean':np.nan_to_num(mean).tolist(),'sd':np.where(np.isfinite(sd)&(sd>1e-7),sd,1).tolist()}
    z=np.clip(np.nan_to_num((x-fit['mean'])/fit['sd']),-8,8);oh=np.eye(5)[zone]
    return np.concatenate([oh,z,np.isnan(x),*(z*oh[:,i,None] for i in range(5))],axis=1),fit

def linear(x,y,cfg):
    z,norm=transform(x);target=np.eye(3)[y];curve=[];last={};start=time.monotonic();lam=cfg['l2']
    def objective(w):
        w=w.reshape(z.shape[1],3);raw=z@w;raw-=raw.max(1,keepdims=True);p=normalise(np.exp(raw));loss=nll(p,y)+.5*lam*np.square(w).sum();grad=z.T@(p-target)/len(y)+lam*w;last.update(loss=loss,gradient=float(abs(grad).max()));return loss,grad.ravel()
    def cb(w):
        curve.append(dict(last))
        if len(curve)%50==0:print('C09 logit',len(curve),last,'seconds',round(time.monotonic()-start,1),flush=True)
    conf=read(data.CONTRACT)['logit'];r=minimize(objective,np.zeros(z.shape[1]*3),jac=True,method='L-BFGS-B',callback=cb,options={'maxiter':conf['maxiter'],'gtol':conf['gtol'],'ftol':conf['ftol'],'maxls':40});loss,grad=objective(r.x)
    return {'normalisation':norm,'weights':r.x.reshape(z.shape[1],3).tolist()}, {'iterations':int(r.nit),'gradient_inf':float(abs(grad).max()),'converged':bool(abs(grad).max()<=conf['gradient_acceptance']),'message':str(r.message),'curve':curve}

def tree(x,y,vx,vy,cfg,rounds=None):
    c=read(data.CONTRACT)['tree'];params={**cfg,**{k:c[k] for k in ('learning_rate','min_data_in_leaf','max_bin','num_threads','seed','deterministic')},'objective':'multiclass','num_class':3,'metric':'multi_logloss','verbosity':-1,'force_col_wise':True,'feature_pre_filter':False};history={};tr=lgb.Dataset(x,label=y)
    if rounds is None:
        va=lgb.Dataset(vx,label=vy,reference=tr);m=lgb.train(params,tr,num_boost_round=c['max_rounds'],valid_sets=[tr,va],callbacks=[lgb.early_stopping(c['early_stopping'],verbose=False),lgb.record_evaluation(history),lgb.log_evaluation(100)]);info={'rounds':int(m.best_iteration),'converged':len(history['valid_1']['multi_logloss'])<c['max_rounds'],'curves':history}
    else:m=lgb.train(params,tr,num_boost_round=rounds);info={'rounds':int(rounds)}
    return m,info

def predict_fitted(family,m,x):
    if family in ('A','league'):return count_law(x,**m,league_only=family=='league')
    if family=='B':
        z,_=transform(x,m['normalisation']);raw=z@np.asarray(m['weights']);return normalise(np.exp(raw-raw.max(1,keepdims=True)))
    return normalise(m.predict(x,num_threads=1))

def fit(family,root=None):
    data.verify();folder=Path(root or data.WORK/'models')/family;folder.mkdir(parents=True,exist_ok=False);start=time.monotonic();contract=read(data.CONTRACT);tr=data.load('train');va=data.load('selection');x=tr[COLS].to_numpy(float);y=tr.y.to_numpy();vx=va[COLS].to_numpy(float);vy=va.y.to_numpy();sizes={'train':len(y),'selection':len(vy)};del tr,va;gc.collect();attempts=[]
    for i,cfg in enumerate(contract['recipes'][family]):
        print('C09 fit',family,i,'full rows',sizes,flush=True);t=time.monotonic()
        if family=='A':m=cfg;info={'converged':True,'estimator':'closed form positive hierarchical count law'}
        elif family=='B':m,info=linear(x,y,cfg)
        else:m,info=tree(x,y,vx,vy,cfg)
        info.update(configuration=cfg,selection_nll=nll(predict_fitted(family,m,vx),vy),seconds=time.monotonic()-t);attempts.append(info)
    chosen=min(range(len(attempts)),key=lambda i:(attempts[i]['selection_nll'],i));cfg=contract['recipes'][family][chosen];del x,y,vx,vy,m;gc.collect();f=data.load('final');x=f[COLS].to_numpy(float);y=f.y.to_numpy();sizes['final']=len(y);del f;gc.collect()
    if family=='A':m=cfg;final={'converged':True}
    elif family=='B':m,final=linear(x,y,cfg)
    else:m,final=tree(x,y,None,None,cfg,attempts[chosen]['rounds'])
    path=folder/('model.txt' if family=='C' else 'model.json')
    if family=='C':m.save_model(str(path))
    else:create_json(path,m)
    meta={'family':family,'training_through':'2025-12-31','sizes':sizes,'attempts':attempts,'chosen':chosen,'final':final,'converged':attempts[chosen]['converged'] and final.get('converged',True),'hashes':{path.name:sha256_file(path)},'sources':{str(p.relative_to(ROOT)):sha256_file(p) for p in (Path(__file__),data.CONTRACT,data.WORK/'data.json')},'seconds':time.monotonic()-start}
    create_json(folder/'fit.json',meta);print('C09 fitted',family,'seconds',meta['seconds'],'converged',meta['converged'],flush=True);return meta

class Predictor:
    def __init__(self,family,root=None):
        self.family=family
        if family=='league':self.meta={'training_through':'2025-12-31'};self.model={};return
        folder=Path(root or data.WORK/'models')/family;self.meta=read(folder/'fit.json')
        if any(sha256_file(ROOT/p)!=h for p,h in self.meta['sources'].items()) or any(sha256_file(folder/p)!=h for p,h in self.meta['hashes'].items()):raise ContractError('C09 fit provenance changed')
        self.model=lgb.Booster(model_file=str(folder/'model.txt')) if family=='C' else read(folder/'model.json')
    def predict(self,x):return predict_fitted(self.family,self.model,np.asarray(x,float))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('family',choices=['A','B','C','all']);p.add_argument('--output',type=Path);a=p.parse_args()
    for family in ('ABC' if a.family=='all' else a.family):fit(family,a.output)
