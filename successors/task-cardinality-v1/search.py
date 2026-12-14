"""Exact count bounds and deterministic capped search over earliest service sequences."""
from collections import Counter
from fractions import Fraction as Q
import inherit
import record
class RouteBudget(Exception): pass
def initial(s): return (0,tuple([-1]*len(s['vehicles'])),Q(0),tuple([Q(0)]*len(s['vehicles'])))
class Context:
    def __init__(self,s,spacing,p,catalogue):
        self.s,self.spacing,self.p,self.catalogue=s,spacing,p,catalogue
        self.source=inherit.shared(); self.api=inherit.primary(); self.road=self.api.roadmap
        self.root=initial(s); self.cache={}; self.work=Counter(); self.end=self.source.cutoff(s)
        self.budgets=[self.source.budget(s,v) for v in s['vehicles']]
        positions=self.positions(self.root); world=self.source.world(s,positions,0,positions[0])
        if self.road.endpoint_witnesses(world): raise ValueError('source initial endpoints invalid')
        self.points,self.neighbors=self.road.grid(world,spacing)
        if len(self.points)+2>p['maximum_vertices']: raise ValueError('grid vertex cap')
        self.eligible=[any(t['payload'] in v['payloads'] for v in s['vehicles']) and self.road.point_clear(tuple(map(Q,t['position_m'])),world['fence'],world['rectangles']) for t in s['tasks']]
    def positions(self,state):
        return [tuple(map(Q,self.s['vehicles'][i]['position_m'] if loc<0 else self.s['tasks'][loc]['position_m'])) for i,loc in enumerate(state[1])]
    def bound(self,state):
        mask,_,now,I=state; s=self.s; cap=self.end
        if Q(s['hover_w'])>0: cap=min([cap]+[(b*3600-Q(s['move_w_per_m_s2'])*v)/Q(s['hover_w']) for b,v in zip(self.budgets,I,strict=True)])
        dp={0:now}; n=len(s['tasks'])
        for sub in range(1<<n):
            if sub not in dp: continue
            for j,t in enumerate(s['tasks']):
                if (mask|sub)&(1<<j) or not self.eligible[j]: continue
                finish=max(dp[sub],Q(t['arrival_s']))+Q(t['service_s'])
                if finish<=min(cap,Q(t['deadline_s'])):
                    key=sub|(1<<j)
                    if key not in dp or finish<dp[key]: dp[key]=finish
        self.work['relaxation_labels']+=len(dp)
        return {'upper_count':mask.bit_count()+max(v.bit_count() for v in dp),
            'effective_time_cap_s':cap,'relaxation_labels':len(dp),'relaxation_sha256':record.digest([[k,dp[k]] for k in sorted(dp)])}
    def route(self,state,ti,vi):
        key=state[1],ti,vi
        if key in self.cache: return self.cache[key]
        if len(self.cache)>=self.p['maximum_route_queries_per_case']: raise RouteBudget()
        positions=self.positions(state); world=self.source.world(self.s,positions,vi,self.s['tasks'][ti]['position_m'])
        r=self.road.route(world,0,vi,self.points,self.neighbors,self.work)
        entry={'scenario_id':self.s['id'],'spacing_m':str(self.spacing),'locations':list(state[1]),'task_index':ti,'vehicle_index':vi,'route':r}
        index=len(self.catalogue); self.catalogue.append(entry); self.cache[key]=index
        return index
    def action(self,state,ti,vi):
        mask,locs,now,I=state; s=self.s; task=s['tasks'][ti]; vehicle=s['vehicles'][vi]
        start=max(now,Q(task['arrival_s'])); earliest=start+Q(task['service_s']); ri=-1; reason=0; child=None; arrival=None
        if task['payload'] not in vehicle['payloads']: reason=1
        elif not self.eligible[ti]: reason=2
        elif earliest>min(Q(task['deadline_s']),self.end): reason=3
        elif any(e>b for e,b in zip(self.source.energy(s,earliest,I),self.budgets,strict=True)): reason=6
        else:
            ri=self.route(state,ti,vi); route=self.catalogue[ri]['route']
            if not route['reachable']: reason=4
            else:
                world=self.source.world(s,self.positions(state),vi,task['position_m'])
                duration,delta=self.api.travel(world,route,self.points+[self.positions(state)[vi],tuple(map(Q,task['position_m']))],self.p)
                arrival=start+duration; finish=arrival+Q(task['service_s']); trial=list(I); trial[vi]+=delta
                if finish>min(Q(task['deadline_s']),self.end): reason=5
                elif any(e>b for e,b in zip(self.source.energy(s,finish,trial),self.budgets,strict=True)): reason=6
                else:
                    positions=list(locs); positions[vi]=ti; child=(mask|(1<<ti),tuple(positions),finish,tuple(trial))
        return [ti,vi,ri,reason],child,{'start_s':start,'arrival_s':arrival,'finish_s':child[2] if child else None}
    def witness(self,sequence):
        state=self.root; events=[]
        for ti,vi in sequence:
            if state[0]&(1<<ti): raise ValueError('duplicate task in witness')
            attempt,child,times=self.action(state,ti,vi)
            if child is None: raise ValueError('infeasible incumbent sequence')
            events.append({'task_index':ti,'vehicle_index':vi,'route_index':attempt[2],**times}); state=child
        positions=self.positions(state); energy=self.source.energy(self.s,state[2],state[3]); done={e['task_index']:e for e in events}
        return {'sequence':sequence,'events':events,'completed_count':state[0].bit_count(),'state':state,
            'status':'COMPLETE' if len(done)==len(self.s['tasks']) else 'PARTIAL','prefix_end_s':state[2],
            'completion_time_s':state[2] if len(done)==len(self.s['tasks']) else None,
            'tasks':[{'task_index':i,'vehicle_index':done[i]['vehicle_index'] if i in done else None,'finish_s':done[i]['finish_s'] if i in done else None} for i in range(len(self.s['tasks']))],
            'vehicles':[{'vehicle_index':i,'position_m':positions[i],'speed_squared_integral_m2_s':state[3][i],
                'energy_wh':energy[i],'usable_to_reserve_wh':self.budgets[i]} for i in range(len(energy))]}
