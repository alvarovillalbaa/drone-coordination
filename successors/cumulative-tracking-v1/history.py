"""Bounded rational full-time discrepancy witnesses, separately checked in audit."""
from fractions import Fraction as Q
from math import isqrt


def construct(relative, time, threshold, card, precisions):
    p, v, a = (Q(card[key]) for key in ('position', 'velocity', 'acceleration'))
    q = sum(x*x for x in relative); radius = 2*p+2*v*time+a*time*time
    if q >= (threshold+radius)**2:
        raise ValueError('strict overlap needed for history construction')
    if q < threshold*threshold:
        scale = Q(0)
    elif radius*radius >= q:
        scale = 1/radius
    else:
        scale = None
        for bits in precisions:
            denominator = 2**bits; floor = isqrt(q.numerator*denominator**2//q.denominator)
            upper = Q(floor, denominator)
            if upper*upper < q:
                upper += Q(1, denominator)
            candidate = 1/upper
            if (1-radius*candidate)**2*q < threshold*threshold:
                scale = candidate; break
        if scale is None:
            raise ValueError('registered rational history precision budget')
    if scale < 0 or scale*scale*q > 1 or (1-radius*scale)**2*q >= threshold*threshold:
        raise ValueError('history norm or contact check')
    # Vehicle0 has minus sign, vehicle1 plus. Same constants for the entire horizon.
    direction = [scale*x for x in relative]
    return {'relative_position_m_exact': list(map(str, relative)), 'global_time_s_exact': str(time),
            'direction_exact': list(map(str, direction)), 'direction_norm_squared_exact': str(scale*scale*q),
            'initial_position_error_vehicle0_m_exact': [str(-p*x) for x in direction],
            'initial_velocity_error_vehicle0_m_s_exact': [str(-v*x) for x in direction],
            'constant_acceleration_error_vehicle0_m_s2_exact': [str(-a*x) for x in direction],
            'vehicle1_errors_are_negatives': True, 'actual_pair_distance_squared_m2_exact': str((1-radius*scale)**2*q),
            'same_error_coefficients_for_whole_horizon': True, 'nominal_stops_do_not_reset_discrepancy': True,
            'total_acceleration_speed_geofence_and_controller_constraints_reimposed': False}
