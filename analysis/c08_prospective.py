"""Exclusive source-only prospective roster capture. Never reads game outcomes."""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
import gzip
import json
from pathlib import Path
import sys
from zoneinfo import ZoneInfo
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from analysis.c01_core import ContractError
from analysis.c01_workbench import read,create_json
from basketball_common import NBA_TEAM_IDS,sha256_file
from scripts.fetch_espn import Client,SITE

CONTRACT=ROOT/'analysis/c08_prospective_contract_v2.json'
WORK=ROOT/'data/raw/espn/c08_prospective_v2'

def now():return datetime.now(timezone.utc)
def instant(value):
    if not isinstance(value,str):raise ContractError('missing source time')
    stamp=datetime.fromisoformat(value.replace('Z','+00:00'))
    if stamp.tzinfo is None:raise ContractError('unknown source timezone')
    return stamp.astimezone(timezone.utc)

def roster_keys(document,expected):
    if str(document.get('team',{}).get('id'))!=expected:raise ContractError('source roster team mismatch')
    athletes=document.get('athletes')
    if not isinstance(athletes,list) or len(athletes)<5:raise ContractError('source roster lacks five players')
    keys=[str(p.get('id','')) for p in athletes]
    if any(not k.isdigit() for k in keys) or len(set(keys))!=len(keys):raise ContractError('source roster identity fault')
    return sorted(keys)

def registrations(board,rosters,sealed,day):
    """Only inspect identifiers, schedule/competition metadata; no scores/box/status/results."""
    out=[];rejected=[]
    for event in board.get('events',[]):
        gid=str(event.get('id',''));comps=event.get('competitions') or []
        if len(comps)!=1:rejected.append({'game_id':gid,'reason':'competition_missing'});continue
        comp=comps[0]
        try:
            tip=instant(event.get('date'))
            if comp.get('timeValid') is not True:raise ContractError('unknown_tip')
            if tip.astimezone(ZoneInfo('America/New_York')).date().isoformat()!=day:raise ContractError('different_ET_day')
            if sealed>=tip:raise ContractError('late_source')
            if event.get('season',{}).get('type')!=2:raise ContractError('not_regular_season')
            teams={c.get('homeAway'):str(c.get('team',{}).get('id','')) for c in comp.get('competitors',[])}
            if set(teams)!=set(('home','away')) or len(set(teams.values()))!=2 or not set(teams.values())<=NBA_TEAM_IDS:raise ContractError('invalid_teams')
            if not gid.isdigit() or str(comp.get('id'))!=gid:raise ContractError('invalid_game_ID')
            roster={t:roster_keys(rosters[t],t) for t in teams.values()}
            if set(roster[teams['home']])&set(roster[teams['away']]):raise ContractError('cross_team_duplicate_player')
            out.append({'game_id':gid,'date_et':day,'tip_utc':tip.isoformat(),**teams,'roster':roster,
                        'source_observed_by':sealed.isoformat(),'population':'source-only observed membership; not forecast/official eligibility'})
        except (ContractError,KeyError,ValueError) as exc:rejected.append({'game_id':gid,'reason':str(exc)})
    if len({r['game_id'] for r in out})!=len(out):raise ContractError('duplicate source game')
    return sorted(out,key=lambda r:(r['tip_utc'],r['game_id'])),rejected

