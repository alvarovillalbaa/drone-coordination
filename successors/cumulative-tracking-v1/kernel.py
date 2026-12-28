"""Cumulative and local radii with the pinned owner Bernstein certifier."""
from fractions import Fraction as Q
import importlib.util
from pathlib import Path
import source

path = Path(__file__).resolve().parents[1]/'tracking-tube-v1/tubes.py'
spec = importlib.util.spec_from_file_location('_cumulative_bernstein', path)
tubes = importlib.util.module_from_spec(spec); spec.loader.exec_module(tubes)


def radius(card, t0, dt, active, domain):
    if t0 < 0 or dt <= 0 or active not in (0, 1, 2) or domain not in ('local', 'cumulative'):
        raise ValueError('radius domain')
    p, v, a = tubes.card_values(card)
    if domain == 'local':
        return 2*p, active*v*dt, active*a*dt*dt/2
    return 2*p+2*v*t0+a*t0*t0, 2*v*dt+2*a*t0*dt, a*dt*dt


def bounds(curve):
    return source.cm.curve_bounds(curve)


def lower(first, second):
    return source.cm.box_lower_squared(first, second)


def squared(first, second):
    q = source.cm.squared_distance(first, second)
    return tuple(q+[Q(0)]*(5-len(q)))


def polynomial(q, threshold, r):
    return tubes.polynomial(q, threshold, r)


def classify(q, protocol):
    return tubes.classify(q, protocol['maximum_depth_per_polynomial'], protocol['maximum_nodes_per_polynomial'])
