"""Endpoint travel lower bounds and a forward serial scheduling relaxation."""
from fractions import Fraction as Q


def ticks(d2, speed, acceleration, limit):
    """Smallest quarter tick satisfying both direct cubic inequalities."""
    d2, speed, acceleration = map(Q, (d2, speed, acceleration))
    if d2 < 0 or speed <= 0 or acceleration <= 0:
        raise ValueError('invalid distance or limits')
    def admits(k):
        return 36*d2 <= speed*speed*k*k and 9216*d2 <= acceleration*acceleration*k**4
    if not admits(limit):
        raise ValueError('endpoint tick cap')
    low, high = 0, limit
    while low < high:
        middle = (low+high)//2
        if admits(middle):
            high = middle
        else:
            low = middle+1
    return low


def jobs(s, limit):
    out = []
    for j, task in enumerate(s['tasks']):
        origins = [('vehicle', i, v['position_m']) for i, v in enumerate(s['vehicles']) if task['payload'] in v['payloads']]
        compatible = bool(origins)
        if compatible:
            origins += [('task', i, t['position_m']) for i, t in enumerate(s['tasks']) if i != j]
        rows = []
        target = tuple(map(Q, task['position_m']))
        for kind, index, position in origins:
            delta = [a-b for a, b in zip(target, map(Q, position), strict=True)]
            d2 = sum(v*v for v in delta)
            rows.append({'kind': kind, 'index': index, 'distance_squared_m2': d2,
                         'minimum_endpoint_ticks': ticks(d2, s['speed_m_s'], s['accel_m_s2'], limit)})
        minimum = min((r['minimum_endpoint_ticks'] for r in rows), default=None)
        out.append({'task_index': j, 'payload_available': compatible, 'origins': rows,
                    'minimum_travel_s': None if minimum is None else Q(minimum, 4),
                    'processing_lower_s': None if minimum is None else Q(minimum, 4)+Q(task['service_s'])})
    return out


def relaxation(s, job_rows):
    cutoff = min([Q(s['horizon_s'])]+[Q(x) for x in [s['faults']['localization_loss_s']] if x is not None])
    budgets = [Q(s['capacity_wh'])*(Q(v['soc'])-Q(.15)) for v in s['vehicles']]
    if Q(s['hover_w']) > 0:
        cutoff = min([cutoff]+[b*3600/Q(s['hover_w']) for b in budgets])
    if cutoff < 0:
        raise ValueError('invalid initial reserve')
    n = len(s['tasks'])
    dp = {0: Q(0)}
    for mask in range(1 << n):
        if mask not in dp:
            continue
        for j, task in enumerate(s['tasks']):
            if mask & (1 << j) or not job_rows[j]['payload_available']:
                continue
            finish = max(dp[mask], Q(task['arrival_s']))+job_rows[j]['processing_lower_s']
            if finish <= min(cutoff, Q(task['deadline_s'])):
                child = mask | (1 << j)
                if child not in dp or finish < dp[child]:
                    dp[child] = finish
    return {'effective_time_cap_s': cutoff,
            'total_processing_lower_s': sum(row['processing_lower_s'] for row in job_rows) if all(r['payload_available'] for r in job_rows) else None,
            'upper_count': max(mask.bit_count() for mask in dp),
            'feasible_subset_count': len(dp), 'subset_finish_s': [dp.get(mask) for mask in range(1 << n)]}
