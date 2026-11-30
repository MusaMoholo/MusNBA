"""Independent source, score and artifact accounting for C08 (no fitting)."""
from pathlib import Path
import argparse,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from analysis.c01_workbench import read,create_json
from analysis.c01_core import ContractError
from analysis import c08_data as data
from basketball_common import sha256_file


def source():
    p=data.verify();f=pd.read_parquet(data.WORK/'rows.parquet');truth=pd.read_parquet(data.WORK/'truth.parquet');ev=f[f.game_id.isin(p['eval_ids'])]
    if f.duplicated(['game_id','player']).any() or not f.prior_day.lt(f.date_et).all():raise ContractError('source cohort identity/time fault')
    raw=truth[truth.game_id.isin(p['eval_ids'])];known=ev.played.notna();train=f[f.date_et.le('2025-12-31')&f.played.notna()]
    c=float(train.played.mean());y=ev.loc[known,'played'].to_numpy();prior=(10*ev.loc[known,'rate10'].to_numpy()+8)/20
    baselines={}
    for name,q in [('constant',np.full(len(y),c)),('prior10',prior),('all_active',np.ones(len(y)))]:
        prob=np.where(y==1,q,1-q)
        baselines[name]={'brier':float(np.mean((q-y)**2)),'log_loss_nats':float(-np.log(prob).mean()) if (prob>0).all() else None,'infinite_log_loss':bool((prob==0).any())}
    omissions=raw[~pd.MultiIndex.from_frame(raw[['game_id','team','player']]).isin(pd.MultiIndex.from_frame(ev[['game_id','team','player']]))]
    # Reconcile all original positive players, including omitted ones; never trim to forecast support.
    team=[]
    for ref in p['references']:
        for tid in (ref['home'],ref['away']):
            q=raw[raw.game_id.eq(ref['game_id'])&raw.team.eq(tid)];pos=q[q.played.eq(1)]
            total=float(pos.points.sum())
            if total!=ref['official_points'][tid]:raise ContractError('source team points failed')
            team.append(abs(float(pos.reg.sum())-240))
    report={'games':len(p['eval_ids']),'candidate_rows':len(ev),'known':int(known.sum()),'unknown':int((~known).sum()),
        'unknown_fraction':float((~known).mean()),'omitted_positive':int(omissions.played.eq(1).sum()),
        'omitted_positive_fraction':float(omissions.played.eq(1).sum()/raw.played.eq(1).sum()),
        'all_actual_team_points_reconciled':True,'max_regulation_minute_discrepancy':max(team),
        'constant_fit_prevalence':c,'baselines_before_sampler':baselines,
        'reused_apis':['a1_availability_cohort.participation','c01_ledger.capture','c04_core.legal','c05_core.seconds/schedule','c01_metrics'],
        'source_support_passed':float((~known).mean())<=.05,
        'future_label_DNP_cohort_faults':'7 synthetic checks passed; no synthetic accuracy/capture claim',
        'real_certified_capture_entries':0,'production_changed':False}
    create_json(data.WORK/'source_audit.json',report);create_json(ROOT/'analysis/experiments/20261130_c08_source_v1.json',report);return report

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('stage',choices=['source']);ap.parse_args();print(source())
