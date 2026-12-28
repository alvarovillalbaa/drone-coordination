"""Additional, model-conditional pair measurement; never changes flight decisions.

Finite binary-float inputs become exact rational polynomial coefficients. Sturm
counts isolate all distinct roots, including even-multiplicity threshold roots.
Bounds describe this low-order model, not sensor or physical-flight uncertainty.
"""
from fractions import Fraction as F
import math

VERSION = "ae04-continuous-motion/1.0.0"
ROOT_WIDTH = F(1, 2 ** 40)
MAX_DEPTH = 256
MAX_INTERVALS = 8192


class UnsupportedNumerics(ValueError):
    pass


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("expected finite numeric model input")
    try:
        finite = math.isfinite(value)
    except OverflowError as exc:
        raise ValueError("model input exceeds finite float domain") from exc
    if not finite:
        raise ValueError("expected finite numeric model input")
    return F(value)


def vector(value):
    if not isinstance(value, (tuple, list)) or len(value) != 2:
        raise ValueError("expected two dimensional vector")
    return tuple(number(x) for x in value)


def trim(p):
    p = list(p)
    while p and p[-1] == 0:
        p.pop()
    return p


def evaluate(p, x):
    value = F(0)
    for c in reversed(p):
        value = value * x + c
    return value


def derivative(p):
    return trim([i * p[i] for i in range(1, len(p))])


def divide(a, b):
    a, b = trim(a), trim(b)
    if not b:
        raise ZeroDivisionError("zero polynomial")
    q = [F(0)] * max(0, len(a) - len(b) + 1)
    while a and len(a) >= len(b):
        shift = len(a) - len(b)
        factor = a[-1] / b[-1]
        q[shift] = factor
        for i, c in enumerate(b):
            a[i + shift] -= factor * c
        a = trim(a)
    return trim(q), a


def monic(p):
    p = trim(p)
    return [c / p[-1] for c in p] if p else []


def square_free(p):
    a, b = trim(p), derivative(p)
    while b:
        a, b = b, divide(a, b)[1]
    q, remainder = divide(p, monic(a))
    if remainder:
        raise UnsupportedNumerics("nonzero exact square-free remainder")
    return monic(q)


def root_brackets(polynomial):
    """Disjoint rational enclosures of every distinct root strictly in (0,1)."""
    original = trim(polynomial)
    if len(original) <= 1:
        return []
    p = square_free(original)
    if len(p) == 2:
        root = -p[0] / p[1]
        return [(root, root)] if 0 < root < 1 else []
    sturm = [p, derivative(p)]
    while sturm[-1]:
        remainder = divide(sturm[-2], sturm[-1])[1]
        if not remainder:
            break
        remainder = [-c for c in remainder]
        # Positive scaling preserves signs and limits intermediate integer size.
        scale = abs(remainder[-1])
        sturm.append([c / scale for c in remainder])

    def variations(x):
        signs = [1 if value > 0 else -1 for item in sturm if (value := evaluate(item, x))]
        return sum(a != b for a, b in zip(signs, signs[1:]))

    def count(a, b):
        # At a simple root, ignoring zero signs gives the right-hand limit.
        return variations(a) - variations(b) - int(evaluate(p, b) == 0)

    pending = [(F(0), F(1), 0)]
    roots, visited = [], 0
    while pending:
        a, b, depth = pending.pop()
        visited += 1
        if visited > MAX_INTERVALS or depth > MAX_DEPTH:
            raise UnsupportedNumerics("root isolation resource bound exceeded")
        n = count(a, b)
        if n == 0:
            continue
        if n < 0:
            raise UnsupportedNumerics("invalid Sturm count")
        if n == 1 and b - a <= ROOT_WIDTH:
            roots.append((a, b))
            continue
        mid = (a + b) / 2
        if evaluate(p, mid) == 0:
            roots.append((mid, mid))
        pending.extend(((mid, b, depth + 1), (a, mid, depth + 1)))
    return sorted(roots)


def interval_value(p, a, b):
    lo = hi = F(0)
    for c in reversed(p):
        products = [lo * a, lo * b, hi * a, hi * b]
        lo, hi = min(products) + c, max(products) + c
    return lo, hi


def dot(a, b):
    return sum((x * y for x, y in zip(a, b)), F(0))


def squared_distance(a, b):
    r, v, c = [tuple(x - y for x, y in zip(i, j)) for i, j in zip(a, b)]
    return trim([dot(r, r), 2 * dot(r, v), dot(v, v) + 2 * dot(r, c),
                 2 * dot(v, c), dot(c, c)])


def minimum_squared(q):
    candidates = [(F(0), F(0)), (F(1), F(1)), *root_brackets(derivative(q))]
    bounds = [(max(F(0), interval_value(q, a, b)[0]),
               min(evaluate(q, a), evaluate(q, b), evaluate(q, (a + b) / 2)))
              for a, b in candidates]
    return min(x[0] for x in bounds), min(x[1] for x in bounds)


