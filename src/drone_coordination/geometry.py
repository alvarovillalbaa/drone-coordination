"""Local ENU horizontal geometry, grid routes and continuous swept distances."""
import heapq
import math


def distance(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def segment_box(a, b, box, pad=0):
    lo, hi = 0., 1.
    for k in range(2):
        d = b[k] - a[k]
        lower, upper = box[k] - pad, box[k + 2] + pad
        if abs(d) < 1e-14:
            if not lower <= a[k] <= upper:
                return False
        else:
            x, y = (lower - a[k]) / d, (upper - a[k]) / d
            lo, hi = max(lo, min(x, y)), min(hi, max(x, y))
            if lo > hi:
                return False
    return True


def clear(a, b, scenario, pad=0.6):
    size = scenario["size_m"]
    return (all(pad <= p[k] <= size - pad for p in (a, b) for k in range(2))
            and not any(segment_box(a, b, box, pad) for box in scenario["obstacles_m"]))


def route(a, b, scenario):
    """Deterministic four-neighbour A* with exact segment checks at endpoints."""
    if clear(a, b, scenario):
        return [list(b)]
    cell = scenario["cell_m"]
    count = int(scenario["size_m"] / cell)
    nodes = [(i, j) for i in range(count) for j in range(count)]
    def point(n):
        return ((n[0] + .5) * cell, (n[1] + .5) * cell)
    starts = sorted(nodes, key=lambda n: (distance(a, point(n)), n))
    start = next((n for n in starts if clear(a, point(n), scenario)), None)
    goals = sorted(nodes, key=lambda n: (distance(b, point(n)), n))
    end = next((n for n in goals if clear(point(n), b, scenario)), None)
    if start is None or end is None:
        return None
    queue, cost, parent = [(0, start)], {start: 0}, {}
    while queue:
        _, n = heapq.heappop(queue)
        if n == end:
            path = [list(b), list(point(end))]
            while n != start:
                n = parent[n]
                path.append(list(point(n)))
            return list(reversed(path))
        for di, dj in ((-1, 0), (0, -1), (0, 1), (1, 0)):
            nxt = (n[0] + di, n[1] + dj)
            if not (0 <= nxt[0] < count and 0 <= nxt[1] < count):
                continue
            nc = cost[n] + 1
            if nc < cost.get(nxt, math.inf) and clear(point(n), point(nxt), scenario):
                cost[nxt], parent[nxt] = nc, n
                h = abs(nxt[0] - end[0]) + abs(nxt[1] - end[1])
                heapq.heappush(queue, (nc + h, nxt))
    return None


def swept_distance(a, b, c, d):
    r = (a[0] - c[0], a[1] - c[1])
    v = (b[0] - a[0] - d[0] + c[0], b[1] - a[1] - d[1] + c[1])
    vv = v[0] ** 2 + v[1] ** 2
    t = max(0., min(1., -(r[0] * v[0] + r[1] * v[1]) / vv)) if vv else 0
    return math.hypot(r[0] + t * v[0], r[1] + t * v[1])


def nearby_pairs(old, new, radius):
    """Conservative broad phase: overlapping swept AABBs expanded by radius."""
    buckets, pairs = {}, set()
    cell = max(4., radius * 2)
    for i, (a, b) in enumerate(zip(old, new)):
        x0, x1 = math.floor((min(a[0], b[0]) - radius) / cell), math.floor((max(a[0], b[0]) + radius) / cell)
        y0, y1 = math.floor((min(a[1], b[1]) - radius) / cell), math.floor((max(a[1], b[1]) + radius) / cell)
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                key = x, y
                for j in buckets.get(key, ()):
                    pairs.add((j, i))
                buckets.setdefault(key, []).append(i)
    return sorted(pairs)
