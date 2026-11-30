"""Immutable prospective index and exact-ID truth stream; no production loaders."""
from __future__ import annotations
import argparse,gzip,hashlib,json,sys
from collections import defaultdict
from datetime import datetime,timezone,timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from analysis.c01_core import ContractError
from analysis.c01_workbench import create_json,read
from analysis import c08_prospective as source
from scripts.fetch_espn import Client,SITE
from scripts import plays,pbp
from scripts.box_scores import parse_line
from basketball_common import sha256_file
CONTRACT=ROOT/'analysis/c08_truth_contract_v3.json'
TRUTH=ROOT/'data/raw/espn/c08_prospective_truth_v3'
INITIAL=ROOT/'data/derived/experiments/c08_prospective_registration_v2/registration.json'
INDEX_WORK=ROOT/'data/derived/experiments/c08_prospective_index_v3'


def role(i):return 'training' if i<100 else 'selection' if i<150 else 'evaluation'
def ordered(entries):return sorted(entries,key=lambda g:(g['date_et'],g['tip_utc'],g['game_id']))
def prefix(previous,current):
    if len(current)<len(previous) or any((a['game_id'],a['role'],a['roster'])!=(b['game_id'],b['role'],b['roster']) for a,b in zip(previous,current)):
        raise ContractError('immutable chronological index prefix changed')

def freeze(output,previous=None):
    output=Path(output).resolve()
    if not output.is_relative_to(INDEX_WORK) or output.exists():raise ContractError('new private index namespace required')
    versions=sorted(INDEX_WORK.glob('*/index.json'),key=lambda p:read(p)['sealed_at'])
    if versions and (previous is None or Path(previous).resolve()!=versions[-1].resolve()):raise ContractError('latest immutable index is required as previous')
    records={};hashes={}
    for path in sorted(source.WORK.glob('*/manifest.json')):
        source.audit(path.parent);m=read(path);hashes[str(path.relative_to(ROOT))]=sha256_file(path)
        for g in m['registered']:
            if g['game_id'] in records:raise ContractError('source game registered twice')
            records[g['game_id']]=g
    entries=[dict(g,sequence=i+1,role=role(i)) for i,g in enumerate(ordered(records.values()))]
    if len(entries)>300:raise ContractError('prospective game budget')
    prefix(read(INITIAL)['entries'],entries)
    if previous:prefix(verify(previous)['entries'],entries)
    result={'schema':'c08-cumulative-index-v3','contract_sha256':sha256_file(CONTRACT),
            'source_contract_sha256':sha256_file(source.CONTRACT),'source_manifests':hashes,
            'initial_registration_sha256':sha256_file(INITIAL),'sealed_at':source.now().isoformat(),'entries':entries,
            'previous_index_sha256':sha256_file(previous) if previous else None}
    output.mkdir(parents=True);create_json(output/'index.json',result)
    print({'indexed_games':len(entries),'roles':{r:sum(g['role']==r for g in entries) for r in ('training','selection','evaluation')}})
    return result

def verify(path):
    index=read(path)
    if index['contract_sha256']!=sha256_file(CONTRACT) or index['source_contract_sha256']!=sha256_file(source.CONTRACT):raise ContractError('cohort contract changed')
    records=[]
    for name,h in index['source_manifests'].items():
        if sha256_file(ROOT/name)!=h:raise ContractError('indexed source changed')
        source.audit((ROOT/name).parent)
        records.extend(read(ROOT/name)['registered'])
    if index['initial_registration_sha256']!=sha256_file(INITIAL):raise ContractError('initial source registration changed')
    entries=index['entries']
    if len({g['game_id'] for g in entries})!=len(entries) or entries!=ordered(entries):raise ContractError('cohort index order/identity')
    if any(g['sequence']!=i+1 or g['role']!=role(i) for i,g in enumerate(entries)):raise ContractError('cohort phase changed')
    expected=[dict(g,sequence=i+1,role=role(i)) for i,g in enumerate(ordered(records))]
    if entries!=expected:raise ContractError('index includes keys absent from sealed sources')
    prefix(read(INITIAL)['entries'],entries)
    return index

