"""C11 E2 dated refit of the C05 family-C minute law at an arbitrary cutoff.

Recipe is C05's unchanged: ridge lambda 100 at three chronological origins, empirical whole-team residual library, learned legacy-normal
mixture weight on the final month. Origins are the cutoff minus 31 days, minus 5 more months, minus 12 more months; at cutoff 2025-12-31 this
is exactly C05's (2025-11-30, 2025-06-30, 2024-06-30), which the equivalence stage verifies byte-for-byte. No row dated after the cutoff is read.
"""
from __future__ import annotations
import argparse,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from analysis import c04_models as base,c05_models as c05
from analysis.c04_core import legal
from analysis.c01_metrics import crps
from analysis.c01_workbench import read,create_json
from analysis.c01_core import ContractError
from basketball_common import sha256_file

def origins(cutoff):
    last=pd.Timestamp(cutoff)-pd.Timedelta(days=31);mid=last-pd.DateOffset(months=5);first=mid-pd.DateOffset(months=12)
    return [d.strftime('%Y-%m-%d') for d in (first,mid,last)]

def fit(rows,cutoff,root,first_confirmation_date=None):
    """Returns the fit summary; writes model.json, chronological_means.json and fit.json under a new `root`."""
    if first_confirmation_date is not None and cutoff>=first_confirmation_date:raise ContractError('refit cutoff must precede the first confirmation game')
    root=Path(root);root.mkdir(parents=True,exist_ok=False);start=time.monotonic();f=rows[rows.date_et.le(cutoff)];o1,o2,o3=origins(cutoff);means={};counts={}
    for end in (o1,o2,o3):train=f[f.date_et.le(end)];means[end]=base.ridge_fit(train);counts[end]=len(train)
    day1=(pd.Timestamp(o1)+pd.Timedelta(days=1)).strftime('%Y-%m-%d');window=(pd.Timestamp(o3)+pd.Timedelta(days=1)).strftime('%Y-%m-%d');groups=[];dec=[];mae=[]
    for (day,gid,team),g in f[f.date_et.between(day1,cutoff)].groupby(['date_et','game_id','team'],sort=True):
        g=base.ordered(g);origin=o1 if day<=o2 else o2 if day<=o3 else o3;mu=legal(base.ridge_mean(g,means[origin]));groups.append((g,mu))
        if day>=window:dec.append((g,mu));mae.extend(abs(mu-g.reg.to_numpy()))
    early=[v for v in groups if v[0].date_et.iloc[0]<window];lib=c05.make_library(early)
    pa=c05.Predictor('A',model=means[o3],library=lib,weight=1);pl=c05.Predictor('L',model=means[o3],library=lib,weight=0);pa.training_through=pl.training_through=cutoff
    numerator=0.;denominator=0.;components=[]
    for j,(g,mu) in enumerate(dec):
        a=pa.draw(g,1000,np.random.default_rng(20261126+j),training=True);b=pl.draw(g,1000,np.random.default_rng(30261126+j),training=True)
        for i,y in enumerate(g.reg):
            x=a[:,i];z=b[:,i];ca=crps(x,y);cb=crps(z,y);aa=2*(abs(x-y).mean()-ca);bb=2*(abs(z-y).mean()-cb)
            sz=np.sort(z);prefix=np.r_[0,np.cumsum(sz)];k=np.searchsorted(sz,x);cross=np.mean((x*k-prefix[k]+prefix[-1]-prefix[k]-x*(len(z)-k))/len(z))
            curvature=cross-(aa+bb)/2;linear=ca-cb-curvature;numerator-=linear;denominator+=2*curvature;components.append((ca,cb,curvature))
    weight=float(np.clip(numerator/denominator,0,1)) if denominator>0 else 1.
    model={'mean':means[o3],'library':c05.make_library(groups),'weight':weight};create_json(root/'model.json',model);create_json(root/'chronological_means.json',means)
    result={'cutoff':cutoff,'origins':[o1,o2,o3],'weight_window':[window,cutoff],'hashes':{p:sha256_file(root/p) for p in ('model.json','chronological_means.json')},'training_rows_by_origin':counts,
        'residual_team_games':len(groups),'selection_team_games':len(dec),'training_only_mixture_weight_A':weight,'training_minute_mae':float(np.mean(mae)) if mae else None,'seconds':time.monotonic()-start,
        'code_sha256':sha256_file(Path(__file__)),'recipe_sha256':sha256_file(ROOT/'analysis/c05_models.py'),'production_changed':False}
    create_json(root/'fit.json',result);return result

def predictor(root,cutoff):
    """Runnable family-C law whose future-input guard is the refit cutoff."""
    root=Path(root);meta=read(root/'fit.json')
    if meta['cutoff']!=cutoff or any(sha256_file(root/n)!=h for n,h in meta['hashes'].items()):raise ContractError('refit artifact or cutoff changed')
    m=read(root/'model.json');p=c05.Predictor('C',model=m['mean'],library=m['library'],weight=m['weight']);p.training_through=cutoff;return p

def equivalence(scratch):
    """Refit at C05's cutoff and require C05's recorded artifact hashes exactly."""
    rows=pd.read_parquet(c05.data.WORK/'rows.parquet');ref=read(c05.WORK/'fit.json')
    out=fit(rows,'2025-12-31',scratch);same={n:out['hashes'][n]==ref['hashes'][n] for n in ('model.json','chronological_means.json')}
    return {'cutoff':'2025-12-31','origins':out['origins'],'identical_to_c05':same,'exact':all(same.values()),'weight_refit':out['training_only_mixture_weight_A'],'weight_c05':ref['training_only_mixture_weight_A'],'seconds':out['seconds']}

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('stage',choices=['equivalence','refit']);ap.add_argument('--root',type=Path,required=True);ap.add_argument('--rows',type=Path);ap.add_argument('--cutoff')
    ap.add_argument('--first-confirmation-date',default='2026-11-23');a=ap.parse_args()
    if a.stage=='equivalence':
        r=equivalence(a.root);print(r)
        if not r['exact']:raise SystemExit(1)
    else:print(fit(pd.read_parquet(a.rows),a.cutoff,a.root,a.first_confirmation_date))
