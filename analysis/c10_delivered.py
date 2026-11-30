"""Independent returned laws, gate decisions and bounded-stop accounting."""
from __future__ import annotations
import sys
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from analysis import c10_data as data,c09_delivered as prior
from analysis.c09_joint_audit import audit as joint_audit
from analysis.c01_workbench import read,create_json
from analysis.c01_core import ContractError
from analysis.c01_metrics import paired_frame
from analysis.c04_compare import interval
from analysis.c10_coverage import coverage

def factor_diagnostics():
    """Log-probability identity on common rows; descriptive, never a new gate."""
    from analysis.c03_choices import decode
    a=data.load('panel');y=a['y'];n=len(y);action=y<40;ey=np.where(action,0,y-39);summaries={};parts={};maximum=0.
    with np.load(data.WORK/'probabilities.npz',allow_pickle=False) as z:
        for arm in ['native','profile','A','B','C']:
            if arm=='native':chosen=z['native_runtime_chosen_probability'];event=z['native_event_probability'];who=z['native_actor_probability']
            else:
                p=z[arm];chosen=p[np.arange(n),y];event,who,_=decode(p)
            joint=-np.log(chosen);ep=-np.log(event[np.arange(n),ey]);wp=np.zeros(n);wp[action]=-np.log(who[action][np.arange(action.sum()),y[action]//8]);ap=np.where(action,joint-ep-wp,0.);error=float(abs(joint-ep-wp-ap).max());maximum=max(maximum,error)
            if error>1e-10 or ap.min() < -1e-10:raise ContractError('joint/conditional choice score identity differs')
            parts[arm]={'event':ep,'actor':wp,'action':ap};summaries[arm]={'joint_nats_per_choice':float(joint.mean()),'contributions_nats_per_choice':{k:float(v.mean()) for k,v in parts[arm].items()},'conditional_actor_nats_per_action':float(wp[action].mean()),'conditional_action_nats_per_action':float(ap[action].mean()),'event_calibration':{str(k):{'observed_frequency':float((ey==k).mean()),'predicted_probability':float(event[:,k].mean()),'probability_bias':float(event[:,k].mean()-(ey==k).mean())} for k in range(4)}}
    changes={}
    for arm in 'ABC':
        changes[arm]={k:interval(pd.DataFrame({'game_id':a['game_id'],'date_et':a['date_et'],'change':parts[arm][k]-parts['native'][k]}),8) for k in ('event','actor','action')}
    return {'scope':'Observed-context log-score factorization, lower is better; no causal attribution, no new gate or fresh confirmation','choices':n,'observed_actions':int(action.sum()),'max_identity_error':maximum,'models':summaries,'native_changes':changes}

def game_decisions(stage,ids):
    report=read(data.WORK/f'{stage}.json');rows=pd.concat([pd.read_parquet(data.WORK/'games'/g/'scores.parquet') for g in ids]);joints=pd.concat([pd.read_parquet(data.WORK/'games'/g/'joint.parquet') for g in ids]);full=stage=='final';limits=read(data.CONTRACT)['game_gate']['harm'];out={}
    for arm in report['arms']:
        checks={};candidate=rows[rows.model.eq(arm)]
        for reference in ('native','control'):
            control=rows[rows.model.eq(reference)];cov=[]
            for (ent,stat),q in candidate.groupby(['entity','stat']):
                r=control[control.entity.eq(ent)&control.stat.eq(stat)];key=ent+'/'+stat;ci=interval(paired_frame(r,q),8);effect=max(ci['familywise_game'][1],ci['familywise_week'][1]) if full else ci['change']
                if key in ('player/pts','team/points'):
                    checks[reference+'/'+key+'/benefit']=ci['change']/r.crps.mean()<=(-.01 if full else -.005) and (not full or effect<0);checks[reference+'/'+key+'/halves']=all(q[k].mean()<r[k].mean() for k in ('crps_half1','crps_half2'))
                elif key in limits:checks[reference+'/'+key+'/harm']=effect<=limits[key]
                if ent=='player' and stat in ('pts','fg3m'):
                    cr=r[r.role.eq('star')];cq=q[q.role.eq('star')];crit=interval(paired_frame(cr,cq),8);upper=max(crit['familywise_game'][1],crit['familywise_week'][1]);checks[reference+'/critical/'+stat]=(crit['games']>=30 and len(cr)>=200 and upper/cr.crps.mean()<=.02) if full else crit['change']/cr.crps.mean()<=.02
                if key in ('player/min','player/pts','team/points','game/total','game/margin'):
                    ci=coverage(r,q);cov.append((max(ci['familywise_game'][1],ci['familywise_week'][1]) if full else ci['change'])<=.03)
            checks[reference+'/coverage80']=all(cov)
            a=joints[joints.model.eq(arm)].set_index('game_id').sort_index();b=joints[joints.model.eq(reference)].set_index('game_id').sort_index()
            for stat in ('win_brier','energy'):
                ci=interval(a[['date_et']].assign(game_id=a.index,change=a[stat]-b[stat]).reset_index(drop=True),8);checks[reference+'/'+stat]=(max(ci['familywise_game'][1],ci['familywise_week'][1]) if full else ci['change'])<=limits[stat]
        checks['support']=not full or len(ids)>=100;checks={k:bool(v) for k,v in checks.items()}
        if checks!=report['eligible'][arm]['checks']:raise ContractError('independent returned-law C10 gate differs')
        out[arm]={'all_checks_match':True,'eligible':all(checks.values()),'failed_checks':[k for k,v in checks.items() if not v]}
    return out

def returned_summaries(ids):
    rows=pd.concat([pd.read_parquet(data.WORK/'games'/g/'scores.parquet') for g in ids],ignore_index=True);out={}
    fields=['crps','absolute_error','bias','covered50','covered80','covered95','width50','width80','width95']
    for arm,q in rows.groupby('model'):
        out[arm]={}
        for (entity,stat),f in q.groupby(['entity','stat']):
            groups={'all':f,**({'critical_usage_ge_025':f[f.role.eq('star')]} if entity=='player' else {})}
            for label,g in groups.items():out[arm][entity+'/'+stat+'/'+label]={'rows':len(g),'games':int(g.game_id.nunique()),**{k:float(g[k].mean()) if len(g) else None for k in fields}}
    return {'scope':'Returned-law diagnostics; two-game wiring does not establish forecast benefit','models':out}

def run():
    p=data.verify();events=read(data.WORK/'events.json');ids=p['game_ids'][:2];stage='component_stop';decisions={}
    if events['shortlist']:
        short=read(data.WORK/'short.json');ids=p['game_ids'][:20];stage='short';decisions=game_decisions(stage,ids)
        if short['shortlist']:ids=p['game_ids'];stage='final';decisions=game_decisions(stage,ids)
    elif (data.WORK/'short.json').exists() or (data.WORK/'final.json').exists():raise ContractError('forbidden C10 expansion')
    with patch.object(prior,'data',data):worlds=prior.world_audit(ids)
    refs={r['game_id']:r for r in p['references']};joint=joint_audit(data.WORK,[refs[g] for g in ids]);fit_seconds=sum(read(data.WORK/'models'/arm/'fit.json')['seconds'] for arm in 'ABC');baseline_upper=max(0.,(data.WORK/'profile.json').stat().st_mtime-(data.WORK/'source_audit.json').stat().st_mtime)
    failed_worlds=sum(read(path).get('new_world_ceiling',0) for path in (data.WORK/'faults').glob('**/attempt.json'))
    result={'decision_stage':stage,'component_shortlist':events['shortlist'],'returned_world_accounting':worlds,'returned_distributions':returned_summaries(ids),'joint_accounting':joint,'independent_game_decisions':decisions,'choice_factor_diagnostics':factor_diagnostics(),'initial_fit_seconds':fit_seconds,'baseline_fit_wall_upper_seconds':baseline_upper,'failed_world_attempt_ceiling':failed_worlds,'no_qualified_joint_forecast_gain':not (stage=='final' and any(v['eligible'] for v in decisions.values())),'production_changed':False};create_json(data.WORK/'decision_audit.json',result);create_json(ROOT/'analysis/experiments/20261130_c10_decision_audit_v1.json',result);print(result,flush=True);return result

if __name__=='__main__':run()
