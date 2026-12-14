"""All query decisions, with an interned exact unit-time witness pool."""
import base64
from fractions import Fraction as Q

STATUSES=('CLEAR','UNRESOLVED','VIOLATION')
DOMAINS=('native_quadratic','cubic_reference')
METRICS=('geofence','obstacle','collision','separation')


class Encoder:
    def __init__(self):self.pool=[];self.index={};self.raw=bytearray();self.count=0
    def add(self,status,witness=None):
        if status=='VIOLATION':
            q=Q(witness)
            if not 0<=q<=1:raise ValueError('witness outside unit step')
            text=str(q)
            if text not in self.index:self.index[text]=len(self.pool);self.pool.append(text)
            code=2+self.index[text]
        else:
            if status not in STATUSES[:2] or witness is not None:raise ValueError('decision shape')
            code=STATUSES.index(status)
        if code>=65536:raise ValueError('witness pool cap')
        self.raw.extend(code.to_bytes(2,'little'));self.count+=1
    def result(self):return {'entries':self.count,'witness_u_pool':self.pool,'uint16_le_base64':base64.b64encode(self.raw).decode('ascii')}


def decode(value):
    if type(value['entries']) is not int or value['entries']<0:raise ValueError('entry count')
    pool=value['witness_u_pool']
    if len(set(pool))!=len(pool) or len(pool)>65534:raise ValueError('noncanonical witness pool')
    qs=[Q(v) for v in pool]
    if any(str(q)!=s or not 0<=q<=1 for q,s in zip(qs,pool)):raise ValueError('witness encoding')
    raw=base64.b64decode(value['uint16_le_base64'],validate=True)
    if len(raw)!=2*value['entries']:raise ValueError('decision tape length')
    for j in range(value['entries']):
        code=int.from_bytes(raw[2*j:2*j+2],'little')
        if code<2:yield STATUSES[code],None
        else:
            if code-2>=len(pool):raise ValueError('unregistered witness')
            yield 'VIOLATION',qs[code-2]


def queries(steps,fleet):
    for domain in DOMAINS:
        for tick in range(steps):
            for i in range(fleet):
                for metric in METRICS[:2]:yield domain,tick,metric,i,None
            for i in range(fleet):
                for j in range(i+1,fleet):
                    for metric in METRICS[2:]:yield domain,tick,metric,i,j


def summarize(tape,steps,fleet):
    decisions=list(decode(tape));order=list(queries(steps,fleet))
    if len(decisions)!=len(order):raise ValueError('incomplete query matrix')
    counts={d:{m:{s:0 for s in STATUSES} for m in METRICS} for d in DOMAINS}
    transitions={m:{a+'->'+b:0 for a in STATUSES for b in STATUSES} for m in METRICS}
    old={}
    for query,(status,witness) in zip(order,decisions,strict=True):
        domain,tick,metric,i,j=query;counts[domain][metric][status]+=1;key=tick,metric,i,j
        if domain==DOMAINS[0]:old[key]=status
        else:transitions[metric][old[key]+'->'+status]+=1
    return counts,transitions
