"""Kernel-free geometry check: Monte-Carlo point membership of a Part's
operations (Extrusion / Lathe of line / arc / circle sketches, read from
the operation objects and their sketch-plane frames), so the closed-form
volume_mm3() is checked against the geometry actually built, and each
operation is checked to act on material (a cut that removes nothing, or an
addition overlapping existing material, is a placement bug).

Independent of the closed-form bookkeeping: it only reads the DAG
operations. Arcs are polygonised (720 points per circle), which biases
volumes by < 0.01 %."""

import math

import numpy as np


def fv(x):
    return float(getattr(x, "value", x))


def quat_rot(q):
    w, x, y, z = q
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ])


def frame_tf(f):
    R, t = np.eye(3), np.zeros(3)
    chain = []
    while f is not None:
        chain.append(f)
        f = getattr(f, "top_frame", None)
    for fr in reversed(chain):
        Rl = quat_rot([float(v) for v in fr.quaternion])
        tl = np.array([float(v) for v in fr.position])
        t = R @ tl + t
        R = R @ Rl
    return R, t


def circle3(p1, p2, p3):
    (x1, y1), (x2, y2), (x3, y3) = p1, p2, p3
    d = 2 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    ux = ((x1**2 + y1**2) * (y2 - y3) + (x2**2 + y2**2) * (y3 - y1) + (x3**2 + y3**2) * (y1 - y2)) / d
    uy = ((x1**2 + y1**2) * (x3 - x2) + (x2**2 + y2**2) * (x1 - x3) + (x3**2 + y3**2) * (x2 - x1)) / d
    return ux, uy


def shape_polys(shape, n=720):
    name = type(shape).__name__
    if name == "Circle":
        c = shape.center
        cx, cy, r = fv(c.x), fv(c.y), fv(shape.radius)
        a = np.linspace(0, 2 * math.pi, n, endpoint=False)
        return [np.c_[cx + r * np.cos(a), cy + r * np.sin(a)]]
    pts = []
    for pr in shape.primitives:
        k = type(pr).__name__
        if k == "Line":
            pts.append((fv(pr.p1.x), fv(pr.p1.y)))
        elif k == "Arc":
            s = (fv(pr.p1.x), fv(pr.p1.y))
            m = (fv(pr.p2.x), fv(pr.p2.y))
            e = (fv(pr.p3.x), fv(pr.p3.y))
            cx, cy = circle3(s, m, e)
            r = math.hypot(s[0] - cx, s[1] - cy)
            a0 = math.atan2(s[1] - cy, s[0] - cx)
            am = math.atan2(m[1] - cy, m[0] - cx)
            a1 = math.atan2(e[1] - cy, e[0] - cx)
            sw = (a1 - a0) % (2 * math.pi)
            if (am - a0) % (2 * math.pi) > sw:
                sw -= 2 * math.pi
            for i in range(n // 4):
                a = a0 + sw * i / (n // 4)
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        else:
            raise TypeError(k)
    return [np.array(pts)]


def in_poly(P, poly):
    x, y = P[:, 0], P[:, 1]
    inside = np.zeros(len(P), bool)
    xs, ys = poly[:, 0], poly[:, 1]
    xe, ye = np.roll(xs, -1), np.roll(ys, -1)
    for x0, y0, x1, y1 in zip(xs, ys, xe, ye):
        cond = (y0 > y) != (y1 > y)
        with np.errstate(divide="ignore", invalid="ignore"):
            xi = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
        inside ^= cond & (x < xi)
    return inside


def op_sketch(op):
    sh = op.shape[0] if isinstance(op.shape, list) else op.shape
    if type(sh).__name__ == "Circle":
        return sh.center.sketch
    return sh.primitives[0].p1.sketch


def op_fn(op):
    """Membership function and a part-frame bounding box of the op region."""
    sk = op_sketch(op)
    R, t = frame_tf(sk.plane.frame)
    shapes = op.shape if isinstance(op.shape, list) else [op.shape]
    polys = [p for s in shapes for p in shape_polys(s)]
    kind = type(op).__name__
    if kind == "Extrusion":
        z0, z1 = sorted((fv(op.start), fv(op.end)))

        def f(X):
            L = (X - t) @ R
            m = (L[:, 2] >= z0) & (L[:, 2] <= z1)
            res = np.zeros(len(X), bool)
            for p in polys:
                res |= in_poly(L[:, :2], p)
            return m & res

        allp = np.vstack(polys)
        lo, hi = allp.min(0), allp.max(0)
        corners = np.array([[a, b, c] for a in (lo[0], hi[0]) for b in (lo[1], hi[1]) for c in (z0, z1)])
    else:
        line = op.axis.line
        a0 = np.array([fv(line.p1.x), fv(line.p1.y)])
        a1 = np.array([fv(line.p2.x), fv(line.p2.y)])
        ax = (a1 - a0) / np.linalg.norm(a1 - a0)
        perp = np.array([ax[1], -ax[0]])
        poly = polys[0]
        rr = (poly - a0) @ perp
        if rr.mean() < 0:
            perp = -perp
            rr = -rr
        zz = (poly - a0) @ ax
        prof = np.c_[rr, zz]

        def f(X):
            L = (X - t) @ R
            q = L[:, :2] - a0
            z = q @ ax
            r = np.hypot(q @ perp, L[:, 2])
            return in_poly(np.c_[r, z], prof)

        rmax = rr.max()
        corners = []
        for zz_ in (zz.min(), zz.max()):
            for s1 in (-rmax, rmax):
                for s2 in (-rmax, rmax):
                    p2 = a0 + ax * zz_ + perp * s1
                    corners.append([p2[0], p2[1], s2])
        corners = np.array(corners)
    W = corners @ R.T + t
    return f, W.min(0), W.max(0)


def verify(part, n=400_000, per_op=4_000, seed=0):
    """(mc_volume, sigma, [(op index, "cut" | "add", region mm3,
    fraction of the region that held material before the op)])."""
    rng = np.random.default_rng(seed)
    ops = []
    for op in part.operations:
        k = type(op).__name__
        if k not in ("Extrusion", "Lathe"):
            raise TypeError(k)
        f, lo, hi = op_fn(op)
        ops.append((f, lo, hi, fv(op.cut)))

    def member(X, upto=None):
        m = np.zeros(len(X), bool)
        for f, lo, hi, cut in ops[:upto]:
            box = np.all((X >= lo - 1e-9) & (X <= hi + 1e-9), axis=1)
            idx = np.where(box)[0]
            if len(idx) == 0:
                continue
            r = f(X[idx])
            if cut:
                m[idx[r]] = False
            else:
                m[idx[r]] = True
        return m

    adds = [o for o in ops if not o[3]]
    lo = np.min([o[1] for o in adds], 0)
    hi = np.max([o[2] for o in adds], 0)
    V = np.prod(hi - lo)
    X = lo + (hi - lo) * rng.random((n, 3))
    frac = member(X).mean()
    vol = frac * V
    err = V * math.sqrt(frac * (1 - frac) / n)
    report = []
    for i, (f, olo, ohi, cut) in enumerate(ops):
        Y = olo + (ohi - olo) * rng.random((per_op, 3))
        inside = f(Y)
        if inside.sum() == 0:
            report.append((i, "cut" if cut else "add", 0.0, 0.0))
            continue
        before = member(Y[inside], upto=i)
        vop = inside.mean() * np.prod(ohi - olo)
        report.append((i, "cut" if cut else "add", vop, before.mean()))
    return vol, err, report
