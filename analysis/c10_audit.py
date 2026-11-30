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

def inventory():
    summaries={}
    for name in ('final','panel'):
        a=data.load(name);summaries[name]={'events':len(a['y']),'actorless_events':int((a['y']>=40).sum()),'missing_context':{k:int(np.isnan(a['context'][:,i]).sum()) for i,k in enumerate(data.CONTEXT)},'missing_player_values':{k:int(np.isnan(a['players'][:,:,i]).sum()) for i,k in enumerate(data.PLAYER)},'player_value_denominator':len(a['y'])*5}
    result={'data_sha256':sha256_file(data.WORK/'data.json'),'input_support':summaries,'support_or_recipes_changed':False,'production_changed':False};create_json(data.WORK/'input_support.json',result);create_json(ROOT/'analysis/experiments/20261130_c10_input_support_v1.json',result);print(result,flush=True);return result

def convergence(meta):
    contract=read(data.CONTRACT);family=meta['family'];evidence={}
    if family=='B':
        limit=contract['recipes']['B']['gradient_acceptance']
        for name in ('selection','final'):evidence[name]={'gradient_inf':meta['heads'][name]['gradient_inf'],'within_frozen_limit':meta['heads'][name]['gradient_inf']<=limit}
        passed=all(v['within_frozen_limit'] for v in evidence.values())
    else:
        heads=meta['heads'] if family=='A' else {'shared':meta['heads']}
        for name,head in heads.items():
            selection=head['selection'];curve=next(iter(selection['curves']['valid_1'].values()));best=selection['rounds'];evidence[name]={'evaluated_rounds':len(curve),'selected_round':best,'selected_minimum_matches':best==int(np.argmin(curve))+1,'stopped_before_cap':len(curve)<contract['tree']['max_rounds']}
        passed=all(v['selected_minimum_matches'] and v['stopped_before_cap'] for v in evidence.values())
    if bool(passed)!=meta['converged']:raise ContractError('reported convergence differs from learning evidence')
    return bool(passed),evidence

