"""C11 E2 confirmation: freeze manifest, guarded opening, one registered reading on the unopened cohort.

Frozen criteria are analysis/c11_contract_v2.json as amended by v3 (team-points limit +0.10 CRPS points) and v4 (single-pass engine option, parity gate). Stages:
  freeze     hash recipe, refit artifacts, rows, harness code and production node models into a manifest (commit and push it before opening)
  open-check list every refusal that would block opening, without opening anything
  run        replay the first 150 eligible final games (native, bridge, finalist through the production engine option) in ten workers; resumable, hashed receipts
  summarise  one reading, familywise over the 15 registered contrasts; refuses to overwrite
`--rehearsal` wires the same code on exposed games into a separate namespace; it can never write the official receipts.
"""
from __future__ import annotations
import argparse,hashlib,json,subprocess,sys,time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor,as_completed
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from analysis import c11_fresh as fr,c11_single as single,c11_refit as refit,c11_rows as rows_module,c01_metrics as metrics
from analysis.c04_compare import interval,coverage
from analysis.c01_workbench import read,create_json
from analysis.c01_core import ContractError
from basketball_common import DERIVED,sha256_file
WORK=ROOT/'data/derived/experiments/c11_rotation_process_v1'
CUTOFF='2026-11-22';FIRST='2026-11-23';COHORT=150;WORLDS=1000;FAMILY=15
FREEZE=ROOT/'analysis/experiments/c11_e2_confirmation_freeze_v1.json';READING=ROOT/'analysis/experiments/c11_e2_confirmation_v1.json'
ELIGIBLE={'regular','group'}
CODE=['analysis/c11_confirm.py','analysis/c11_single.py','analysis/c11_parity.py','analysis/c11_fresh.py','scripts/learned_minutes.py','analysis/c02_runtime.py','analysis/c11_refit.py','analysis/c11_rows.py','analysis/c05_models.py','analysis/c05_rollout.py','analysis/c05_core.py',
      'analysis/c05_screen.py','analysis/c04_core.py','analysis/c04_data.py','analysis/c04_models.py','analysis/c04_rollout.py','analysis/c04_compare.py','analysis/c02_rollout.py',
      'analysis/c01_contexts.py','analysis/c01_metrics.py','analysis/rule3_confirmation.py','scripts/engine.py','scripts/backtest.py','scripts/minutes.py','scripts/foul_out.py',
      'scripts/late_clock.py','scripts/rotations.py','scripts/features.py','scripts/nodes.py','scripts/projection.py','scripts/aggregate.py','scripts/train.py','scripts/evaluate.py',
      'analysis/c11_contract_v2.json','analysis/c11_contract_v3.json','analysis/c11_contract_v4.json']
KEYS=['player/pts','player/min','player/reb','player/ast','player/fg3m','team/points','game/total','game/margin']
LIMITS={'player/reb':0.05,'player/ast':0.05,'player/fg3m':0.02,'team/points':0.10,'game/total':0.15,'game/margin':0.15}

def digest(paths):return {str(p.relative_to(ROOT)) if p.is_absolute() else str(p):sha256_file(ROOT/p) for p in paths}

def prefix_digest():
    """Hash of the production pregame/team rows dated on or before the cutoff: later nightly rebuilds may append games but must not rewrite these."""
    spec=read(ROOT/'models/v1.3.json');features=Path(spec['default']['features']).parent;out={}
    for name,keys in (('pregame',['game_id','player']),('team_pregame',['game_id','team'])):
        f=pd.read_parquet(features/f'{name}.parquet');f=f[f.date_et<=CUTOFF].sort_values(keys,kind='stable').reset_index(drop=True)
        out[name]={'rows':len(f),'sha256':hashlib.sha256(pd.util.hash_pandas_object(f,index=False).to_numpy().tobytes()).hexdigest()}
    return out

def manifest():
    models=sorted((ROOT/'data/models/v1.3').iterdir())+[ROOT/'data/models/v1.3-r3/clock.json',ROOT/'models/v1.3.json']
    refit_dir=WORK/'refit_20261122'
    return {'code':digest([ROOT/p for p in CODE]),'node_models_and_config':digest(models),'refit':digest([refit_dir/n for n in ('model.json','chronological_means.json','fit.json')]),
        'rows_through_cutoff':digest([WORK/'rows_20261122.parquet']),'production_feature_rows_through_cutoff':prefix_digest()}

def cohort(n=COHORT,first=FIRST,last=None):
    """First n final regular/Cup-group 2026-27 games on or after `first` that have fixtures, box, team rows, on-court seconds and clean segments."""
    fx=pd.read_csv(ROOT/'data/master_fixtures.csv',dtype={'game_id':str});fx=fx[(fx.season=='2026-27')&fx.competition.isin(ELIGIBLE)&fx.status.eq('final')&(fx.date_et>=first)]
    if last:fx=fx[fx.date_et<=last]
    pg=pd.read_csv(DERIVED/'player_games.csv',dtype={'game_id':str},usecols=['game_id']);tg=pd.read_csv(DERIVED/'team_games.csv',dtype={'game_id':str},usecols=['game_id'])
    on=pd.read_parquet(DERIVED/'rotations/on_court.parquet',columns=['game_id']);seg=pd.read_parquet(DERIVED/'segments.parquet',columns=['game_id','game_ok'])
    ok=seg.groupby('game_id').game_ok.all();have=set(pg.game_id)&set(tg.game_id)&set(on.game_id.astype(str))&set(ok[ok].index.astype(str))
    ready=fx[fx.game_id.isin(have)].sort_values(['date_et','game_id'])
    return ready.head(n)[['game_id','date_et']].to_dict('records'),int(len(ready))

