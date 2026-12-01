"""C11 E2 production-integration dry run: the engine option on a saved production game, through its availability branches and the publication legality checks.

Reads no outcome. It builds the serving inputs from history through the day before the slate, prepares the saved game's first and last lineup branches exactly as the nightly does,
simulates one 1,000-world chunk per branch with and without the option, and records legality, availability patterns and runtime. Learned minutes are not scored here.
"""
from __future__ import annotations
import argparse,json,pickle,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
from analysis.c01_workbench import create_json
from basketball_common import read_json,sha256_file
from scripts import a1_lineup_branches,engine,lineup_forecast,learned_minutes as lm
WORK=ROOT/'data/derived/experiments/c11_rotation_process_v1'
SPEC={'id':'learned-minutes-v1','artifacts':str((WORK/'refit_20261122').relative_to(ROOT)),'through':'2026-11-22','mode':'learned'}

def chunk(runtime,median,g,seed):
    eng=engine.Engine(runtime['models'],runtime=runtime);eng.m.median=median;seen={'patterns':[0,0]}
    if eng.minute_law is not None:
        inner=eng.minute_law.rewrite
        def counted(game,tables,combo,avail,s):
            for side in (0,1):seen['patterns'][side]=len({tuple(row) for row in avail[:,game.side==side]})
            return inner(game,tables,combo,avail,s)
        eng.minute_law=type('Counted',(),{'rewrite':staticmethod(counted)})()
    started=time.monotonic();result=lineup_forecast.simulate(eng,g,1000,seed);return result['raw'],time.monotonic()-started,seen['patterns']

def run(folder,receipt):
    folder=Path(folder).resolve();plan=read_json(folder/'work-plan.json')
    with (folder/'inputs.pkl').open('rb') as stream:saved=pickle.load(stream)
    game=saved['game'];state=lm.ServingState(game.day);game.law_inputs=state.inputs(game);rows=[]
    for label,batch in (('first branch',plan['batches'][0]),('last branch',plan['batches'][-1])):
        g=a1_lineup_branches.prepare_branch(game,[tuple(a) for a in batch['assignments']]) if batch['assignments'] else game
        native,native_s,_=chunk(saved['runtime'],saved['median'],g,20261201);learned,learned_s,patterns=chunk({**saved['runtime'],'minute_law':SPEC},saved['median'],g,20261201)
        legal={'team_minutes':bool(all(np.allclose(learned['minutes'][:,g.side==s].sum((1,2)),240+25*(learned['final_period']-4),atol=1e-6) for s in (0,1))),
               'unavailable_players_get_no_minutes':bool((learned['minutes'][~learned['available']]==0).all()),
               'player_points_equal_team_points':bool(all(np.array_equal(learned['box_pts'][:,g.side==s].sum(1),learned['team_points'][:,s]) for s in (0,1)))}
        mean=lambda raw,i:float(raw['minutes'][:,i].sum(1).mean())
        order=np.argsort(-native['minutes'].sum(2).mean(0))
        rows.append({'branch':label,'assignments':batch['assignments'],'worlds':1000,'native_seconds':native_s,'learned_seconds':learned_s,'runtime_ratio':learned_s/native_s,'availability_patterns_per_side':patterns,
            'legal':legal,'top_players_mean_minutes':[{'player':str(learned['player_ids'][i]),'native':mean(native,i),'learned':mean(learned,i)} for i in order[:8]],
            'deep_bench_mean_minutes':[{'native_rank':int(r+9),'native':mean(native,i),'learned':mean(learned,i)} for r,i in enumerate(order[8:16])]})
    out={'kind':'C11 E2 production-integration dry run (legality and runtime only; no outcome read)','folder':str(folder.relative_to(ROOT)),'game':str(game.game['game_id']),'day':game.day,'history_through':state.day,
         'option':SPEC,'branches':rows,'worlds_spent':4000,'all_legal':all(all(r['legal'].values()) for r in rows),'sources':{p:sha256_file(ROOT/p) for p in ('scripts/learned_minutes.py','scripts/engine.py','scripts/lineup_forecast.py')},'production_changed':False}
    create_json(receipt,out);return out

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--folder',type=Path,required=True);ap.add_argument('--receipt',type=Path,required=True);a=ap.parse_args()
    if a.receipt.exists():raise FileExistsError(a.receipt)
    print(json.dumps(run(a.folder,a.receipt),indent=1))
