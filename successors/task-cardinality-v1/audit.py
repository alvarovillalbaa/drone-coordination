"""Separate orientation-BFS,backward scheduling DP and count-proof checker."""
import argparse
import base64
from collections import Counter,deque
from fractions import Fraction as Q
import json
import sys
import inherit
import record
def need(value,message):
    if not value: raise ValueError(message)
class Context:
    def __init__(self,s,spacing,p,counts):
        self.s,self.spacing,self.p,self.counts=s,spacing,p,counts; self.source=inherit.shared(); self.api=inherit.secondary(); self.geo=self.api.geometry
        self.root=(0,tuple([-1]*len(s['vehicles'])),Q(0),tuple([Q(0)]*len(s['vehicles'])))
        self.end=min([Q(s['horizon_s'])]+[Q(x) for x in [s['faults']['localization_loss_s']] if x is not None])
        self.budgets=[Q(s['capacity_wh'])*Q(v['soc'])-Q(s['capacity_wh'])*Q(.15) for v in s['vehicles']]
        positions=self.positions(self.root); self.world=self.source.world(s,positions,0,positions[0]); need(not self.geo.endpoints(self.world),'source initial geometry')
        self.points=self.geo.vertices(self.world,spacing); need(len(self.points)+2<=p['maximum_vertices'],'grid cap')
        self.eligible=[any(t['payload'] in v['payloads'] for v in s['vehicles']) and self.geo.free_point(tuple(map(Q,t['position_m'])),self.world,self.world['rectangles']) for t in s['tasks']]
        self.queries={}; self.route_results={}; self.routes={}
    def positions(self,state):
        return [tuple(map(Q,self.s['vehicles'][i]['position_m'] if loc==-1 else self.s['tasks'][loc]['position_m'])) for i,loc in enumerate(state[1])]
    def bound(self,state):
        mask,_,now,I=state; s=self.s; cap=self.end
        if Q(s['hover_w'])>0:
            for reserve,spent in zip(self.budgets,I,strict=True): cap=min(cap,(reserve-Q(s['move_w_per_m_s2'])*spent/3600)/(Q(s['hover_w'])/3600))
        n=len(s['tasks']); dp={0:now}
        # Backward last-job recurrence,not primary forward extensions.
        for subset in range(1,1<<n):
            if subset&mask: continue
            choices=[]
            for j,t in enumerate(s['tasks']):
                if not subset&(1<<j) or not self.eligible[j]: continue
                previous=subset^(1<<j)
                if previous not in dp: continue
                finish=max(dp[previous],Q(t['arrival_s']))+Q(t['service_s'])
                if finish<=Q(t['deadline_s']) and finish<=cap: choices.append(finish)
            if choices: dp[subset]=min(choices)
        self.counts['backward_relaxation_labels']+=len(dp)
        return {'upper_count':mask.bit_count()+max(v.bit_count() for v in dp),'effective_time_cap_s':cap,
            'relaxation_labels':len(dp),'relaxation_sha256':record.digest([[k,dp[k]] for k in sorted(dp)])}
    def canonical(self,world,moving):
        geo=self.geo; points=self.points; n=len(points); nodes=points+[world['starts'][moving],world['goals'][moving]]; start,goal=n,n+1
        rects=geo.rectangles(world,0,moving); edge_cache={}
        for label,i in [('start',start),('goal',goal)]:
            if not geo.free_point(nodes[i],world,rects): return {'reachable':False,'blocked_endpoint':label}
        def edge(a,b):
            key=min(a,b),max(a,b)
            if key not in edge_cache: edge_cache[key]=geo.edge_free(nodes[a],nodes[b],world,rects,self.counts)
            return edge_cache[key]
        if edge(start,goal): return {'reachable':True,'path':[start,goal]}
        parent={start:None}; queue=deque([start])
        while queue:
            v=queue.popleft()
            adjacent=list(range(n))+[goal] if v==start else [w for w in range(n) if geo.adjacent(v,w,nodes,self.spacing)]+[start,goal]
            for w in adjacent:
                if w in parent or not edge(v,w): continue
                parent[w]=v
                if w==goal:
                    path=[w]
                    while parent[path[-1]] is not None: path.append(parent[path[-1]])
                    return {'reachable':True,'path':list(reversed(path))}
                queue.append(w)
        bits=sum(2**v for v in parent); packed=bits.to_bytes((len(nodes)+7)//8,'little')
        return {'reachable':False,'closed_cut_base64':base64.b64encode(packed).decode('ascii')}
    def route(self,index,entry):
        locs=entry['locations']; n=len(self.s['vehicles']); tasks=self.s['tasks']; ti,vi=entry['task_index'],entry['vehicle_index']
        need(len(locs)==n and all(type(v) is int and -1<=v<len(tasks) for v in locs),'route location codes')
        need(len([v for v in locs if v>=0])==len(set(v for v in locs if v>=0)),'unique occupied task sites')
        need(type(ti) is type(vi) is int and 0<=ti<len(tasks) and 0<=vi<n,'route task/vehicle domain')
        key=tuple(locs),ti,vi; need(key not in self.queries,'unique route context')
        state=(0,tuple(locs),Q(0),tuple([Q(0)]*n)); world=self.source.world(self.s,self.positions(state),vi,tasks[ti]['position_m'])
        route=entry['route']; need(route==self.canonical(world,vi),'canonical fixed BFS route differs')
        if route['reachable']:
            nodes=self.geo.check_path(route['path'],world,0,vi,self.points,self.spacing,self.counts); duration=Q(0); increment=Q(0)
            for a,b in zip(route['path'],route['path'][1:]):
                dt,di=self.api.leg([y-x for x,y in zip(nodes[a],nodes[b])],Q(self.s['speed_m_s']),Q(self.s['accel_m_s2']),self.p['maximum_leg_ticks'],self.counts)
                duration+=dt; increment+=di
            self.route_results[index]=duration,increment
        else:
            self.geo.check_failed_route({'vehicle':vi,**route},world,0,vi,self.points,self.spacing,self.counts); self.route_results[index]=None
        self.queries[key]=index; self.routes[index]=route; self.counts['canonical_route_contexts']+=1
    def action(self,state,ti,vi):
        mask,locs,now,I=state; s=self.s; task=s['tasks'][ti]; vehicle=s['vehicles'][vi]
        start=max(now,Q(task['arrival_s'])); earliest=start+Q(task['service_s']); ri=-1; reason=0; child=None; arrival=None
        if task['payload'] not in vehicle['payloads']: reason=1
        elif not self.eligible[ti]: reason=2
        elif earliest>Q(task['deadline_s']) or earliest>self.end: reason=3
        elif any(e>b for e,b in zip(self.api.ledger(s,earliest,I),self.budgets,strict=True)): reason=6
        else:
            key=locs,ti,vi; need(key in self.queries,'missing queried action route'); ri=self.queries[key]; route=self.route_results[ri]
            if route is None: reason=4
            else:
                duration,increment=route; arrival=start+duration; finish=arrival+Q(task['service_s']); moved=list(I); moved[vi]+=increment
                if finish>Q(task['deadline_s']) or finish>self.end: reason=5
                elif any(e>b for e,b in zip(self.api.ledger(s,finish,moved),self.budgets,strict=True)): reason=6
                else:
                    locations=list(locs); locations[vi]=ti; child=(mask+2**ti,tuple(locations),finish,tuple(moved))
        return [ti,vi,ri,reason],child,{'start_s':start,'arrival_s':arrival,'finish_s':child[2] if child is not None else None}
    def witness(self,sequence):
        state=self.root; events=[]
        for item in sequence:
            need(isinstance(item,(list,tuple)) and len(item)==2,'service sequence pair'); ti,vi=item
            need(type(ti) is type(vi) is int and 0<=ti<len(self.s['tasks']) and 0<=vi<len(self.s['vehicles']) and not state[0]&(1<<ti),'unique in-range witness service')
            row,child,times=self.action(state,ti,vi); need(child is not None,'feasible attaining service')
            events.append({'task_index':ti,'vehicle_index':vi,'route_index':row[2],**times}); state=child
        done={e['task_index']:e for e in events}; positions=self.positions(state); energies=self.api.ledger(self.s,state[2],state[3]); self.counts['reconstructed_witness_services']+=len(events)
        return {'sequence':sequence,'events':events,'completed_count':len(done),'state':state,
            'status':'COMPLETE' if len(done)==len(self.s['tasks']) else 'PARTIAL','prefix_end_s':state[2],
            'completion_time_s':state[2] if len(done)==len(self.s['tasks']) else None,
            'tasks':[{'task_index':i,'vehicle_index':done[i]['vehicle_index'] if i in done else None,'finish_s':done[i]['finish_s'] if i in done else None} for i in range(len(self.s['tasks']))],
            'vehicles':[{'vehicle_index':i,'position_m':positions[i],'speed_squared_integral_m2_s':state[3][i],
                'energy_wh':energies[i],'usable_to_reserve_wh':self.budgets[i]} for i in range(len(energies))]}
    def tree(self,node,state,row,kinds):
        need(node['state']==record.pack(state),'proof state transition'); bound=self.bound(state)
        need(node['bound']==record.pack(bound),'whole relaxed scheduling bound'); kinds[node['kind']]+=1; self.counts['proof_states']+=1
        if node['kind']=='BOUND':
            need(bound['upper_count']<=row['attained_count'] and set(node)=={'state','bound','kind','certified_upper'},'pruned valid count bound')
            upper=bound['upper_count']
        elif node['kind']=='OPEN':
            need(set(node)=={'state','bound','kind','reason','certified_upper'},'open node schema')
            reason=node['reason']; need(reason in ['STATE_BUDGET','ROUTE_BUDGET'],'registered open reason')
            need(row['search_expanded_states']==self.p['maximum_expanded_states_per_case'] if reason=='STATE_BUDGET' else row['source_route_queries']==self.p['maximum_route_queries_per_case'],'actual deterministic cap')
            upper=bound['upper_count']
        else:
            need(node['kind']=='BRANCH' and set(node)=={'state','bound','kind','certified_upper','actions'},'branch schema')
            pairs=[(ti,vi) for ti in range(len(self.s['tasks'])) if not state[0]&(1<<ti) for vi in range(len(self.s['vehicles']))]
            need(len(node['actions'])==len(pairs),'all task/vehicle branches retained'); upper=state[0].bit_count()
            for action,(ti,vi) in zip(node['actions'],pairs,strict=True):
                expected,child,_=self.action(state,ti,vi); need(action['attempt']==expected,'complete action/refusal enumeration'); self.counts['proof_action_rows']+=1
                if child is None: need(action['child'] is None,'refused branch has no successor')
                else:
                    need(isinstance(action['child'],dict),'feasible successor not omitted'); upper=max(upper,self.tree(action['child'],child,row,kinds))
        need(type(node['certified_upper']) is int and node['certified_upper']==upper and upper<=bound['upper_count'],'recursive certified upper')
        return upper
def verify(report,pin,study_sha,supplied_proof=None):
    p=record.checked(pin); api=inherit.secondary(); api.independent_process(); need(not any(n in sys.modules for n in ['search','study']),'new primary search imported')
    source=inherit.shared(); cases=source.inputs(); old=inherit.parent(); counts=Counter(); kinds=Counter()
    need(report['status']=='PASS' and report['version']==record.VERSION and report['freeze_sha256']==pin,'header')
    need(report['parent_study_sha256']==inherit.PINS['results/study.json'] and report['parent_audit_sha256']==inherit.PINS['results/audit.json'],'parent identity')
    need(report['unit_roles']==p['unit_roles'] and report['limits']==p['limits'],'units/limits')
    need(report['new_measurements']==report['new_maps']==0 and report['operating_authority']=='none' and report['offline_complete_task_knowledge'] is True,'source/authority/information claim')
    for k in ['fair_online_or_native_policy_comparison','arbitrary_motion_optimality','makespan_or_energy_optimality','physical_validation']: need(report[k] is False,'unsupported claim:'+k)
    payload=record.read_proof(report['proof']) if supplied_proof is None else supplied_proof; need(set(payload)=={'route_catalogue','roots'},'proof payload schema')
    contexts={(s['id'],spacing):Context(s,Q(spacing),p,counts) for s in cases for spacing in p['grid_spacings_m']}
    for i,entry in enumerate(payload['route_catalogue']):
        key=entry['scenario_id'],entry['spacing_m']; need(key in contexts,'route source case'); contexts[key].route(i,entry)
    need(len(report['rows'])==len(payload['roots'])==48,'all count cases'); comparisons=[]; cursor=0; selected=0
    for s in cases:
        for spacing in p['grid_spacings_m']:
            ctx=contexts[s['id'],spacing]; row=report['rows'][cursor]; proof=payload['roots'][cursor]; cursor+=1; rid=s['id']+':grid:'+spacing
            need((row['row_id'],row['scenario_id'],row['spacing_m'],row['fleet'],row['source_tasks'],proof['row_id'])==(rid,s['id'],spacing,len(s['vehicles']),len(s['tasks']),rid),'complete source matrix identity')
            parents=[r['plan'] for r in old['rows'] if r['scenario_id']==s['id'] and r['plan']['spacing_m']==spacing]; need(len(parents)==4,'parent role coverage'); seeds=[]
            for parent in parents:
                events=[e for e in parent['events'] if e['kind']=='SERVICE']; seq=[e['chosen'] for e in events]; w=ctx.witness(seq); selected+=len(seq)
                need(len(seq)==sum(t['finish_s'] is not None for t in parent['tasks']),'old count witness')
                for event,before in zip(w['events'],events,strict=True):
                    need(event['start_s']<=Q(before['start_s']) and event['finish_s']<=Q(before['finish_s']),'left shift cannot worsen service timing')
                    candidate=next(c for c in before['candidates'] if c[:2]==before['chosen']); need(ctx.routes[event['route_index']]==old['route_pool'][candidate[2]],'old selected canonical route')
                seeds.append((len(seq),w['prefix_end_s'],parent['rule']))
            seed=min(seeds,key=lambda x:(-x[0],x[1],x[2])); need(row['parent_best_attained_count']==seed[0] and row['parent_seed_rule']==seed[2],'deterministic seed role')
            witness=ctx.witness(row['witness']['sequence']); need(row['witness']==record.pack(witness),'whole attaining witness/task/energy ledger')
            lower=witness['completed_count']; upper=ctx.tree(proof['tree'],ctx.root,row,kinds)
            need(0<=seed[0]<=lower<=upper<=len(s['tasks']) and (row['attained_count'],row['certified_upper_count'],row['count_gap'])==(lower,upper,upper-lower),'count enclosure')
            need(row['count_status']==('EXACT_FINITE_FAMILY_OPTIMUM' if lower==upper else 'BOUND_GAP_OPEN'),'count disposition')
            need(row['witness_origin']==('NEW_SEARCH' if lower>seed[0] else 'PARENT_REFERENCE'),'witness source label')
            need(type(row['search_expanded_states']) is int and 0<=row['search_expanded_states']<=p['maximum_expanded_states_per_case'],'expanded state cap')
            need(row['source_route_queries']==len(ctx.queries)<=p['maximum_route_queries_per_case'],'route count cap')
            for parent in parents:
                n=sum(t['finish_s'] is not None for t in parent['tasks']); comparisons.append({'row_id':rid,'rule':parent['rule'],
                    'old_completed_count':n,'old_status':parent['status'],'new_attained_count':lower,'certified_upper_count':upper,
                    'attained_count_gain':lower-n,'fair_online_comparison':False})
            counts['count_cases']+=1; counts['winning_task_ledger_rows']+=len(s['tasks']); counts['winning_vehicle_ledgers']+=len(s['vehicles'])
    summary={'source_scenarios':24,'source_maps':12,'source_tasks':120,'count_cases':48,'retained_task_slots':240,'parent_reference_roles':192,
        'parent_selected_services_checked':selected,'route_contexts':len(payload['route_catalogue']),'proof_node_kinds':dict(kinds),
        'count_statuses':dict(Counter(r['count_status'] for r in report['rows'])),'witness_statuses':dict(Counter(r['witness']['status'] for r in report['rows'])),
        'attained_services':sum(r['attained_count'] for r in report['rows']),'certified_upper_services':sum(r['certified_upper_count'] for r in report['rows']),
        'best_parent_count_improvements':sum(r['attained_count']>r['parent_best_attained_count'] for r in report['rows'])}
    need(selected==785 and report['counts']==summary and report['baseline_comparisons']==comparisons,'whole summary/parent comparison matrix')
    raw=record.encoded(payload); need(record.digest(payload)==report['proof']['canonical_sha256'] and len(raw)==report['proof']['canonical_bytes'],'whole canonical proof identity')
    return {'version':record.VERSION,'status':'PASS','freeze_sha256':pin,'study_sha256':study_sha,'summary':summary,'independent_counts':dict(counts),
        'new_primary_search_imported':False,'shared_source_world_geometry_leg_apis_Fraction_and_written_model':True,'formal_proof_checker':False,'physical_validation':False}
if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('mode',choices=['capture','replay']); parser.add_argument('--freeze-sha256',required=True); parser.add_argument('--study-sha256',required=True); parser.add_argument('--audit-sha256'); a=parser.parse_args()
    need(record.sha(record.HERE/'results/study.json')==a.study_sha256,'external study identity')
    if a.mode=='capture': record.write(record.HERE/'results/first-audit-attempt.json',{'freeze_sha256':a.freeze_sha256,'study_sha256':a.study_sha256,'preserve_on_failure':True})
    value=verify(record.load(record.HERE/'results/study.json'),a.freeze_sha256,a.study_sha256); path=record.HERE/'results/audit.json'
    if a.mode=='capture': record.write(path,value)
    elif record.sha(path)!=a.audit_sha256 or path.read_bytes()!=record.encoded(value): raise ValueError('exact audit replay differs')
    print(json.dumps({'status':'PASS','sha256':record.sha(path),'summary':value['summary'],'independent_counts':value['independent_counts']},sort_keys=True))