def git(*args):return subprocess.run(['git',*args],cwd=ROOT,capture_output=True,text=True,check=True).stdout.strip()

def open_checks(rehearsal=False):
    """Every refusal, as strings; an empty list means confirmation may open."""
    problems=[]
    if rehearsal:return problems
    if not FREEZE.exists():return ['no freeze manifest']
    frozen=read(FREEZE)
    if frozen['manifest']!=manifest():problems.append('hashed recipe, fits, harness or production models changed since the freeze')
    log=git('log','--format=%H','-1','--',str(FREEZE.relative_to(ROOT)))
    if not log:problems.append('freeze manifest is not committed')
    else:
        pushed=subprocess.run(['git','merge-base','--is-ancestor',log,'origin/main'],cwd=ROOT).returncode==0
        if not pushed:problems.append('freeze commit is not on origin/main')
    if git('status','--porcelain','--',*CODE):problems.append('uncommitted changes in hashed code')
    chosen,ready=cohort()
    if ready<COHORT:problems.append(f'only {ready} eligible final games (need {COHORT})')
    return problems

def freeze():
    if FREEZE.exists():raise FileExistsError(FREEZE)
    if git('status','--porcelain','--',*CODE):raise ContractError('commit hashed code before freezing')
    create_json(FREEZE,{'kind':'C11 E2 confirmation freeze','cutoff':CUTOFF,'first_confirmation_date':FIRST,'cohort_rule':f'first {COHORT} final regular/Cup-group 2026-27 games dated {FIRST} or later, ET date/game ID order',
        'worlds_per_arm':WORLDS,'family':FAMILY,'parent_commit':git('rev-parse','HEAD'),'manifest':manifest(),'seed_key':'c11-e2-v1','production_changed':False})

# ---------------------------------------------------------------------------------------------------- running
STATE={}

def init_worker(first,last,rows_path,guard):
    single.init_production(first,last,rows_path,WORK/'refit_20261122',CUTOFF,guard=guard,worlds=WORLDS)

def job(gid,folder):
    return single.replay_game(gid,folder)

def run(rehearsal,jobs,games=None):
    namespace=WORK/('confirmation_rehearsal' if rehearsal else 'confirmation');problems=open_checks(rehearsal)
    if problems:raise ContractError('confirmation may not open: '+'; '.join(problems))
    chosen,_=cohort(games or 3,first='2026-11-10',last='2026-11-12') if rehearsal else cohort(COHORT,first=FIRST)
    ids=[c['game_id'] for c in chosen];first,last=chosen[0]['date_et'],chosen[-1]['date_et']
    if not rehearsal and len(ids)!=COHORT:raise ContractError('cohort size')
    namespace.mkdir(parents=True,exist_ok=True);plan=namespace/'plan.json';expected={'game_ids':ids,'first':first,'last':last,'manifest':manifest(),'rehearsal':rehearsal}
    if plan.exists():
        if read(plan)!=expected:raise ContractError('confirmation plan/sources changed since it opened')
    else:create_json(plan,expected)
    rows_path=namespace/f'rows_{last}.parquet'
    if not rows_path.exists():
        rows=rows_module.build(last);edge=min(CUTOFF,last);prefix=rows[rows.date_et.le(edge)];frozen=pd.read_parquet(WORK/'rows_20261122.parquet');frozen=frozen[frozen.date_et.le(edge)]
        if not prefix.reset_index(drop=True).equals(frozen.reset_index(drop=True)):raise ContractError('rows through the refit cutoff changed since the freeze')
        rows[rows.date_et.ge(first)].to_parquet(rows_path,index=False)
    pending=[g for g in ids if not (namespace/'games'/g/'receipt.json').exists()]
    if any((namespace/'games'/g).exists() for g in pending):raise ContractError('partial confirmation game requires inspection')
    start=time.monotonic();done=len(ids)-len(pending)
    with ProcessPoolExecutor(max_workers=jobs,initializer=init_worker,initargs=(first,last,str(rows_path),not rehearsal)) as pool:
        for f in as_completed([pool.submit(job,g,str(namespace/'games'/g)) for g in pending]):
            r=f.result();done+=1;print('C11 E2 confirmation' if not rehearsal else 'rehearsal',done,'/',len(ids),round(time.monotonic()-start,1),'s',flush=True)

