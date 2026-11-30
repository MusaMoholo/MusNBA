"""Independent source/phase reconstruction and decision arithmetic."""
from __future__ import annotations
import argparse,sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from analysis import c10_data as data,c03_audit as prior
from analysis.c01_workbench import read,create_json
from analysis.c01_core import ContractError
from basketball_common import sha256_file

def source():
    p=data.verify();adapter=SimpleNamespace(**{**vars(data),'Boundary':data.old.Boundary})
    if (data.WORK/'phase_audit.json').exists():
        fault=read(data.WORK/'faults/source_audit_v1/fault.json')
        if fault['source_data_sha256']!=sha256_file(data.WORK/'data.json') or fault['completed_phase_audit_sha256']!=sha256_file(data.WORK/'phase_audit.json'):raise ContractError('source audit technical resume provenance differs')
        parity=read(data.WORK/'phase_audit.json')
    else:
        with patch.object(prior,'data',adapter):parity=prior.parity(data.WORK/'phase_audit.json')
    splits={}
    for name in ('train','selection','final','panel'):
        a=data.load(name);splits[name]={'rows':len(a['y']),'games':len(np.unique(a['game_id'])),'first':str(min(a['date_et'])),'last':str(max(a['date_et']))}
    result={'splits':splits,'phase_and_label_reconstruction':parity,'reuse_audit_sha256':sha256_file(ROOT/'analysis/c03_audit.py'),'recipe_sha256':sha256_file(data.CONTRACT),'data_sha256':sha256_file(data.WORK/'data.json'),'frozen_before_fits':not (data.WORK/'models').exists(),'production_changed':False}
    create_json(data.WORK/'source_audit.json',result);create_json(ROOT/'analysis/experiments/20261130_c10_source_audit_v1.json',result);print(result,flush=True);return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['source']);a=p.parse_args();source()
