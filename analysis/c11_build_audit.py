"""C11 E2 build accounting: extended rows and dated refit must reproduce the audited C04/C05 artifacts exactly, then the cutoff fit is recorded."""
from __future__ import annotations
import json,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from analysis import c11_rows as rows,c11_refit as refit
from analysis.c01_workbench import read,create_json
from basketball_common import sha256_file
WORK=ROOT/'data/derived/experiments/c11_rotation_process_v1'
OUT=ROOT/'analysis/experiments/20261201_c11_e2_build_audit_v1.json'

if __name__=='__main__':
    if OUT.exists():raise FileExistsError(OUT)
    with tempfile.TemporaryDirectory() as tmp:
        fit_equivalence=refit.equivalence(Path(tmp)/'c05')
    row_equivalence=rows.equivalence();cut=read(WORK/'refit_20261122/fit.json')
    for name,part in (('rows',row_equivalence),('refit',fit_equivalence)):
        if not part['exact']:raise SystemExit(f'{name} equivalence failed')
    result={'kind':'C11 E2 build accounting','rows_equivalence_through_2026_04_12':row_equivalence,'refit_equivalence_at_2025_12_31':fit_equivalence,
        'cutoff_refit':{k:cut[k] for k in ('cutoff','origins','weight_window','training_rows_by_origin','residual_team_games','selection_team_games','training_only_mixture_weight_A','training_minute_mae','hashes')},
        'rows_through_2026_11_22':{'sha256':sha256_file(WORK/'rows_20261122.parquet')},
        'sources':{p:sha256_file(ROOT/p) for p in ('analysis/c11_rows.py','analysis/c11_refit.py','analysis/c05_models.py','analysis/c04_data.py')},
        'tests':'tests/test_c11_refit.py: origins, refused cutoff, post-cutoff rows cannot change the fit, pre-cutoff rows do',
        'confirmation_games_opened':False,'production_changed':False}
    create_json(OUT,result);print(json.dumps(result,indent=1)[:1800])
