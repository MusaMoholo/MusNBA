"""Returned-law player AND team gates; all eight planned contrasts retained."""
import numpy as np
import pandas as pd
from analysis import c10_data as data,c01_metrics as metrics
from analysis.c04_compare import interval
from analysis.c10_coverage import coverage
from analysis.c01_workbench import read

def summarise(ids,arms):
    rows=pd.concat([pd.read_parquet(data.WORK/'games'/g/'scores.parquet') for g in ids],ignore_index=True);joint=pd.concat([pd.read_parquet(data.WORK/'games'/g/'joint.parquet') for g in ids],ignore_index=True);full=len(ids)==200;contract=read(data.CONTRACT)['game_gate'];limits=contract['harm'];out={'models':{},'comparisons':{},'eligible':{}}
    fields=['crps','absolute_error','bias','covered50','covered80','covered95','width80','crps_half1','crps_half2']
    for arm,q in rows.groupby('model'):
        out['models'][arm]={f'{e}/{s}':{'rows':len(g),**{k:float(g[k].mean()) for k in fields}} for (e,s),g in q.groupby(['entity','stat'])}
    for arm in arms:
        q=rows[rows.model.eq(arm)];checks={};comparisons={}
        def upper(z):return max(z['familywise_game'][1],z['familywise_week'][1]) if full else z['change']
        for ref in ('native','control'):
            r=rows[rows.model.eq(ref)];changes={};critical={};cov={}
            for (ent,stat),c in q.groupby(['entity','stat']):
                base=r[r.entity.eq(ent)&r.stat.eq(stat)];key=f'{ent}/{stat}';pair=metrics.paired_frame(base,c);z=interval(pair,8);z['equal_game']=metrics.bootstrap_change(pair,False);changes[key]=z
                if key in ('player/pts','team/points'):
                    relative=z['change']/base.crps.mean();checks[ref+'/'+key+'/benefit']=relative<=(-.01 if full else -.005) and (not full or upper(z)<0)
                    checks[ref+'/'+key+'/halves']=all(c[k].mean()<base[k].mean() for k in ('crps_half1','crps_half2'))
                elif key in limits:checks[ref+'/'+key+'/harm']=upper(z)<=limits[key]
                if ent=='player' and stat in ('pts','fg3m'):
                    cr=base[base.role.eq('star')];cc=c[c.role.eq('star')];crit=interval(metrics.paired_frame(cr,cc),8);crit['relative_change']=crit['change']/cr.crps.mean();crit['relative_upper']=max(crit['familywise_game'][1],crit['familywise_week'][1])/cr.crps.mean();crit['rows']=len(cr);critical[stat]=crit
                    checks[ref+'/critical/'+stat]=(crit['games']>=30 and len(cr)>=200 and crit['relative_upper']<=.02) if full else crit['relative_change']<=.02
                if key in ('player/min','player/pts','team/points','game/total','game/margin'):cov[key]=coverage(base,c)
            checks[ref+'/coverage80']=all(upper(v)<=.03 for v in cov.values());a=joint[joint.model.eq(arm)].set_index('game_id').sort_index();b=joint[joint.model.eq(ref)].set_index('game_id').sort_index();jc={k:interval(a[['date_et']].assign(game_id=a.index,change=a[k]-b[k]).reset_index(drop=True),8) for k in ('energy','win_brier')}
            for k,v in jc.items():checks[ref+'/'+k]=upper(v)<=limits[k]
            comparisons[ref]={'changes':changes,'critical':critical,'coverage80':cov,'joint':jc}
        checks['support']=not full or len(ids)>=100;out['comparisons'][arm]=comparisons;out['eligible'][arm]={'eligible':bool(all(checks.values())),'checks':{k:bool(v) for k,v in checks.items()}}
    out['shortlist']=sorted([f for f in arms if out['eligible'][f]['eligible']],key=lambda f:out['models'][f]['player/pts']['crps'])[:2];return out