# ---------------------------------------------------------------------------------------------------- the reading
def tables(namespace):
    plan=read(namespace/'plan.json');s=[];j=[]
    for g in plan['game_ids']:
        f=namespace/'games'/g;r=read(f/'receipt.json')
        if any(sha256_file(f/n)!=h for n,h in r['hashes'].items()):raise ContractError('completed confirmation game changed')
        s.append(pd.read_parquet(f/'scores.parquet'));j.append(pd.read_parquet(f/'joint.parquet'))
    s=pd.concat(s,ignore_index=True);s['key']=s.entity+'/'+s.stat;return s,pd.concat(j,ignore_index=True)

def reading(namespace,official=False):
    if official and read(namespace/'plan.json')['manifest']!=manifest():raise ContractError('hashed recipe, fits, harness or models changed between running and reading')
    s,j=tables(namespace);games=int(s.game_id.nunique());out={'games':games,'family':FAMILY,'comparisons':{}}
    def bound(z):return max(z['familywise_game'][1],z['familywise_week'][1])
    for ref in ('native','bridge'):
        res={'changes':{},'critical':{},'coverage80':{},'joint':{}}
        for k in KEYS:
            q=s[s.key.eq(k)];b,c=q[q.model.eq(ref)],q[q.model.eq('C')];z=interval(metrics.paired_frame(b,c),FAMILY);z['relative']=z['change']/float(b.crps.mean());z['upper']=bound(z)
            z['halves']={h:float(c[h].mean()-b[h].mean()) for h in ('crps_half1','crps_half2')};z['base_crps']=float(b.crps.mean());z['candidate_crps']=float(c.crps.mean());res['changes'][k]=z
        for k in ('player/pts','player/fg3m','player/min'):
            q=s[s.key.eq(k)&s.role.eq('star')];b,c=q[q.model.eq(ref)],q[q.model.eq('C')];z=interval(metrics.paired_frame(b,c),FAMILY);z['relative']=z['change']/float(b.crps.mean());z['relative_upper']=bound(z)/float(b.crps.mean());z['rows']=len(b);z['games']=int(b.game_id.nunique());res['critical'][k]=z
        for k in ('player/min','player/pts','team/points','game/total','game/margin'):
            q=s[s.key.eq(k)];z=coverage(q[q.model.eq(ref)],q[q.model.eq('C')]);res['coverage80'][k]={'change':float(z['change']),'upper':float(max(z['familywise_game'][1],z['familywise_week'][1]))}
        for k in ('win_brier','energy'):
            a=j[j.model.eq('C')].set_index('game_id').sort_index();b=j[j.model.eq(ref)].set_index('game_id').sort_index();d=(a[k]-b[k]);frame=pd.DataFrame({'game_id':d.index,'date_et':a.date_et.to_numpy(),'change':d.to_numpy()})
            z=interval(frame,FAMILY);res['joint'][k]={'mean_change':float(d.mean()),'upper':bound(z)}
        out['comparisons'][ref]=res
    n,b=out['comparisons']['native'],out['comparisons']['bridge'];checks={}
    for ref,r in (('native',n),('bridge',b)):
        c=r['changes'];checks[f'{ref}/player_points']=c['player/pts']['relative']<=-0.01 and c['player/pts']['upper']<0
        checks[f'{ref}/halves']=all(v<0 for v in c['player/pts']['halves'].values())
    checks['native/minutes']=n['changes']['player/min']['relative']<=-0.03 and n['changes']['player/min']['upper']<0
    for k,limit in LIMITS.items():checks[f'native/harm/{k}']=n['changes'][k]['upper']<=limit
    checks['native/harm/win_brier']=n['joint']['win_brier']['upper']<=0.01;checks['native/harm/energy']=n['joint']['energy']['upper']<=0.15
    cr=n['critical'];checks['native/critical_support']=all(v['rows']>=200 and v['games']>=30 for v in cr.values())
    for k,v in cr.items():checks[f'native/critical/{k}']=v['relative_upper']<=0.02
    checks['native/coverage80']=all(v['upper']<=0.03 for v in n['coverage80'].values());checks['support/games']=games>=COHORT
    out['checks']={k:bool(v) for k,v in checks.items()};out['passed']=bool(all(checks.values()));return out

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('stage',choices=['freeze','open-check','run','summarise']);ap.add_argument('--rehearsal',action='store_true');ap.add_argument('--jobs',type=int,default=10);ap.add_argument('--games',type=int)
    a=ap.parse_args()
    if not 1<=a.jobs<=10:raise ContractError('worker budget')
    if a.stage=='freeze':freeze();print('freeze manifest written; commit and push it before opening')
    elif a.stage=='open-check':p=open_checks(a.rehearsal);print(json.dumps({'may_open':not p,'problems':p},indent=1))
    elif a.stage=='run':run(a.rehearsal,a.jobs,a.games)
    else:
        namespace=WORK/('confirmation_rehearsal' if a.rehearsal else 'confirmation')
        if a.rehearsal:print(json.dumps(reading(namespace)['checks'],indent=1))
        else:
            if READING.exists():raise FileExistsError(READING)
            out=reading(namespace,official=True);create_json(READING,out);print(json.dumps({'passed':out['passed'],'checks':out['checks']},indent=1))
