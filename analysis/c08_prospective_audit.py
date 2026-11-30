"""Independent retained-byte/time/key accounting; no outcome or model code."""
from pathlib import Path
import argparse,gzip,hashlib,json,shutil,sys,tempfile
from datetime import datetime,timezone,timedelta
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from analysis.c01_core import ContractError
from analysis.c01_workbench import create_json
from analysis import c08_prospective as source


def check(folder):
    folder=Path(folder);m=json.loads((folder/'manifest.json').read_text());docs={}
    parse=lambda x:datetime.fromisoformat(x.replace('Z','+00:00'))
    first,last=parse(m['started']),parse(m['sealed'])
    if first.tzinfo is None or last.tzinfo is None or first>last:raise ContractError('independent invalid capture clock')
    for r in m['requests']:
        body=(folder/r['file']).read_bytes()
        if hashlib.sha256(body).hexdigest()!=r['sha256'] or len(body)!=r['bytes']:raise ContractError('independent source byte fault')
        if not first<=parse(r['retrieval_started'])<=parse(r['retrieval_finished'])<=last:raise ContractError('independent late source fault')
        docs[r['file']]=json.loads(gzip.decompress(body))
    if len(docs)!=33:raise ContractError('independent request count fault')
    events={str(e['id']):e for e in docs['scoreboard.json.gz']['events']}
    players=set();player_games=0;lead=[]
    for game in m['registered']:
        event=events[game['game_id']];tip=parse(event['date'])
        if parse(game['tip_utc'])!=tip or not last<tip:raise ContractError('independent pre-tip game fault')
        comp=event['competitions'][0]
        if comp['timeValid'] is not True or event['season']['type']!=2:raise ContractError('independent schedule support fault')
        sides={c['homeAway']:str(c['team']['id']) for c in comp['competitors']}
        if any(sides[s]!=game[s] for s in ('home','away')):raise ContractError('independent game/team mapping fault')
        pergame=[]
        for tid,keys in game['roster'].items():
            raw=docs[f'roster_{tid}.json.gz'];ids=[str(a['id']) for a in raw['athletes']]
            if str(raw['team']['id'])!=tid or len(set(ids))!=len(ids) or set(ids)!=set(keys):raise ContractError('independent roster mapping fault')
            players.update(ids);player_games+=len(ids);pergame+=ids
        if len(set(pergame))!=len(pergame):raise ContractError('independent cross-team identity fault')
        lead.append((tip-last).total_seconds()/3600)
    return {'source_responses':len(docs),'team_rosters':sum(k.startswith('roster_') for k in docs),
            'registered_games':len(m['registered']),'registered_player_games':player_games,
            'unique_registered_players':len(players),'minimum_lead_hours':min(lead) if lead else None,
            'maximum_lead_hours':max(lead) if lead else None,'elapsed_seconds':(last-first).total_seconds(),
            'all_registered_keys_and_pre_tip_times_reconciled':True,'certified_forecasts':0,'outcomes':0,
            'source_only':True,'forecast_effect':'not measured; future outcomes and promised models still absent'}


def run(folder,output,receipt):
    folder=Path(folder).resolve();output=Path(output).resolve()
    if not output.is_relative_to(ROOT/'data'):raise ContractError('source registration keys must stay ignored')
    if output.exists() or Path(receipt).exists():raise FileExistsError('completed source audit refuses overwrite')
    original=source.audit(folder);result=check(folder)
    if result['registered_games']!=original['registered_games'] or result['registered_player_games']!=original['registered_player_games']:raise ContractError('independent source accounting differs')
    faults={}
    with tempfile.TemporaryDirectory(prefix='c08-source-fault-',dir=ROOT/'data/derived/experiments') as tmp:
        test=Path(tmp)/'fixture';shutil.copytree(folder,test)
        m=json.loads((test/'manifest.json').read_text());raw=test/m['requests'][0]['file'];raw.write_bytes(raw.read_bytes()+b'deliberate_fault')
        try:check(test)
        except ContractError:faults['changed_raw_bytes_rejected']=True
        else:raise ContractError('source byte fault was not detected')
        shutil.rmtree(test);shutil.copytree(folder,test);m=json.loads((test/'manifest.json').read_text())
        m['requests'][0]['retrieval_finished']=(datetime.fromisoformat(m['sealed'])+timedelta(seconds=1)).isoformat()
        (test/'manifest.json').write_text(json.dumps(m))
        try:check(test)
        except ContractError:faults['late_source_time_rejected']=True
        else:raise ContractError('source timing fault was not detected')
    # Implicit chronological roles were fixed by v2 before capture; seal the first exact keys now.
    m=json.loads((folder/'manifest.json').read_text());sealed=datetime.now(timezone.utc)
    if any(sealed>=datetime.fromisoformat(g['tip_utc']) for g in m['registered']):raise ContractError('registration receipt attempted after tip')
    registry={'contract_sha256':m['contract_sha256'],'source_manifest_sha256':original['manifest_sha256'],
              'sealed_at':sealed.isoformat(),'entries':[dict(g,sequence=i+1,role='training') for i,g in enumerate(m['registered'])],
              'scope':'first source capture only; subsequent registration must audit full immutable stream ordering, no reset'}
    if m['prior_registered_ids']:raise ContractError('initial registry only; never reset chronological roles')
    output.mkdir(parents=True);create_json(output/'registration.json',registry)
    result.update(source_snapshot=str(folder.relative_to(ROOT)),source_manifest_sha256=original['manifest_sha256'],
                  contract_sha256=m['contract_sha256'],registration_sha256=hashlib.sha256((output/'registration.json').read_bytes()).hexdigest(),
                  roles={'training':len(m['registered']),'selection':0,'evaluation':0},fault_checks=faults,
                  source_support_for_modelling='not assessable until registered-game labels arrive',production_changed=False,
                  status='C08 remains15%: source capture delivered; no fitted challengers/adapters/forecast gains')
    create_json(output/'audit.json',result);create_json(receipt,result);print(result)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--folder',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--receipt',type=Path,required=True);a=ap.parse_args();run(a.folder,a.output,a.receipt)
