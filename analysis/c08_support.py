"""Read-only source-blocker audit and optional fresh source-row reconstruction.

No model fits, event generation, protected outcomes or source collection.
"""
from pathlib import Path
import argparse,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from analysis import c08_data as data
from analysis.c01_workbench import read,create_json
from analysis.c01_core import ContractError
from basketball_common import sha256_file

def completeness(f):
    counts=f.groupby(['game_id','team']).played.agg(['size','count'])
    complete=counts[(counts['size']==counts['count'])&counts['size'].ge(5)]
    return {'candidate_team_games':len(counts),'complete_team_games':len(complete),
            'complete_player_rows':int(complete['size'].sum()),
            'known_individual_rows':int(f.played.notna().sum()),
            'all_candidate_rows':len(f)}

def audit():
    p=data.verify();f=pd.read_parquet(data.WORK/'rows.parquet');truth=pd.read_parquet(data.WORK/'truth.parquet')
    outside=pd.read_parquet(data.WORK/'outside.parquet');ev=f[f.game_id.isin(p['eval_ids'])]
    keyed=truth.merge(f[['game_id','team','player']],on=['game_id','team','player'],how='outer',indicator=True,validate='one_to_one')
    missed=keyed[keyed._merge.eq('left_only')]
    # Independent set accounting checks both known and unknown omitted outcomes.
    if len(missed)!=len(outside):raise ContractError('omitted source keys differ')
    t=truth[truth.game_id.isin(p['eval_ids'])]
    current=ev.merge(t[['game_id','team','player','played']],on=['game_id','team','player'],how='left',suffixes=('','_source'),validate='one_to_one')
    if not np.array_equal(current.played,current.played_source,equal_nan=True):raise ContractError('cohort labels differ from reconciled truth')
    training=f[f.date_et.le('2025-12-31')]
    support={'fit_through_September':completeness(training[training.date_et.le('2025-09-30')]),
             'selection_October_November':completeness(training[training.date_et.between('2025-10-01','2025-11-30')]),
             'final_fit_through_December':completeness(training),
             'evaluation_159':completeness(ev)}
    # Collection manifests only. Never open protected-season summaries or boxes.
    manifests=[];development=[]
    for path in sorted((ROOT/'data/raw/espn/runs').glob('*/report.json')):
        report=read(path);day=report.get('slate_date')
        manifests.append({'path':str(path.relative_to(ROOT)),'sha256':sha256_file(path),'slate_date':day,
                          'started':report.get('started'),'finished':report.get('finished')})
        if day and day<='2026-04-30':development.append(str(path.relative_to(ROOT)))
    return {'common_training_support':support,'collection_manifests':manifests,
            'development_collection_manifests':development,'protected_outcomes_opened':False,
            'omitted_keys_independently_reconciled':len(missed),
            'unknown_labels_independently_retained':int(ev.played.isna().sum()),
            'evaluation_unknown_fraction':float(ev.played.isna().mean()),
            'source_gate_passed':bool(ev.played.isna().mean()<=.05),
            'source_gate_limit':.05,'candidate_fits':0,'new_event_worlds':0,'certified_real_forecasts':0,
            'status':'C08 unfinished at source checkpoint: no claim of promised model/adapter capability or forecast gain',
            'missing_deliverables':['three fairly supported fitted participation/minute laws','two-game legal event adapters for all families',
                                    'returned-distribution evaluation','fresh fit/draw/worker reproduction'],
            'contract_sha256':sha256_file(data.CONTRACT),'data_manifest_sha256':sha256_file(data.WORK/'data.json')}

def run(output=None):
    result=audit()
    if output:
        output=Path(output).resolve()
        if not output.is_relative_to(ROOT/'data'):raise ContractError('fresh source rows must stay ignored')
        output.mkdir(parents=True,exist_ok=False)
        raw,p,_=data.load();rows,outside=data.build(raw,set(p['eval_ids']))
        old=pd.read_parquet(data.WORK/'rows.parquet');omitted=pd.read_parquet(data.WORK/'outside.parquet')
        pd.testing.assert_frame_equal(rows,old,check_exact=True);pd.testing.assert_frame_equal(outside,omitted,check_exact=True)
        rows.to_parquet(output/'rows.parquet',index=False);outside.to_parquet(output/'outside.parquet',index=False)
        result['fresh_source_reconstruction']={'rows':len(rows),'omitted_rows':len(outside),'all_values_and_missingness_exact':True,
                                                'scope':'source rows only; no fit/draw/world reproduction claim'}
        create_json(output/'audit.json',result)
    print({k:v for k,v in result.items() if k!='collection_manifests'},flush=True)
    return result

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--rebuild-output',type=Path);a=ap.parse_args();run(a.rebuild_output)
