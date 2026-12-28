"""Existing FND-01 metadata and byte integrity; no empirical validation claim."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import sys

OWNER=Path(__file__).resolve().parents[1];STAGE=OWNER/'successors/cubic-geometry-v1';OUT=OWNER/'docs/results/2026/11-19'
sys.path.insert(0,str(STAGE));import ledger as common
sys.path.insert(0,str(OWNER.parent/'research-contracts/src'))
from research_contracts import validate

FREEZE='d0e544eac90d8704935199aaf0e8a3186884b57a4f9d0e745603295eaec951d6'

def main(check):
    common.checked(FREEZE);assert common.load(OUT/'cubic-geometry-analysis.json')['status']=='PASS'
    payloads={'freeze':STAGE/'freeze.json','source-binding':STAGE/'source-binding.json','study':STAGE/'results/study.json',
              'audit':STAGE/'results/audit.json','analysis':OUT/'cubic-geometry-analysis.json'}
    rejections=[]
    for name,path in payloads.items():
        target=OUT/('cubic-geometry-'+name+'.artifact.json')
        if check: record=common.load(target)
        else:
            record={'schema_version':'0.1.0','artifact_id':'AE-04:cubic-geometry:1.0.0:'+name,'project_id':'AE-04',
                    'artifact_type':'CubicGeometry'+name.title().replace('-',''),'producer_version':common.VERSION,
                    'payload_path':str(path.relative_to(OWNER)),'payload_sha256':common.sha(path),'payload_schema':'ae04/cubic-geometry-'+name+'/1.0.0',
                    'evidence_class':'derived','units':{'position':'m','squared_margin':'m2','time':'s','normalized_time':'1'},
                    'provenance':{'created_at':datetime.now(timezone.utc).isoformat(),'producer_revision':'sha256:'+FREEZE,
                                  'source_refs':['urn:sha256:'+common.sha(STAGE/'source-binding.json')],'parent_artifact_ids':[]},
                    'limitations':['Exact static geometry of exposed native/cubic reference models only;not physical body,error or flight coverage.',
                                   'All599040queries retain clear,violation and unresolved results. Pair interval counts are not independent trials or accident episodes.',
                                   'Old source replay,geometry definitions,tape codec and Sturm backend are explicitly shared;new primary numerical code is absent from the audit.',
                                   'Common retiming is a geometric identity,not a rerun of wind,task deadlines,energy or an operational controller.',
                                   'FND checks metadata and bytes only;no new dataset,measurement,physical qualification,publication,source export or fresh installation.']}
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
    target=OUT/'cubic-geometry-fnd.json'
    if check: assert target.read_bytes()==common.encoded(result)
    else: common.write(target,result)
    print({k:result[k] for k in ('status','envelopes','tamper_rejections')})

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--check',action='store_true');main(parser.parse_args().check)



