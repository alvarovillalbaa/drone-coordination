"""All geometry decisions and transitions, with a bounded full gzip CSV."""
import argparse
import csv
import gzip
import hashlib
import io
from pathlib import Path
import sys

OWNER=Path(__file__).resolve().parents[1];STAGE=OWNER/'successors/cubic-geometry-v1';OUT=OWNER/'docs/results/2026/11-19'
sys.path.insert(0,str(STAGE));import ledger
import decision_codec as codec
FREEZE='d0e544eac90d8704935199aaf0e8a3186884b57a4f9d0e745603295eaec951d6'
QUERY_FIELDS=['slot','domain','step','metric','first_vehicle','second_vehicle','status','witness_u']


def query_rows(report):
    for slot,row in enumerate(report['rows']):
        for query,(status,u) in zip(codec.queries(row['steps'],row['fleet']),codec.decode(row['decision_tape']),strict=True):
            domain,step,metric,i,j=query
            yield dict(zip(QUERY_FIELDS,[slot,domain,step,metric,i,'' if j is None else j,status,'' if u is None else str(u)]))


def csv_bytes(rows,fields=None):
    stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields or list(rows[0]),lineterminator='\n')
    writer.writeheader();writer.writerows(rows);return stream.getvalue().encode()


def case_status(counts):
    if any(v['VIOLATION'] for v in counts.values()):return 'VIOLATION'
    if any(v['UNRESOLVED'] for v in counts.values()):return 'UNRESOLVED'
    return 'CLEAR'


def analyze():
    ledger.checked(FREEZE);report=ledger.load(STAGE/'results/study.json');audit=ledger.load(STAGE/'results/audit.json')
    assert report['status']==audit['status']=='PASS' and audit['study_sha256']==ledger.sha(STAGE/'results/study.json')
    tables={'cubic-geometry-counts.csv':[],'cubic-geometry-transitions.csv':[]}
    global_counts={d:{m:{s:0 for s in codec.STATUSES} for m in codec.METRICS} for d in codec.DOMAINS}
    transitions={m:{a+'->'+b:0 for a in codec.STATUSES for b in codec.STATUSES} for m in codec.METRICS}
    cases={d:{s:0 for s in codec.STATUSES} for d in codec.DOMAINS};case_transitions={a+'->'+b:0 for a in codec.STATUSES for b in codec.STATUSES}
    for slot,row in enumerate(report['rows']):
        counts,moves=codec.summarize(row['decision_tape'],row['steps'],row['fleet'])
        assert (counts,moves)==(row['counts'],row['transitions'])
        base={'slot':slot,'scenario_id':row['scenario_id'],'arm':row['arm'],'fleet':row['fleet']}
        for d in codec.DOMAINS:
            cases[d][case_status(counts[d])]+=1
            for m in codec.METRICS:
                data=counts[d][m];tables['cubic-geometry-counts.csv'].append(dict(base,domain=d,metric=m,queries=sum(data.values()),**data))
                for s in codec.STATUSES:global_counts[d][m][s]+=data[s]
        case_transitions[case_status(counts[codec.DOMAINS[0]])+'->'+case_status(counts[codec.DOMAINS[1]])]+=1
        for m in codec.METRICS:
            for a in codec.STATUSES:
                for b in codec.STATUSES:
                    value=moves[m][a+'->'+b];transitions[m][a+'->'+b]+=value
                    tables['cubic-geometry-transitions.csv'].append(dict(base,metric=m,source_status=a,cubic_status=b,count=value))
    raw_query=csv_bytes(query_rows(report),QUERY_FIELDS)
    if len(raw_query)>67108864:raise ValueError('expanded CSV cap')
    name='cubic-geometry-all-queries.csv.gz';path=OUT/name
    if path.exists():
        packed=path.read_bytes()
        if gzip.decompress(packed)!=raw_query:raise AssertionError('existing archive content differs')
    else:
        stream=io.BytesIO()
        with gzip.GzipFile(filename='',mode='wb',fileobj=stream,compresslevel=6,mtime=0) as out:out.write(raw_query)
        packed=stream.getvalue()
    if len(packed)>8388608:raise ValueError('compressed CSV cap')
    payloads={n:csv_bytes(rows) for n,rows in tables.items()};payloads[name]=packed
    summary={'slots':96,'source_maps':12,'new_independent_maps':0,'query_decisions':sum(r['decision_tape']['entries'] for r in report['rows']),
        'counts':global_counts,'transitions':transitions,'case_statuses':cases,'case_transitions':case_transitions,
        'geometry_invariance_is_reparameterization_only':True,'new_measurements':0}
    csv_meta={n:{'sha256':hashlib.sha256(payloads[n]).hexdigest(),'data_rows':len(rows)} for n,rows in tables.items()}
    csv_meta[name]={'sha256':hashlib.sha256(packed).hexdigest(),'data_rows':599040,
        'uncompressed_sha256':hashlib.sha256(raw_query).hexdigest(),'uncompressed_bytes':len(raw_query),'compressed_bytes':len(packed)}
    analysis={'status':'PASS','version':ledger.VERSION,'pins':{n:ledger.sha(STAGE/n) for n in ['freeze.json','source-binding.json','results/study.json','results/audit.json']},
        'summary':summary,'audit_counts':audit['counts'],'CSV':csv_meta,
        'existing_archive_bytes_bound_and_decompressed_content_checked':True,
        'physical_validation':False,'task_schedule_or_energy_requalified':False,'operating_authority':'none'}
    return analysis,tables,payloads,raw_query


def main(check):
    analysis,_,payloads,_=analyze();payloads['cubic-geometry-analysis.json']=ledger.encoded(analysis)
    for name,raw in payloads.items():
        path=OUT/name
        if check:assert path.read_bytes()==raw,name
        else:
            with path.open('xb') as f:f.write(raw)
    print({'status':'PASS','summary':analysis['summary'],'audit_counts':analysis['audit_counts'],'CSV':analysis['CSV']})


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');main(p.parse_args().check)