def collect(day):
    today=now().astimezone(ZoneInfo('America/New_York')).date().isoformat()
    if day!=today or not '2026-11-30'<=day<='2027-03-31':raise ContractError('capture requires today within frozen period')
    if WORK.exists() and len(list(WORK.iterdir()))>=150:raise ContractError('prospective collection budget exhausted')
    prior={r['game_id'] for p in WORK.glob('*/manifest.json') for r in read(p)['registered']}
    if len(prior)>=300:raise ContractError('prospective game budget exhausted')
    # A new invocation always has a fresh namespace; partial captures stay inspectable.
    started=now();folder=WORK/started.strftime('%Y%m%dT%H%M%S%fZ');folder.mkdir(parents=True,exist_ok=False)
    client=Client(delay=1.,retries=1,timeout=20);requests=[]
    def fetch(name,suffix):
        begin=now();url=f'{SITE}/{suffix}';body=client.get(url);end=now()
        if end<begin:raise ContractError('collection clock moved backwards')
        path=folder/f'{name}.json.gz'
        with path.open('xb') as stream:stream.write(gzip.compress(body,mtime=0))
        record={'file':path.name,'url':url,'retrieval_started':begin.isoformat(),'retrieval_finished':end.isoformat(),
                'sha256':sha256_file(path),'bytes':path.stat().st_size,'original_publication_time':None}
        requests.append(record);create_json(folder/f'{name}.receipt.json',record)
        return json.loads(body)
    try:
        teams=fetch('teams','teams')
        ids={str(t['team']['id']) for t in teams['sports'][0]['leagues'][0]['teams']}
        if ids!=NBA_TEAM_IDS:raise ContractError('canonical NBA team inventory mismatch')
        board=fetch('scoreboard',f'scoreboard?dates={day.replace("-","")}')
        fetch('injuries','injuries')  # Retained, excluded from model features; no invented publication timestamp.
        rosters={}
        for i,tid in enumerate(sorted(ids,key=int),1):
            rosters[tid]=fetch(f'roster_{tid}',f'teams/{tid}/roster');roster_keys(rosters[tid],tid)
            if i%10==0:print(f'C08 source rosters {i}/30',flush=True)
        sealed=now();eligible,rejected=registrations(board,rosters,sealed,day)
        registered=[]
        for r in eligible:
            if r['game_id'] in prior:rejected.append({'game_id':r['game_id'],'reason':'already_registered'})
            elif len(prior)+len(registered)>=300:rejected.append({'game_id':r['game_id'],'reason':'game_budget'})
            else:registered.append(r)
        manifest={'schema':'c08-prospective-source-v2','provider':'ESPN','contract_sha256':sha256_file(CONTRACT),
                  'started':started.isoformat(),'sealed':sealed.isoformat(),'day_et':day,'requests':requests,
                  'registered':registered,'rejected':rejected,'prior_registered_ids':sorted(prior),'forecast_entries':0,'outcomes_collected':0,
                  'production_changed':False,'report_features_supported':False}
        create_json(folder/'manifest.json',manifest)
        if any(now()>=instant(r['tip_utc']) for r in registered):raise ContractError('source seal crossed tip')
        print({'folder':str(folder.relative_to(ROOT)),'registered_games':len(registered),'requests':client.count},flush=True)
        return folder
    except Exception as exc:
        create_json(folder/'fault.json',{'started':started.isoformat(),'failed':now().isoformat(),'error':repr(exc),
                    'retained_requests':requests,'contract_sha256':sha256_file(CONTRACT)})
        raise

def audit(folder):
    folder=Path(folder).resolve();m=read(folder/'manifest.json')
    if (folder/'fault.json').exists():raise ContractError('incomplete/faulted source capture')
    if m['contract_sha256']!=sha256_file(CONTRACT):raise ContractError('prospective contract changed')
    start,sealed=instant(m['started']),instant(m['sealed'])
    expected={'teams.json.gz','scoreboard.json.gz','injuries.json.gz'}|{f'roster_{t}.json.gz' for t in NBA_TEAM_IDS}
    if len(m['requests'])!=33 or {r['file'] for r in m['requests']}!=expected:raise ContractError('incomplete source request set')
    docs={}
    for r in m['requests']:
        path=folder/r['file']
        if path.parent!=folder or sha256_file(path)!=r['sha256'] or path.stat().st_size!=r['bytes']:raise ContractError('prospective source bytes changed')
        if not start<=instant(r['retrieval_started'])<=instant(r['retrieval_finished'])<=sealed:raise ContractError('prospective request timing fault')
        with gzip.open(path,'rt') as stream:docs[path.name[:-8]]=json.load(stream)
    eligible,rejected=registrations(docs['scoreboard'],{t:docs[f'roster_{t}'] for t in NBA_TEAM_IDS},sealed,m['day_et'])
    reg=[];prior=set(m['prior_registered_ids'])
    for r in eligible:
        if r['game_id'] in prior:rejected.append({'game_id':r['game_id'],'reason':'already_registered'})
        elif len(prior)+len(reg)>=300:rejected.append({'game_id':r['game_id'],'reason':'game_budget'})
        else:reg.append(r)
    if reg!=m['registered'] or rejected!=m['rejected']:raise ContractError('prospective roster/game mapping changed')
    return {'source_snapshot':str(folder.relative_to(ROOT)),'raw_responses_rehashed':len(m['requests']),
            'registered_games':len(reg),'registered_player_games':sum(len(p) for r in reg for p in r['roster'].values()),
            'every_registration_before_tip':all(sealed<instant(r['tip_utc']) for r in reg),'rejected_games':len(rejected),
            'certified_forecasts':0,'outcomes':0,'source_only':True,'manifest_sha256':sha256_file(folder/'manifest.json')}

if __name__=='__main__':
    ap=argparse.ArgumentParser();sub=ap.add_subparsers(dest='stage',required=True)
    c=sub.add_parser('collect');c.add_argument('--day',required=True)
    a=sub.add_parser('audit');a.add_argument('--folder',type=Path,required=True)
    args=ap.parse_args();print(audit(collect(args.day)) if args.stage=='collect' else audit(args.folder))