def solve(context,seed):
    best=list(seed); best_count=len(best); expanded=0; status='PARENT_REFERENCE'
    def walk(state,sequence):
        nonlocal best,best_count,expanded,status
        count=state[0].bit_count()
        if count>best_count: best,best_count,status=list(sequence),count,'NEW_SEARCH'
        bound=context.bound(state); node={'state':state,'bound':bound}
        if bound['upper_count']<=best_count: return {**node,'kind':'BOUND','certified_upper':bound['upper_count']}
        if expanded>=context.p['maximum_expanded_states_per_case']: return {**node,'kind':'OPEN','reason':'STATE_BUDGET','certified_upper':bound['upper_count']}
        expanded+=1; candidates=[]
        try:
            for ti in range(len(context.s['tasks'])):
                if state[0]&(1<<ti): continue
                for vi in range(len(context.s['vehicles'])):
                    row,child,_=context.action(state,ti,vi); candidates.append((row,child))
        except RouteBudget:
            return {**node,'kind':'OPEN','reason':'ROUTE_BUDGET','certified_upper':bound['upper_count']}
        children={}; order=sorted((i for i,(_,child) in enumerate(candidates) if child is not None),key=lambda i:(candidates[i][1][2],candidates[i][0][:2]))
        for i in order:
            row,child=candidates[i]; children[i]=walk(child,sequence+[(row[0],row[1])])
            if bound['upper_count']<=best_count: return {**node,'kind':'BOUND','certified_upper':bound['upper_count']}
        upper=max([count]+[v['certified_upper'] for v in children.values()])
        return {**node,'kind':'BRANCH','certified_upper':upper,'actions':[{'attempt':row,'child':children.get(i)} for i,(row,_) in enumerate(candidates)]}
    tree=walk(context.root,[]); witness=context.witness(best); upper=tree['certified_upper']
    if not best_count<=upper<=len(context.s['tasks']): raise ValueError('count certificate contradiction')
    return {'attained_count':best_count,'certified_upper_count':upper,'count_gap':upper-best_count,
        'count_status':'EXACT_FINITE_FAMILY_OPTIMUM' if upper==best_count else 'BOUND_GAP_OPEN',
        'witness_origin':status,'witness':witness,'search_expanded_states':expanded,'source_route_queries':len(context.cache),
        'primary_work':dict(context.work)},tree