def strict_duration(q, threshold, dt):
    g = list(q) or [F(0)]
    g[0] -= threshold * threshold
    g = trim(g)
    if len(g) <= 1:
        value = dt if g and g[0] < 0 else F(0)
        return value, value
    roots = root_brackets(g)
    lower, uncertain, previous = F(0), F(0), F(0)
    for a, b in [*roots, (F(1), F(1))]:
        if a > previous and evaluate(g, (previous + a) / 2) < 0:
            lower += a - previous
        uncertain += b - a
        previous = b
    return lower * dt, min(F(1), lower + uncertain) * dt


def outward(value, direction):
    try:
        result = float(value)
    except OverflowError as exc:
        raise UnsupportedNumerics("bound exceeds finite float output domain") from exc
    if not math.isfinite(result):
        raise UnsupportedNumerics("bound exceeds finite float output domain")
    if F(result) == value:
        return result
    return math.nextafter(result, -math.inf if direction < 0 else math.inf)


def sqrt_outward(value, direction):
    if value < 0:
        raise ValueError("negative squared distance")
    if value == 0:
        return 0.
    # Scale before float conversion: a finite distance can have a squared value
    # outside the float exponent range. Bound even subnormal adjustments.
    exponent = (value.numerator.bit_length() - value.denominator.bit_length()) // 2
    scaled = value / (F(2) ** (2 * exponent))
    try:
        result = math.ldexp(math.sqrt(float(scaled)), exponent)
    except OverflowError as exc:
        raise UnsupportedNumerics("distance exceeds finite float output domain") from exc
    for _ in range(8):
        if not math.isfinite(result):
            raise UnsupportedNumerics("distance exceeds finite float output domain")
        if (F(result) ** 2 <= value if direction < 0 else F(result) ** 2 >= value):
            return max(0., result)
        result = math.nextafter(result, -math.inf if direction < 0 else math.inf)
    raise UnsupportedNumerics("sqrt enclosure adjustment bound exceeded")


def measure_pair(a, b, thresholds, dt):
    dt = number(dt)
    if dt <= 0:
        raise ValueError("positive interval duration required")
    thresholds = {name: number(value) for name, value in thresholds.items()}
    if not thresholds or any(x <= 0 for x in thresholds.values()):
        raise ValueError("positive named thresholds required")
    q = squared_distance(a, b)
    lo, hi = minimum_squared(q)
    result = {"minimum_distance_m_lower": sqrt_outward(lo, -1),
              "minimum_distance_m_upper": sqrt_outward(hi, 1), "thresholds": {}}
    for name, threshold in thresholds.items():
        low_time, high_time = strict_duration(q, threshold, dt)
        result["thresholds"][name] = {
            "status": "violation" if hi < threshold ** 2 else "clear" if lo >= threshold ** 2 else "indeterminate",
            "duration_s_lower": outward(low_time, -1), "duration_s_upper": outward(high_time, 1)}
    return result


def motion_curve(p0, v0, p1, v1, dt, wind, mode, acceleration):
    """Validate a source interval before constructing its rational curve."""
    p0, v0, p1, v1, wind = map(vector, (p0, v0, p1, v1, wind))
    dt, acceleration = number(dt), number(acceleration)
    if dt <= 0 or acceleration <= 0:
        raise ValueError("positive dt and acceleration required")
    if mode not in ("active", "landed_localization_loss", "landed_low_battery"):
        raise ValueError("unsupported source mode")
    if mode != "active":
        if p1 != p0 or any(v1):
            raise ValueError("stopped source state moved")
        return p0, (F(0), F(0)), (F(0), F(0))
    b = tuple((v + w) * dt for v, w in zip(v0, wind))
    c = tuple((end - start) * dt / 2 for start, end in zip(v0, v1))
    if any(abs(float(start + linear + quadratic - end)) > 1e-9
           for start, linear, quadratic, end in zip(p0, b, c, p1)):
        raise ValueError("source endpoint differs from quadratic motion")
    if math.hypot(*(float(x - y) for x, y in zip(v1, v0))) > float(acceleration * dt) + 1e-9:
        raise ValueError("source acceleration bound exceeded")
    return p0, b, c


def curve_bounds(curve):
    axes = []
    for p, b, c in zip(*curve):
        values = [p, p + b + c]
        if c and 0 < (u := -b / (2 * c)) < 1:
            values.append(p + b * u + c * u * u)
        axes.append((min(values), max(values)))
    return axes


def box_lower_squared(a, b):
    return sum((max(F(0), x[0] - y[1], y[0] - x[1]) ** 2
                for x, y in zip(a, b)), F(0))