def scores():
    a=data.load('panel');report=read(data.WORK/'events.json');rows=pd.read_parquet(data.WORK/'events.parquet');gate=read(data.CONTRACT)['component_gate'];y=a['y'];n=len(y);action=y<40;event_y=np.where(action,0,y-39);usage=a['players'][:,:,data.PLAYER.index('usage')];star=usage>=.25;known=np.isfinite(usage).all(1);support=known&action;truth=np.zeros(n);truth[action]=star[action][np.arange(action.sum()),y[action]//8];values={}
    if any(sha256_file(data.WORK/p)!=h for p,h in report['hashes'].items()):raise ContractError('C10 score artifacts changed')
    from analysis.c03_choices import check
    from analysis.c04_compare import interval
    with np.load(data.WORK/'probabilities.npz',allow_pickle=False) as z:
        for arm in ['native','profile','A','B','C']:
            if arm=='native':
                chosen=z['native_runtime_chosen_probability'];event=z['native_event_probability'];who=z['native_actor_probability']
                if not np.allclose(event.sum(1),1,atol=1e-9) or not np.allclose(who[action].sum(1),1,atol=1e-9):raise ContractError('native law marginal invalid')
            else:
                p=check(z[arm]);chosen=p[np.arange(n),y];event=np.column_stack([p[:,:40].sum(1),p[:,40:]]);mass=p[:,:40].reshape(n,5,8).sum(2);who=mass/mass.sum(1,keepdims=True)
            loss=-np.log(chosen);eb=np.sum(event**2,axis=1)-2*event[np.arange(n),event_y]+1;sp=np.sum(np.where(star,who,0),axis=1);cb=(sp[support]-truth[support])**2;gap=sp[support]-truth[support];saved=rows[rows.model.eq(arm)]
            if not np.array_equal(saved.seg_id,a['seg_id']) or not np.allclose(saved.loss,loss,rtol=0,atol=1e-12) or not np.allclose(saved.event_brier,eb,rtol=0,atol=1e-12) or not np.allclose(saved.critical_brier.to_numpy()[support],cb,rtol=0,atol=1e-12) or not np.allclose(saved.critical_bias.to_numpy()[support],gap,rtol=0,atol=1e-12):raise ContractError('independent C10 component scores differ')
            if arm!='native' and not np.allclose(saved.joint_brier,np.square(p-np.eye(43)[y]).sum(1),rtol=0,atol=1e-12):raise ContractError('independent joint Brier differs')
            if arm=='native' and not np.allclose(saved.original_phase_loss,-np.log(z['native_original_chosen_probability']),rtol=0,atol=1e-12):raise ContractError('native original phase score differs')
            values[arm]={'loss':loss,'event_brier':float(eb.mean()),'critical_brier':float(cb.mean()),'critical_bias':float(gap.mean())}
    decisions={};training={};contexts={'close':abs(a['context'][:,data.CONTEXT.index('margin')])<=5,'no_high_usage':known&~star.any(1)};native=values['native']
    for arm in 'ABC':
        q=values[arm];checks={};changes={}
        for ref in ('native','profile'):
            pair=pd.DataFrame({'game_id':a['game_id'],'date_et':a['date_et'],'change':q['loss']-values[ref]['loss']});ci=interval(pair,gate['contrasts']);changes[ref]=ci;checks[ref+'/benefit']=ci['change']<=-gate['nll_gain'];checks[ref+'/support']=max(ci['familywise_game'][1],ci['familywise_week'][1])<0
        checks.update(event_brier=q['event_brier']-native['event_brier']<=gate['event_brier_harm'],critical_brier=q['critical_brier']-native['critical_brier']<=gate['critical_brier_harm'],critical_calibration=abs(q['critical_bias'])<=gate['critical_abs_gap'])
        for label,mask in contexts.items():checks[label]=bool(mask.any()) and np.mean((q['loss']-native['loss'])[mask])<=gate['context_nll_harm']
        checks['training_convergence'],training[arm]=convergence(read(data.WORK/'models'/arm/'fit.json'));checks['population']=len(np.unique(a['game_id']))>=gate['games'];checks={k:bool(v) for k,v in checks.items()}
        if checks!=report['eligible'][arm]['checks']:raise ContractError('independent C10 gate differs')
        decisions[arm]={'all_checks_match':True,'eligible':all(checks.values()),'failed_checks':[k for k,v in checks.items() if not v],'native_change':changes['native']}
    architecture={}
    for arm in 'BC':
        ci=interval(pd.DataFrame({'game_id':a['game_id'],'date_et':a['date_et'],'change':values[arm]['loss']-values['A']['loss']}),8);saved=report['architecture'][arm+'/A']
        if any(not np.allclose(ci[k],saved[k],atol=1e-12,rtol=0) for k in ('change','familywise_game','familywise_week')):raise ContractError('independent architecture contrast differs')
        architecture[arm+'/A']=ci
    expected=sorted([arm for arm in 'ABC' if decisions[arm]['eligible']],key=lambda arm:values[arm]['loss'].mean())[:2]
    if expected!=report['shortlist']:raise ContractError('C10 frozen shortlist differs')
    result={'games':len(np.unique(a['game_id'])),'events':n,'all_component_scores_and_decisions_match':True,'critical_supported_actions':int(support.sum()),'training_evidence_independently_checked':training,'decisions':decisions,'architecture':architecture,'shortlist':expected,'production_changed':False};create_json(data.WORK/'score_audit.json',result);create_json(ROOT/'analysis/experiments/20261130_c10_score_audit_v1.json',result);print(result,flush=True);return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['source','scores','inventory']);a=p.parse_args();{'source':source,'scores':scores,'inventory':inventory}[a.stage]()
