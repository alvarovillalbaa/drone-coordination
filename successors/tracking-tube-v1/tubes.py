"""Exact rational continuous ball-clearance certificates, without flight decisions."""
from fractions import Fraction as F
from math import comb


def card_values(card):
    values = tuple(F(card[key]) for key in ('position', 'velocity', 'acceleration'))
    if any(value < 0 for value in values):
        raise ValueError('nonnegative discrepancy bounds required')
    return values


def radius(card, dt, active_count):
    if dt <= 0 or active_count not in (0, 1, 2):
        raise ValueError('positive interval and bounded active count required')
    p, v, a = card_values(card)
    return (2 * p, active_count * v * dt, active_count * a * dt * dt / 2)


def polynomial(squared_distance, threshold, combined_radius):
    if threshold <= 0 or any(x < 0 for x in combined_radius):
        raise ValueError('positive threshold and nonnegative radius required')
    r = [threshold + combined_radius[0], *combined_radius[1:]]
    out = list(squared_distance) + [F(0)] * (5 - len(squared_distance))
    for i, x in enumerate(r):
        for j, y in enumerate(r):
            out[i + j] -= x * y
    return tuple(out)


def evaluate(coefficients, time):
    value = F(0)
    for coefficient in reversed(coefficients):
        value = value * time + coefficient
    return value


def bernstein(coefficients):
    n = len(coefficients) - 1
    return tuple(sum((coefficients[j] * F(comb(k, j), comb(n, j))
                      for j in range(k + 1)), F(0)) for k in range(n + 1))


def split(coefficients):
    levels = [tuple(coefficients)]
    while len(levels[-1]) > 1:
        previous = levels[-1]
        levels.append(tuple((a + b) / 2 for a, b in zip(previous, previous[1:])))
    return tuple(level[0] for level in levels), tuple(level[-1] for level in reversed(levels))


def classify(coefficients, maximum_depth=64, maximum_nodes=8192):
    if not coefficients or len(coefficients) > 5:
        raise ValueError('nonempty degree-at-most-four polynomial required')
    if type(maximum_depth) is not int or maximum_depth < 0 or type(maximum_nodes) is not int or maximum_nodes < 1:
        raise ValueError('positive bounded certificate resources required')
    for u in (F(0), F(1)):
        if evaluate(coefficients, u) < 0:
            return {'status': 'BALL_OVERLAP', 'witness_u': str(u), 'nodes': 0}
    pending = [(bernstein(coefficients), F(0), F(1), 0)]
    nodes = 0; unresolved = False
    while pending:
        if nodes >= maximum_nodes:
            unresolved = True
            break
        values, left, right, depth = pending.pop(); nodes += 1
        if min(values) >= 0:
            continue
        mid = (left + right) / 2
        if evaluate(coefficients, mid) < 0:
            return {'status': 'BALL_OVERLAP', 'witness_u': str(mid), 'nodes': nodes}
        if depth >= maximum_depth:
            unresolved = True
            continue
        first, second = split(values)
        pending.extend([(second, mid, right, depth + 1), (first, left, mid, depth + 1)])
    return {'status': 'INDETERMINATE' if unresolved else 'ROBUST_CLEAR', 'nodes': nodes}

