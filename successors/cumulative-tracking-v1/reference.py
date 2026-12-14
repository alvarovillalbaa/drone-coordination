"""Independent convolution, interpolated radii and Sturm clearance checks."""
from fractions import Fraction as Q
from math import comb
import source


def radius(card, t0, dt, active, domain):
    p, v, a = (Q(card[key]) for key in ('position', 'velocity', 'acceleration'))
    if min(p, v, a, t0) < 0 or dt <= 0 or active not in (0, 1, 2) or domain not in ('local', 'cumulative'):
        raise ValueError('independent radius domain')
    def value(u):
        t = t0+dt*u
        return 2*p+active*(v*dt*u+a*(dt*u)**2/2) if domain == 'local' else 2*(p+v*t+a*t*t/2)
    b0, bm, b1 = value(Q(0)), value(Q(1, 2)), value(Q(1))
    c2 = 2*(b1+b0-2*bm)
    return b0, b1-b0-c2, c2


def bounds(curve):
    out = []
    for axis in range(2):
        p, v, a = (item[axis] for item in curve); points = [Q(0), Q(1)]
        if a and 0 < -v/(2*a) < 1:
            points.append(-v/(2*a))
        values = [p+v*u+a*u*u for u in points]; out.append((min(values), max(values)))
    return out


def lower(first, second):
    return sum(max(Q(0), max(a[0], b[0])-min(a[1], b[1]))**2 for a, b in zip(first, second))


def squared(first, second):
    out = [Q(0)]*5
    for axis in range(2):
        d = [first[i][axis]-second[i][axis] for i in range(3)]
        for power in range(5):
            out[power] += sum(d[j]*d[power-j] for j in range(3) if 0 <= power-j < 3)
    return tuple(out)


def polynomial(q, threshold, r):
    c = (threshold+r[0], *r[1:])
    return tuple(q[i]-sum(c[j]*c[i-j] for j in range(3) if 0 <= i-j < 3) for i in range(5))


def evaluate(q, u):
    return sum(x*u**i for i, x in enumerate(q))


def classify(q, protocol):
    # Reconstruct the registered certificate-selection traversal for exact digest replay.
    # Verification below uses derivative roots, not this Bernstein cover.
    for u in (Q(0), Q(1)):
        if evaluate(q, u) < 0:
            return {'status': 'BALL_OVERLAP', 'witness_u': str(u), 'nodes': 0}
    initial = tuple(sum(q[j]*Q(comb(k, j), comb(4, j)) for j in range(k+1)) for k in range(5))
    pending = [(initial, Q(0), Q(1), 0)]; nodes = 0; unresolved = False
    while pending:
        if nodes >= protocol['maximum_nodes_per_polynomial']:
            unresolved = True; break
        values, lo, hi, depth = pending.pop(); nodes += 1
        if all(v >= 0 for v in values):
            continue
        mid = (lo+hi)/2
        if evaluate(q, mid) < 0:
            return {'status': 'BALL_OVERLAP', 'witness_u': str(mid), 'nodes': nodes}
        if depth >= protocol['maximum_depth_per_polynomial']:
            unresolved = True; continue
        level = values; left = [level[0]]; right = [level[-1]]
        while len(level) > 1:
            level = tuple((level[i]+level[i+1])/2 for i in range(len(level)-1)); left.append(level[0]); right.append(level[-1])
        pending.extend(((tuple(reversed(right)), mid, hi, depth+1), (tuple(left), lo, mid, depth+1)))
    return {'status': 'INDETERMINATE' if unresolved else 'ROBUST_CLEAR', 'nodes': nodes}


def verify_polynomial(q, result):
    if result['status'] == 'BALL_OVERLAP':
        u = Q(result['witness_u'])
        if not 0 <= u <= 1 or evaluate(q, u) >= 0:
            raise ValueError('independent exact negative witness')
        return 'exact_overlap_witnesses'
    cells = [(Q(0), Q(0)), (Q(1), Q(1)), *source.cm.root_brackets([i*q[i] for i in range(1, 5)])]
    lower_bound = min(source.cm.interval_value(q, a, b)[0] for a, b in cells)
    upper_bound = min(evaluate(q, u) for a, b in cells for u in (a, b, (a+b)/2))
    if result['status'] == 'ROBUST_CLEAR':
        if upper_bound < 0:
            raise ValueError('Sturm contradicts primary clearance')
        return 'Sturm_clearances' if lower_bound >= 0 else 'unresolved_Sturm_clearances'
    return 'primary_indeterminate_retained'


def verify_history(witness, relative, time, threshold, card):
    p, v, a = (Q(card[key]) for key in ('position', 'velocity', 'acceleration'))
    direction = list(map(Q, witness['direction_exact']))
    if list(map(Q, witness['relative_position_m_exact'])) != list(relative) or Q(witness['global_time_s_exact']) != time:
        raise ValueError('history anchor identity')
    norm = sum(x*x for x in direction)
    if norm != Q(witness['direction_norm_squared_exact']) or norm > 1:
        raise ValueError('history direction norm')
    ep, ev, ea = [list(map(Q, witness[k])) for k in ('initial_position_error_vehicle0_m_exact', 'initial_velocity_error_vehicle0_m_s_exact', 'constant_acceleration_error_vehicle0_m_s2_exact')]
    for vec, bound in ((ep, p), (ev, v), (ea, a)):
        if sum(x*x for x in vec) > bound*bound or vec != [-bound*x for x in direction]:
            raise ValueError('whole-time history coefficient bound')
    actual = [relative[i]+2*(ep[i]+time*ev[i]+time*time*ea[i]/2) for i in range(2)]
    distance = sum(x*x for x in actual)
    if distance != Q(witness['actual_pair_distance_squared_m2_exact']) or distance >= threshold*threshold:
        raise ValueError('attained strict threshold witness')
    for key in ('vehicle1_errors_are_negatives', 'same_error_coefficients_for_whole_horizon', 'nominal_stops_do_not_reset_discrepancy'):
        if witness[key] is not True:
            raise ValueError('history semantics')
    if witness['total_acceleration_speed_geofence_and_controller_constraints_reimposed'] is not False:
        raise ValueError('physical feasibility promoted')
