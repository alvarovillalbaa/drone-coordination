"""Existing FND-01 metadata and byte integrity; no empirical validation claim."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import sys

OWNER=Path(__file__).resolve().parents[1];STAGE=OWNER/'successors/serial-roadmap-v1';OUT=OWNER/'docs/results/2026/11-19'
sys.path.insert(0,str(STAGE));import routed_records as common
sys.path.insert(0,str(OWNER.parent/'research-contracts/src'))
from research_contracts import validate

FREEZE='1a4552e4d2fd20b4387878f0f855647ca73c414a6999b4fbe05a689020c91b2b'

def main(check):
    common.checked(FREEZE);assert common.load(OUT/'serial-roadmap-analysis.json')['status']=='PASS'
    payloads={'freeze':STAGE/'freeze.json','source-binding':STAGE/'source-binding.json','study':STAGE/'results/study.json',
              'audit':STAGE/'results/audit.json','analysis':OUT/'serial-roadmap-analysis.json'}
    rejections=[]
    for name,path in payloads.items():
        target=OUT/('serial-roadmap-'+name+'.artifact.json')
        if check: record=common.load(target)
        else:
            record={'schema_version':'0.1.0','artifact_id':'AE-04:serial-roadmap:1.0.0:'+name,'project_id':'AE-04',
                    'artifact_type':'SerialRoadmap'+name.title().replace('-',''),'producer_version':common.VERSION,
                    'payload_path':str(path.relative_to(OWNER)),'payload_sha256':common.sha(path),'payload_schema':'ae04/serial-roadmap-'+name+'/1.0.0',
                    'evidence_class':'derived','units':{'position':'m','speed':'m/s','acceleration':'m/s2','time':'s'},
                    'provenance':{'created_at':datetime.now(timezone.utc).isoformat(),'producer_revision':'sha256:'+FREEZE,
                                  'source_refs':['urn:sha256:'+common.sha(STAGE/'source-binding.json')],'parent_artifact_ids':[]},
                    'limitations':['Retrospective endpoint-preserving point references only;not task intent,native mission replay or physical flight.',
                                   'Endpoint infeasibility and conservative finite serial-family refusal are separate claims. Lattice failure is not global impossibility.',
                                   'One moving vehicle,cubic rest joins and analytic numerical caps do not establish physical disturbance,actuator or body coverage.',
                                   'Source replay and written family are shared;the separate orientation/cut audit does not import the planner.',
                                   'FND checks metadata and bytes only;no new dataset,measurement,publication,source export or fresh installation.']}
            errors=validate(record,'artifact',root=OWNER)
            if errors: raise AssertionError(errors)
            common.write(target,record)
        errors=validate(record,'artifact',root=OWNER)
        if errors: raise AssertionError(errors)
        assert record['payload_sha256']==common.sha(path) and record['producer_version']==common.VERSION
        for field,value in [('payload_sha256','0'*64),('payload_path','../escape.json'),('producer_version','main')]:
            altered=deepcopy(record);altered[field]=value;errors=validate(altered,'artifact',root=OWNER);assert errors
            rejections.append({'artifact':name,'field':field,'codes':sorted({e['code'] for e in errors})})
    result={'status':'PASS','envelopes':5,'tamper_rejections':len(rejections),'checks':rejections,
            'scope':'FND-01 schema/semantics and raw integrity only','fresh_installation':False,'physical_validation':False}
    target=OUT/'serial-roadmap-fnd.json'
    if check: assert target.read_bytes()==common.encoded(result)
    else: common.write(target,result)
    print({k:result[k] for k in ('status','envelopes','tamper_rejections')})

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--check',action='store_true');main(parser.parse_args().check)