def requestable(index,gid,clock):
    entries={g['game_id']:g for g in index['entries']}
    if gid not in entries:raise ContractError('unregistered/protected outcome ID')
    g=entries[gid]
    if clock<source.instant(g['tip_utc'])+timedelta(hours=8):raise ContractError('registered game not eligible for final truth yet')
    return g

def parse(summary,registration):
    c=summary['header']['competitions'][0]
    if str(c['id'])!=registration['game_id']:raise ContractError('final source ID differs')
    status=(c.get('status') or {}).get('type') or {}
    if status.get('completed') is not True or status.get('name')!='STATUS_FINAL':raise ContractError('registered source not explicitly final')
    sides={x['homeAway']:str((x.get('team') or {}).get('id',x.get('id',''))) for x in c['competitors']}
    if any(sides.get(s)!=registration[s] for s in ('home','away')):raise ContractError('final source team differs')
    if source.instant(c['date']).astimezone(ZoneInfo('America/New_York')).date().isoformat()!=registration['date_et']:
        raise ContractError('final source ET date differs')
    records=[];keys=set()
    for block in summary['boxscore']['players']:
        tid=str(block['team']['id'])
        if tid not in sides.values():raise ContractError('final box team differs')
        group=block['statistics'][0];names=group.get('keys') or []
        for a in group.get('athletes',[]):
            pid=str(a['athlete']['id']);key=(tid,pid)
            if key in keys or any(p==pid for _,p in keys):raise ContractError('duplicate final source player')
            keys.add(key);stats=a.get('stats') or []
            if stats and len(stats)!=len(names):raise ContractError('final stat mapping differs')
            line=parse_line(names,stats) if stats else {}
            records.append({'id':pid,'team':tid,'name':pid,'pos':(a['athlete'].get('position') or {}).get('abbreviation',''),
                            'starter':a.get('starter') is True,'dnp':a.get('didNotPlay') is True,'box':line,
                            'dnp_source':a.get('didNotPlay')})
    # Replace the legacy missing-stats=>DNP rule before any lineup/seconds inference.
    game=plays.from_summary(summary);game['players']=records
    periods,issues,checks=pbp.parse_game(game)
    totals=defaultdict(lambda:defaultdict(float));teamclock=defaultdict(float)
    for r in periods:
        for k,v in r.items():
            if k in pbp.STATS:totals[r['player_id']][k]+=v
        teamclock[(r['team_id'],r['period'])]+=r['sec']
    observed_periods={p['period'] for p in game['plays']}
    clocks_ok=bool(observed_periods) and max(observed_periods)>=4 and observed_periods==set(range(1,max(observed_periods)+1)) and all(abs(teamclock[(tid,p)]-5*(720 if p<=4 else 300))<=1 for tid in sides.values() for p in observed_periods)
    scores={str((x.get('team') or {}).get('id',x.get('id',''))):float(x['score']) for x in c['competitors'] if x.get('score') is not None}
    team_points_ok=len(scores)==2 and len(set(scores.values()))==2 and all(
        all(r['dnp'] or r['box'].get('pts') is not None for r in records if r['team']==tid) and
        sum((r['box'].get('pts') or 0) for r in records if r['team']==tid)==score for tid,score in scores.items())
    actual={};conflicts=0
    for r in records:
        line=r['box'];t=totals[r['id']];sec=t.get('sec',0.);positive=any((line.get(k) or 0)>0 for k in ('min','pts','fga','fta','reb','ast','stl','blk','tov','pf'))
        conflict=r['dnp'] and (positive or sec>0)
        fields=('pts','fgm','fg3m','ftm')
        point_ok=all(line.get(k) is not None for k in fields) and line['pts']==2*line['fgm']+line['fg3m']+line['ftm'] and line['pts']==t.get('pts',0)
        reconciled=clocks_ok and team_points_ok and point_ok and line.get('min') is not None and abs(sec/60-line['min'])<=1.01
        played=0 if r['dnp'] and not conflict else 1 if not r['dnp'] and sec>0 and reconciled else None
        conflicts+=int(conflict)
        actual[(r['team'],r['id'])]={'played':played,'reported_minutes':line.get('min'),
            'reconstructed_seconds':sec if clocks_ok else None,
            'regulation_minutes':sum(x['sec'] for x in periods if x['player_id']==r['id'] and x['period']<=4)/60 if clocks_ok else None,
            'source_conflict':conflict,'point_reconciled':point_ok,'counts':{k:(0 if played==0 else line.get(k)) for k in ('pts','reb','ast','fg3m')}}
    cohort=[]
    for tid,ids in registration['roster'].items():
        for pid in ids:
            cohort.append({'game_id':registration['game_id'],'team':tid,'player':pid,**actual.get((tid,pid),
                {'played':None,'reported_minutes':None,'reconstructed_seconds':None,'regulation_minutes':None,
                 'source_conflict':False,'point_reconciled':False,'counts':{k:None for k in ('pts','reb','ast','fg3m')}})})
    omitted=[{'team':tid,'player':pid,**r} for (tid,pid),r in actual.items() if pid not in registration['roster'].get(tid,[])]
    return {'cohort':cohort,'omitted':omitted,'issues':dict(issues),'checks':dict(checks),
            'team_clock_reconciled':clocks_ok,'team_points_reconciled':team_points_ok,'conflicting_players':conflicts,'unknown':sum(r['played'] is None for r in cohort)}

