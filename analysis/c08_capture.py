"""Source-timed participation envelope validation before the immutable C01 seal."""
import argparse
import json
from pathlib import Path
from analysis import c01_ledger as ledger
from analysis.c01_core import ContractError

def capture(root, request):
    tip=ledger.timestamp(request['tip_utc'])
    published=ledger.timestamp(request['report'].get('published_at'))
    retrieved=ledger.timestamp(request['report'].get('retrieved_at'))
    if not published<=retrieved<tip:raise ContractError('unknown/late report source time')
    source=json.loads(Path(request['inputs']['path']).read_bytes())
    forecast=json.loads(Path(request['forecast']['path']).read_bytes())
    roster=source.get('roster')
    if not roster or not source.get('membership_evidence'):raise ContractError('missing source-supported roster')
    if any(ledger.timestamp(r.get('observed_at'))>=tip for r in roster):raise ContractError('late roster observation')
    keys=[(r['team'],r['player']) for r in roster]
    if len(set(keys))!=len(keys):raise ContractError('duplicate source roster')
    probabilities=forecast.get('participation')
    if not isinstance(probabilities,list) or {(r['team'],r['player']) for r in probabilities}!=set(keys):raise ContractError('forecast roster mapping')
    if len(probabilities)!=len(keys) or any(not 0<=r['p_play']<=1 for r in probabilities):raise ContractError('invalid play probability')
    return ledger.capture(root,request)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--request',type=Path,required=True);ap.add_argument('--root',type=Path,required=True);a=ap.parse_args()
    print(capture(a.root,json.loads(a.request.read_text()))['entry_id'])
