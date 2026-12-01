"""C11 outcome-exposure ledger and outcome-blind confirmation precision. Reads metadata only; opens no outcomes.

A game is *opened* when a committed receipt scored candidate or control outcomes for it (development panels, folds,
the 23 Nov 2026 final evaluations). Appearing in a production slate/delivery receipt does not open a game.
"""
from __future__ import annotations
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from basketball_common import read_json,write_json
EXP=ROOT/'analysis/experiments'
OUT=EXP/'20261201_c11_exposure_v1.json'
FIRST_UNOPENED_DATE='2026-11-23'   # first ET date after the last game opened by the 23 Nov final evaluations
ELIGIBLE={'regular','group'}        # regular-season and Cup group games; Cup knockouts/finals are different games

def digest(ids):return hashlib.sha256('\n'.join(sorted(map(str,ids))).encode()).hexdigest()

def paired_sd(lo,hi,games):
    """Per-game paired SD recovered from a committed 95% game-bootstrap interval (planning input only)."""
    return (hi-lo)/(2*1.96)*np.sqrt(games)

def required_games(sd,effect,z_alpha,z_power):
    return int(np.ceil(((z_alpha+z_power)*sd/effect)**2))

def power(sd,effect,games,z_alpha):
    """Chance the familywise lower bound excludes zero when the true gain equals `effect` (normal approximation)."""
    from math import erf,sqrt
    return 0.5*(1+erf((effect/(sd/sqrt(games))-z_alpha)/sqrt(2)))

def build(out=OUT):
    if out.exists():raise FileExistsError(out)
    panels=read_json(EXP/'20261124_c2_ready_panels_v1.json');dev=set(map(str,panels['development_F4']));pool=set(map(str,panels['all_eligible_F4']))
    earlier={f:set(map(str,v)) for f,v in panels['earlier_fixed200'].items()}
    finals={}
    for name in ('rule3_final_20261123_v1','independent_rotation_final_20261123_v1','a2_clock_final_20261123_v1'):
        finals[name]=set(map(str,read_json(EXP/f'{name}.json')['game_ids']))
    opened_2627=set().union(*finals.values())
    fx=pd.read_csv(ROOT/'data/master_fixtures.csv',dtype={'game_id':str});cur=fx[(fx.season=='2026-27')&fx.competition.isin(ELIGIBLE)]
    first_ids=set(cur[(cur.date_et<FIRST_UNOPENED_DATE)&cur.status.eq('final')].game_id)
    if not opened_2627<=set(cur.game_id) or opened_2627-first_ids:raise RuntimeError('opened 2026-27 IDs outside the pre-boundary finals')
    window=cur[cur.date_et>=FIRST_UNOPENED_DATE].sort_values(['date_et','game_id'])
    final=window[window.status.eq('final')]
    by_day=window.groupby('date_et').size().cumsum()
    reach={str(n):(None if by_day.max()<n else str(by_day[by_day>=n].index[0])) for n in (100,150,200,250)}
    hist=[]
    for year in range(2023,2027):
        w=pd.read_parquet(ROOT/f'data/derived/history/{year}/windows.parquet',columns=['game_id','date_et','season_type']).drop_duplicates('game_id');hist.append(w)
    hist=pd.concat(hist);hist['game_id']=hist.game_id.astype(str)
    post=hist[(hist.season_type!=2)&(hist.date_et>'2026-04-12')]
    # outcome-blind precision: team- and player-points paired spread from C07's committed interval, not any C11 candidate
    c07=read_json(EXP/'20261126_c07_final_v1.json')['comparisons']['B']['native'];games=c07['changes']['team/points']['games']
    t=c07['changes']['team/points'];p=c07['changes']['player/pts']
    sd_team=paired_sd(*t['ci95_game'],games);sd_player=paired_sd(*p['ci95_game'],games)
    base_team=6.4149;base_player=3.1614;z_alpha=2.8;z80=0.8416;need={}
    for label,sd,base in (('team_points',sd_team,base_team),('player_points',sd_player,base_player)):
        need[label]={'paired_sd_per_game':float(sd),'baseline_crps':base,
            'games_for_80pct_power':{f'{g}%':required_games(sd,base*g/100,z_alpha,z80) for g in (1.0,1.5,2.0,3.0)},
            'standard_error_at':{str(n):float(sd/np.sqrt(n)) for n in (60,100,150,200)},
            'power_at_150_games':{f'{g}%':round(power(sd,base*g/100,150,z_alpha),3) for g in (1.0,1.5,2.0,3.0)},
            'power_at_200_games':{f'{g}%':round(power(sd,base*g/100,200,z_alpha),3) for g in (1.0,1.5,2.0,3.0)}}
    result={'kind':'C11 exposure ledger and outcome-blind confirmation precision; metadata only, no outcome opened',
        'opened_rule':'Opened = candidate/control outcomes scored in a committed receipt. Production slate/delivery listings do not open a game.',
        'populations':{
            'development_B1':{'games':len(dev),'dates':'2026-01-01..2026-04-12','sha256':digest(dev),'role':'development only'},
            'regular_2026_F4_pool':{'games':len(pool),'sha256':digest(pool),'role':'all opened; includes the old reserved/independent panels used by C4/A2 confirmations'},
            'earlier_folds':{f:{'games':len(v),'sha256':digest(v)} for f,v in earlier.items()},
            'opened_2026_27':{'games':len(opened_2627),'dates':'2026-10-20..2026-11-22','sha256':digest(opened_2627),
                'receipts':sorted(finals)},
            'training_history_through_2025_12_31':int(hist[(hist.season_type==2)&(hist.date_et<='2025-12-31')].shape[0]),
            'playoffs_play_in_2026_unopened':{'games':int(len(post)),'dates':f'{post.date_et.min()}..{post.date_et.max()}','role':'different population; secondary diagnostic only, never the primary confirmation'}},
        'unopened_primary_cohort':{'rule':f'2026-27 regular-season and Cup-group games with ET date >= {FIRST_UNOPENED_DATE}, final, in ET date/game ID order',
            'finals_in_fixtures_now':int(len(final)),'finals_through':str(final.date_et.max()) if len(final) else None,
            'fixtures_stale_after':'2026-11-25 collection; later played games must be fetched (ESPN authorised) before opening',
            'eligible_games_scheduled_by_day_cumulative':{k:int(v) for k,v in by_day.items()},'first_date_cumulative_reaches':reach},
        'precision':{'source':'C07 final team-selection candidate vs native, 159 games, committed 95% game interval; planning input only',
            'familywise_z':z_alpha,'power':0.8,**need},
        'conclusion':{'confirmation_cohort_minimum':150,
            'reason':'See power_at_150_games: 150 games establish a true 2% gain reliably but a true 1% gain only about half the time (team) or a third (player); 100 games cannot establish 1% with familywise bounds. 200 games are preferred if the compute reserve allows.',
            'open_rule':'Open only when at least 150 eligible games are final after the recipe, fits and hashes are frozen; one reading, no tuning against it.'},
        'production_changed':False,'protected_or_reserved_outcomes_opened':False}
    write_json(out,result,pretty=True);return result

if __name__=='__main__':
    r=build(Path(sys.argv[1]) if len(sys.argv)>1 else OUT);print(json.dumps({k:r[k] for k in ('populations','unopened_primary_cohort','precision','conclusion')},indent=1,default=str)[:4000])