def collect(index_path):
    index=verify(index_path);clock=source.now();eligible=[]
    for g in index['entries']:
        folders=list((TRUTH/g['game_id']).glob('*'));attempts=[p/'receipt.json' for p in folders if (p/'receipt.json').exists()]
        accepted=False
        for p in attempts:
            r=read(p)
            if r.get('status')=='accepted_final':
                if sha256_file(p.parent/'summary.json.gz')!=r['sha256'] or sha256_file(p.parent/'labels.json')!=r['labels_sha256']:raise ContractError('accepted truth bytes changed')
                accepted=True
        if accepted or len(folders)>=3:continue
        try:requestable(index,g['game_id'],clock)
        except ContractError:continue
        eligible.append(g)
    if not eligible:
        print({'eligible_final_requests':0,'registered_games':len(index['entries']),'reason':'waiting for registered games; no network request or outcome read'})
        return {'eligible_final_requests':0,'registered_games':len(index['entries'])}
    if len(list(TRUTH.glob('*/*')))+len(eligible)>900:raise ContractError('truth request budget')
    client=Client(delay=1,retries=0,timeout=20)
    for g in eligible:
        folder=TRUTH/g['game_id']/source.now().strftime('%Y%m%dT%H%M%S%fZ');folder.mkdir(parents=True,exist_ok=False)
        begin=source.now();url=f'{SITE}/summary?event={g["game_id"]}'
        try:
            requestable(index,g['game_id'],begin)
            body=client.get(url);end=source.now();path=folder/'summary.json.gz'
            with path.open('xb') as stream:stream.write(gzip.compress(body,mtime=0))
            if end<begin:raise ContractError('truth retrieval clock moved backwards')
            record={'game_id':g['game_id'],'index_sha256':sha256_file(index_path),'truth_contract_sha256':sha256_file(CONTRACT),
                    'url':url,'started':begin.isoformat(),'finished':end.isoformat(),'sha256':sha256_file(path)}
            try:
                labels=parse(json.loads(body),g);create_json(folder/'labels.json',labels)
                record.update(status='accepted_final',labels_sha256=sha256_file(folder/'labels.json'),unknown_labels=labels['unknown'])
            except (ContractError,KeyError,ValueError) as exc:record.update(status='unsupported_source',reason=str(exc))
        except Exception as exc:record={'game_id':g['game_id'],'status':'request_fault','error':repr(exc),'started':begin.isoformat()}
        create_json(folder/'receipt.json',record);print({'game_id':g['game_id'],'status':record['status']},flush=True)
    return {'requested':len(eligible)}

if __name__=='__main__':
    ap=argparse.ArgumentParser();sub=ap.add_subparsers(dest='stage',required=True)
    i=sub.add_parser('index');i.add_argument('--output',type=Path,required=True);i.add_argument('--previous',type=Path)
    c=sub.add_parser('collect-truth');c.add_argument('--index',type=Path,required=True)
    a=ap.parse_args();freeze(a.output,a.previous) if a.stage=='index' else collect(a.index)
