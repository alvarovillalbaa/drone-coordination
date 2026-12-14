"""Separate convolution and critical-point minimum audit of exact polynomials."""
from fractions import Fraction as F


def bounds(curve):
    output = []
    for axis in range(2):
        p, v, a = [part[axis] for part in curve]
        times = [F(0), F(1)]
        if a != 0:
            stationary = -v / (2 * a)
            if 0 < stationary < 1:
                times.append(stationary)
        values = [p + t * (v + t * a) for t in times]
        output.append((min(values), max(values)))
    return output


def polynomial(first, second, card, dt, active_count, threshold):
    result = [F(0)] * 5
    for axis in range(2):
        relative = [first[j][axis] - second[j][axis] for j in range(3)]
        for power in range(5):
            result[power] += sum((relative[j] * relative[power - j]
                                 for j in range(3) if 0 <= power - j < 3), F(0))
    p, v, a = [F(card[key]) for key in ('position', 'velocity', 'acceleration')]
    radius = [threshold + 2 * p, active_count * v * dt,
              F(active_count, 2) * a * dt ** 2]
    for power in range(5):
        result[power] -= sum((radius[j] * radius[power - j]
                             for j in range(3) if 0 <= power - j < 3), F(0))
    return tuple(result)


def evaluate(coefficients, time):
    return sum((value * time ** j for j, value in enumerate(coefficients)), F(0))


def check(coefficients, primary, cm):
    if primary['status'] == 'BALL_OVERLAP':
        witness = F(primary['witness_u'])
        if not 0 <= witness <= 1 or evaluate(coefficients, witness) >= 0:
            raise ValueError('invalid exact overlap witness')
        return 'EXACT_WITNESS_CONFIRMED'
    derivative = [j * coefficients[j] for j in range(1, len(coefficients))]
    cells = [(F(0), F(0)), (F(1), F(1)), *cm.root_brackets(derivative)]
    lower = min(cm.interval_value(coefficients, a, b)[0] for a, b in cells)
    upper = min(evaluate(coefficients, u) for a, b in cells for u in (a, b, (a + b) / 2))
    if primary['status'] == 'ROBUST_CLEAR':
        if upper < 0:
            raise ValueError('independent negative point contradicts clearance')
        return 'STURM_CLEAR_CONFIRMED' if lower >= 0 else 'INDEPENDENT_CLEAR_UNRESOLVED'
    return 'PRIMARY_INDETERMINATE_RETAINED'

