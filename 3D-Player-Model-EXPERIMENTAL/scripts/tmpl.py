"""Parametric skater template (body frame: x = player's right, y = up, z = forward; units = sprite pixels).

The body is one mesh in a rest pose, then skinned. UV stays on that rest pose.
A clavicle runs from the chest line to the shoulder. Equipment stays rigid.
"""
import math
import numpy as np
CL=['head','skin','torso','sleeve','glove','pants','sock','skate','stick']
C={n:i for i,n in enumerate(CL)}
# name, initial, sigma
PAR=[('hp',11,1.5),('zp',-1.5,1.5),('lean',35,12),('Lt',9,1.2),('y0',0,1.5),('tx',0,1),
     ('hy',3,1),('hz',1.5,1),('rh',3.2,.5),('ws',4.5,.8),('wh',2.5,.6),
     ('rxw',4,.7),('rzw',3,.7),('rxc',5,.7),('rzc',3.5,.7),
     ('Lua',5,.8),('Lfa',5,.8),('rua',2,.4),('rfa',1.7,.4),('rg',2,.4),
     ('Ra1',20,20),('Ra2',10,15),('Rf1',60,25),('Rf2',-20,20),
     ('La1',20,20),('La2',10,15),('Lf1',60,25),('Lf2',-20,20),
     ('Lth',5.5,.8),('Lsh',6,.8),('rth',2.8,.5),('rsh',2,.4),
     ('Rb1',40,15),('Rb2',12,10),('Rc1',-25,15),('Rc2',0,10),
     ('Lb1',40,15),('Lb2',12,10),('Lc1',-25,15),('Lc2',0,10),
     ('sA',5,3),('sB',15,3),('sa1',40,15),('sa2',-30,30),('sba',0,40),('sbl',4,1)]
NAMES=[p[0] for p in PAR];X0=np.array([p[1] for p in PAR],float);SIG=np.array([p[2] for p in PAR],float)
# Mesh radii. Glove, yoke, thigh and stick toe are the run-1 numbers.
# The shin scale is the v12 refit: bigger socks. On the live 18-frame scorer
# that was 0.5028 wrong-colour and 0.6401 IoU, against 0.5162 and 0.6321 for
# the run-1 shin. It does not reach the stored run-1 mean of 0.287 / 0.786.
GLOVE_ALONG = 1.3
YOKE_BACK = (0.7, 0.62, 0.55)
THIGH_SCALE = (1.02, 0.92)
SHIN_SCALE = (1.18, 1.02)
STICK_TOE = 1.0
MESHSEG=0     # >0: fixed number of points per ring (mesh export)
def unit(v): return v/max(1e-9,np.linalg.norm(v))
def _rot_map(src, dst):
    """Rotation taking unit vector src to unit vector dst."""
    v=np.cross(src, dst); c=float(np.dot(src, dst))
    if np.linalg.norm(v)<1e-8:
        return np.eye(3) if c>0 else np.diag([1.,-1.,-1.])
    vx=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]])
    return np.eye(3)+vx+vx@vx*(1.0/(1.0+c))
def head_at(neck, spine, hy, hz, lean):
    """Helmet continues the spine once the torso leaves upright. Upright keeps the old offset."""
    if abs(lean)<40:
        return neck+np.array([0., hy, hz])
    up=np.array([0., 1., 0.])
    perp=up-spine*float(np.dot(spine, up))
    if np.linalg.norm(perp)<0.25:
        perp=np.array([0., 0., 1.])-spine*float(np.dot(spine, np.array([0., 0., 1.])))
    perp=unit(perp)
    return neck+hy*spine+hz*perp
def limb(sgn,a1,a2):
    a1,a2=np.deg2rad(a1),np.deg2rad(a2);return np.array([sgn*np.sin(a2),-np.cos(a2)*np.cos(a1),np.cos(a2)*np.sin(a1)])
def _quads(nr, n, base=0):
    """Triangles for a stack of rings. Each ring has n vertices. Outward when the ring
    runs with the right-handed frame and the stack runs along the axis."""
    f = []
    for i in range(nr - 1):
        b0, b1 = base + i * n, base + (i + 1) * n
        for k in range(n):
            k2 = (k + 1) % n
            f.append((b0 + k, b1 + k, b1 + k2))
            f.append((b0 + k, b1 + k2, b0 + k2))
    return f


def _fan(center, ring, n, outward_along):
    """Close one end. outward_along > 0 means the tip is past the ring, toward +index."""
    f = []
    for k in range(n):
        k2 = (k + 1) % n
        if outward_along > 0:
            f.append((center, ring + k2, ring + k))
        else:
            f.append((center, ring + k, ring + k2))
    return f


def tube(A, B, ra, rb, ref, step=0.45, caps=(True, True), ez=None, sq=1.0, capk=1.0, nrings=0):
    """A capped tube of quads. Returns points, t, angle, and triangle indices.

    t is 0..1 along the bone and outside that in the caps. ang 0 is the front.
    Every ring has the same number of vertices, so the quads are a real mesh.
    """
    ax = B - A
    L = np.linalg.norm(ax)
    ax = ax / max(L, 1e-9)
    L = round(float(L), 2)
    side = unit(np.cross(ref, ax)) if ez is None else unit(np.asarray(ez, float))
    front = np.cross(ax, side)
    ra = np.atleast_1d(ra) * np.ones(2)
    rb = np.atleast_1d(rb) * np.ones(2)
    c0 = max(ra) * capk if caps[0] else 0
    c1 = max(rb) * capk if caps[1] else 0
    ss = -c0 + step / 2 + np.arange(max(1, int(round((c0 + L + c1) / step - 1e-6)))) * step
    if nrings:
        ss = np.linspace(0, L, nrings)
    n = MESHSEG or max(8, int(2 * np.pi * max(float(np.max(ra)), float(np.max(rb)), 0.4) / step))
    P, T, AN = [], [], []
    for s in ss:
        t = np.clip(s / max(L, 1e-9), 0, 1)
        r = ra + (rb - ra) * t
        k = 1.0
        if s < 0:
            k = np.sqrt(max(0, 1 - (s / max(c0, 1e-9)) ** 2))
        elif s > L:
            k = np.sqrt(max(0, 1 - ((s - L) / max(c1, 1e-9)) ** 2))
        rx, rz = r * k
        a = np.arange(n) * 2 * np.pi / n
        P.append(A + ax * s + np.outer(np.sign(np.sin(a)) * np.abs(np.sin(a)) ** sq * rx, side) + np.outer(np.sign(np.cos(a)) * np.abs(np.cos(a)) ** sq * rz, front))
        T.append(np.full(n, s / max(L, 1e-9)))
        AN.append(a)
    pts = np.concatenate(P)
    faces = _quads(len(ss), n)
    extra_p, extra_t, extra_a = [], [], []
    if caps[0] and c0 > 0:
        tip = len(pts) + len(extra_p)
        extra_p.append(A - ax * c0)
        extra_t.append(-c0 / max(L, 1e-9))
        extra_a.append(0.0)
        faces += _fan(tip, 0, n, -1)
    if caps[1] and c1 > 0:
        tip = len(pts) + len(extra_p)
        extra_p.append(B + ax * c1)
        extra_t.append(1.0 + c1 / max(L, 1e-9))
        extra_a.append(0.0)
        faces += _fan(tip, (len(ss) - 1) * n, n, 1)
    if extra_p:
        pts = np.vstack([pts, extra_p])
        tt = np.concatenate([np.concatenate(T), extra_t])
        aa = np.concatenate([np.concatenate(AN), extra_a])
    else:
        tt, aa = np.concatenate(T), np.concatenate(AN)
    return pts, tt, aa, np.asarray(faces, np.int32)


def ellipsoid(Cn, R, step=0.45):
    """A closed ellipsoid of quads, poles fanned. U is the unit-sphere coordinate."""
    R = np.asarray(R, float)
    nlat = max(4, int(np.pi * R.max() / step))
    nlon = MESHSEG or max(8, int(2 * np.pi * R.max() / step))
    lats = np.linspace(-np.pi / 2, np.pi / 2, nlat + 1)
    P = []
    # South pole, then one ring per latitude between the poles, then the north pole.
    P.append(np.array([[0.0, -1.0, 0.0]]))
    for la in lats[1:-1]:
        lo = np.arange(nlon) * 2 * np.pi / nlon
        P.append(np.stack([np.cos(la) * np.sin(lo), np.full(nlon, np.sin(la)), np.cos(la) * np.cos(lo)], 1))
    P.append(np.array([[0.0, 1.0, 0.0]]))
    U = np.concatenate(P)
    faces = _fan(0, 1, nlon, -1)
    faces += _quads(nlat - 1, nlon, base=1)
    north = 1 + (nlat - 1) * nlon
    faces += _fan(north, north - nlon, nlon, 1)
    return Cn + U * R, U, np.asarray(faces, np.int32)


def _remap(faces, keep):
    """Drop triangles that used a deleted vertex and renumber the rest."""
    keep = np.asarray(keep, bool)
    idx = np.full(len(keep), -1, np.int32)
    idx[keep] = np.arange(int(keep.sum()), dtype=np.int32)
    F = np.asarray(faces, np.int32)
    ok = keep[F[:, 0]] & keep[F[:, 1]] & keep[F[:, 2]]
    return idx[F[ok]]
# Joint limits, in degrees. The shoulder cone is the sleeve axis (shoulder to wrist):
# the arm fit refuses a new angle past 40°, and does not pull a pose that is already past it.
# SHOULDER_RAISE is how far the upper arm may lift from hanging down. Overhead is allowed.
CLAVICLE_DEG = 20.0
SHOULDER_CONE = 40.0
SHOULDER_RAISE = 170.0
ELBOW_DEG = 150.0
WRIST_DEG = 30.0
# The closed tubes were thinner than the sprite, so sleeve and waist rows missed.
# Joint positions stay put. Only the skin radii open.
FILL = 1.42
REACH = 2.6
SOCKET = 0.9
PINCHED = []
_SEG = {
    'spine': ('pelvis', 'neck'),
    'clavR': ('sternum', 'R shoulder'), 'clavL': ('sternum', 'L shoulder'),
    'upR': ('R shoulder', 'R elbow'), 'upL': ('L shoulder', 'L elbow'),
    'foR': ('R elbow', 'R wrist'), 'foL': ('L elbow', 'L wrist'),
    'thR': ('R hip', 'R knee'), 'thL': ('L hip', 'L knee'),
    'shR': ('R knee', 'R ankle'), 'shL': ('L knee', 'L ankle'),
    'head': ('neck', 'head'),
}
_LINKS = {
    'upR': (('R shoulder', 'clavR'), ('R elbow', 'foR')),
    'upL': (('L shoulder', 'clavL'), ('L elbow', 'foL')),
    'foR': (('R elbow', 'upR'),), 'foL': (('L elbow', 'upL'),),
    'clavR': (('R shoulder', 'upR'), ('sternum', 'spine')),
    'clavL': (('L shoulder', 'upL'), ('sternum', 'spine')),
    'thR': (('R hip', 'spine'), ('R knee', 'shR')),
    'thL': (('L hip', 'spine'), ('L knee', 'shL')),
    'shR': (('R knee', 'thR'),), 'shL': (('L knee', 'thL'),),
    'spine': (('R shoulder', 'clavR'), ('L shoulder', 'clavL'), ('R hip', 'thR'), ('L hip', 'thL')),
    'head': (),
}
_PAIRS = (
    ('R elbow', 'upR', 'foR'), ('L elbow', 'upL', 'foL'),
    ('R knee', 'thR', 'shR'), ('L knee', 'thL', 'shL'),
    ('R shoulder', 'clavR', 'upR'), ('L shoulder', 'clavL', 'upL'),
    ('R hip', 'spine', 'thR'), ('L hip', 'spine', 'thL'),
)


def _ang(a, b):
    c = float(np.clip(np.dot(unit(a), unit(b)), -1, 1))
    return math.degrees(math.acos(c))


def _limit_dir(v, axis, deg):
    """Swing `v` toward `axis` until the angle is at most `deg`."""
    v, axis = unit(v), unit(axis)
    ang = _ang(v, axis)
    if ang <= deg or ang < 1e-4:
        return v
    # Opposite vectors have no slerp plane. Bend off the axis by the limit.
    if ang > 175:
        perp = np.cross(axis, np.array([1., 0., 0.]))
        if np.linalg.norm(perp) < 0.2:
            perp = np.cross(axis, np.array([0., 0., 1.]))
        rad = math.radians(deg)
        return unit(axis * math.cos(rad) + unit(perp) * math.sin(rad))
    t = deg / ang
    rad = math.radians(ang)
    out = axis * math.sin((1 - t) * rad) + v * math.sin(t * rad)
    if np.linalg.norm(out) < 1e-6:
        return axis
    return unit(out)


def _primary(name):
    if name in ('torso', 'chest', 'yoke', 'hips', 'neck'):
        return 'spine'
    sd = 'R' if name.startswith('R') else 'L'
    if 'shoulder' in name:
        return 'clav' + sd
    if 'upper arm' in name:
        return 'up' + sd
    if 'forearm' in name:
        return 'fo' + sd
    if 'thigh' in name:
        return 'th' + sd
    if 'shin' in name:
        return 'sh' + sd
    return None


def _along(p, A, B):
    ab = np.asarray(B, float) - np.asarray(A, float)
    L = float(np.linalg.norm(ab))
    if L < 1e-8:
        return 0.0
    return float(np.dot(np.asarray(p, float) - A, ab) / L)


def _weights(p, bone, J):
    """Weight 1 along a bone. The socket and the far joint blend over a short run."""
    if bone not in _SEG:
        return ((bone, 1.0),)
    Aname, Bname = _SEG[bone]
    A, B = J[Aname], J[Bname]
    along = _along(p, A, B)
    L = float(np.linalg.norm(np.asarray(B, float) - A))
    best = None
    for jname, other in _LINKS.get(bone, ()):
        if jname == Aname:
            d = along if along > 0 else 0.0
        elif jname == Bname:
            d = (L - along) if along < L else 0.0
        else:
            d = float(np.linalg.norm(np.asarray(p, float) - J[jname]))
        if d < REACH and (best is None or d < best[0]):
            best = (d, other)
    if best is None:
        return ((bone, 1.0),)
    u = 1.0 - best[0] / REACH
    u = u * u * (3.0 - 2.0 * u)
    w = SOCKET * u
    return ((bone, 1.0 - w), (best[1], w))


def _frame(axis, limb):
    """Columns are the bone and the same side axis tube() used, so a weight of 1 lands on the posed tube."""
    ax = unit(np.asarray(axis, float))
    if limb:
        side = np.cross(np.array([0., 0., 1.]), ax)
        if np.linalg.norm(side) < 0.25:
            side = np.cross(np.array([1., 0., 0.]), ax)
        side = unit(side)
    else:
        side = np.array([1., 0., 0.])
        if np.linalg.norm(np.cross(ax, side)) < 0.25:
            side = np.array([0., 0., 1.])
    return np.stack([ax, side, np.cross(ax, side)], 1)


_LIMB = {'upR', 'upL', 'foR', 'foL', 'thR', 'thL', 'shR', 'shL'}


def _affine(A0, B0, A1, B1, limb):
    A0, B0 = np.asarray(A0, float), np.asarray(B0, float)
    A1, B1 = np.asarray(A1, float), np.asarray(B1, float)
    if np.allclose(A0, A1) and np.allclose(B0, B1):
        return np.eye(3), np.zeros(3)
    M0, M1 = _frame(B0 - A0, limb), _frame(B1 - A1, limb)
    X = M1 @ np.linalg.inv(M0)
    return X, A1 - X @ A0


def _ortho(axis):
    ax = unit(np.asarray(axis, float))
    ref = np.array([1., 0., 0.])
    side = ref - ax * float(np.dot(ax, ref))
    if np.linalg.norm(side) < 0.25:
        ref = np.array([0., 0., 1.])
        side = ref - ax * float(np.dot(ax, ref))
    side = unit(side)
    return np.stack([ax, side, np.cross(ax, side)], 1)


def _rigid(A0, B0, A1, B1):
    A0, A1 = np.asarray(A0, float), np.asarray(A1, float)
    R = _ortho(np.asarray(B1, float) - A1) @ _ortho(np.asarray(B0, float) - A0).T
    return R, A1 - R @ A0


def _qmul(a, b):
    aw, ax, ay, az = a
    bw, bx, by, bz = b
    return np.array([
        aw * bw - ax * bx - ay * by - az * bz,
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
    ])


def _qconj(q):
    return np.array([q[0], -q[1], -q[2], -q[3]])


def _quat(R):
    R = np.asarray(R, float)
    tr = float(np.trace(R))
    if tr > 0:
        s = math.sqrt(tr + 1.0) * 2
        q = np.array([0.25 * s, (R[2, 1] - R[1, 2]) / s, (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s])
    elif R[0, 0] >= R[1, 1] and R[0, 0] >= R[2, 2]:
        s = math.sqrt(max(1e-12, 1.0 + R[0, 0] - R[1, 1] - R[2, 2])) * 2
        q = np.array([(R[2, 1] - R[1, 2]) / s, 0.25 * s, (R[0, 1] + R[1, 0]) / s, (R[0, 2] + R[2, 0]) / s])
    elif R[1, 1] >= R[2, 2]:
        s = math.sqrt(max(1e-12, 1.0 + R[1, 1] - R[0, 0] - R[2, 2])) * 2
        q = np.array([(R[0, 2] - R[2, 0]) / s, (R[0, 1] + R[1, 0]) / s, 0.25 * s, (R[1, 2] + R[2, 1]) / s])
    else:
        s = math.sqrt(max(1e-12, 1.0 + R[2, 2] - R[0, 0] - R[1, 1])) * 2
        q = np.array([(R[1, 0] - R[0, 1]) / s, (R[0, 2] + R[2, 0]) / s, (R[1, 2] + R[2, 1]) / s, 0.25 * s])
    return q / np.linalg.norm(q)


def _dq_from(R, t):
    q = _quat(R)
    return q, 0.5 * _qmul(np.array([0.0, t[0], t[1], t[2]]), q)


def _dq_point(q, d, p):
    tt = 2.0 * _qmul(d, _qconj(q))
    rq = _qmul(_qmul(q, np.array([0.0, p[0], p[1], p[2]])), _qconj(q))
    return rq[1:] + tt[1:]


def _dq_blend(pairs, ws):
    q0 = pairs[0][0]
    qr, qd = np.zeros(4), np.zeros(4)
    for (q, d), w in zip(pairs, ws):
        if float(np.dot(q, q0)) < 0:
            q, d = -q, -d
        qr += w * q
        qd += w * d
    n = np.linalg.norm(qr)
    return qr / n, qd / n


def _radius(p, A, B):
    A, B = np.asarray(A, float), np.asarray(B, float)
    ab = B - A
    L2 = float(np.dot(ab, ab))
    if L2 < 1e-8:
        return float(np.linalg.norm(p - A))
    t = float(np.clip(np.dot(p - A, ab) / L2, 0, 1))
    return float(np.linalg.norm(p - (A + t * ab)))


def joints(x, stick=None):
    p = dict(zip(NAMES, x))
    for k in ('Lt', 'rh', 'ws', 'wh', 'rxw', 'rzw', 'rxc', 'rzc', 'Lua', 'Lfa', 'rua', 'rfa', 'rg', 'Lth', 'Lsh', 'rth', 'rsh', 'sbl'):
        p[k] = max(p[k], {'s': 2.0, 'L': 2.5}.get(k[0], 0.8))
    p['rua'] = max(p['rua'], 1.5); p['rfa'] = max(p['rfa'], 1.35); p['rg'] = max(p['rg'], 1.6)
    p['rsh'] = max(p['rsh'], 1.6); p['rth'] = max(p['rth'], 2.2); p['rzw'] = max(p['rzw'], 2.4)
    p['rzc'] = min(max(p['rzc'], p['rzw']), 3.2); p['rxw'] = max(p['rxw'], 0.85 * p['rxc'])
    p['sA'] = max(p['sA'], 0.5); p['sB'] = max(p['sB'], 3)
    # Ordinary hockey-player ratios, in head heights. The fit may move a length only inside the band.
    H = max(2.0 * p['rh'], 3.0)

    def band(k, lo, hi):
        p[k] = float(min(hi * H, max(lo * H, p[k])))

    band('hy', 0.42, 0.72)
    p['hz'] = float(min(0.28 * H, max(-0.22 * H, p['hz'])))
    band('Lt', 1.85, 2.55)
    band('Lua', 1.15, 1.45)
    band('Lfa', 1.00, 1.28)
    band('Lth', 1.40, 1.85)
    band('Lsh', 1.35, 1.80)
    band('ws', 0.62, 1.00)
    band('wh', 0.38, 0.72)
    J = {}; le = np.deg2rad(p['lean']); s = np.array([0, np.cos(le), np.sin(le)]); ex = np.array([1., 0, 0])
    O = np.array([p['tx'], p['y0'], 0]); J['pelvis'] = O + [0, p['hp'], p['zp']]; J['neck'] = J['pelvis'] + p['Lt'] * s; J['spine'] = s
    J['head'] = head_at(J['neck'], s, p['hy'], p['hz'], p['lean']); J['chest'] = J['pelvis'] + 0.65 * p['Lt'] * s; J['shline'] = J['neck'] - 1.6 * s
    # The clavicle starts on the chest line. It follows the arm, at most 20°.
    J['sternum'] = J['neck'] - 1.4 * s
    for sd, sg in (('R', 1), ('L', -1)):
        h = _limit_dir(limb(sg, p[sd + 'a1'], p[sd + 'a2']), np.array([0., -1., 0.]), SHOULDER_RAISE)
        clav = _swung(np.array([float(sg), 0., 0.]), h)
        J[sd + ' shoulder'] = J['sternum'] + p['ws'] * clav
        J[sd + ' elbow'] = J[sd + ' shoulder'] + p['Lua'] * h
        # Elbow is a hinge: the forearm stays within 150° of the upper arm.
        fd = _limit_dir(limb(sg, p[sd + 'f1'], p[sd + 'f2']), h, ELBOW_DEG)
        J[sd + ' wrist'] = J[sd + ' elbow'] + p['Lfa'] * fd
        # The hand stays within WRIST_DEG of the forearm. It lies on the forearm, so the bend is 0.
        # GLOVE_ALONG is how far past the wrist the glove centre sits, in forearm lengths.
        J[sd + ' glove'] = J[sd + ' wrist'] + GLOVE_ALONG * fd
        J[sd + ' hip'] = J['pelvis'] + sg * p['wh'] * ex
        J[sd + ' knee'] = J[sd + ' hip'] + p['Lth'] * limb(sg, p[sd + 'b1'], p[sd + 'b2'])
        J[sd + ' ankle'] = J[sd + ' knee'] + p['Lsh'] * limb(sg, p[sd + 'c1'], p[sd + 'c2'])
    a1, a2 = np.deg2rad(p['sa1']), np.deg2rad(p['sa2']); sd = np.array([np.cos(a1) * np.sin(a2), np.sin(a1), -np.cos(a1) * np.cos(a2)])
    J['stick heel'] = J['R glove'] - p['sB'] * sd; J['stick butt'] = J['R glove'] + p['sA'] * sd
    # The blade lies in the plane of the shaft and the spine, not in the horizontal plane.
    n = np.cross(s, np.array([1., 0, 0]))
    if np.linalg.norm(n) < 0.25: n = np.cross(s, np.array([0., 0, 1.]))
    n = unit(n); side = np.cross(n, sd)
    if np.linalg.norm(side) < 0.25: side = np.cross(np.array([0., 1., 0.]), sd)
    side = unit(side); b = np.deg2rad(p['sba'])
    # STICK_TOE is the fraction of the blade length. 1 puts the tip on the end of the blade.
    J['stick toe'] = J['stick heel'] + STICK_TOE * p['sbl'] * (np.cos(b) * side + np.sin(b) * sd)
    if stick:
        for k in ('heel', 'butt', 'toe'): J['stick ' + k] = np.asarray(stick[k], float)
    return J, p


def _swung(rest, aim):
    """Clavicle rest, swung toward the arm by at most CLAVICLE_DEG."""
    rest, aim = unit(rest), unit(aim)
    ang = _ang(rest, aim)
    if ang < 1e-3:
        return rest
    t = min(1.0, CLAVICLE_DEG / ang)
    rad = math.radians(ang)
    return unit(rest * math.sin((1 - t) * rad) + aim * math.sin(t * rad))


def _bind_x(x):
    """Same body, arms in an A-pose with a straight elbow, legs straight. UV comes from here."""
    z = np.array(x, float, copy=True)
    i = {n: k for k, n in enumerate(NAMES)}
    for sd in 'RL':
        z[i[sd + 'a1']] = 0.0
        z[i[sd + 'a2']] = 28.0
        z[i[sd + 'f1']] = 0.0
        z[i[sd + 'f2']] = 28.0
        z[i[sd + 'b1']] = z[i[sd + 'b2']] = 0.0
        z[i[sd + 'c1']] = z[i[sd + 'c2']] = 0.0
    return z


def _basis(ax):
    ax = unit(np.asarray(ax, float))
    side = np.cross(np.array([0., 0., 1.]), ax)
    if np.linalg.norm(side) < 0.3:
        side = np.cross(np.array([1., 0., 0.]), ax)
    side = unit(side)
    return side, unit(np.cross(ax, side))


def _body_mesh(J, p):
    """One closed skin. Head, neck, torso, arms and legs share the joint rings.

    The silhouette follows the turntable model: a short neck under the helmet,
    shoulders that are the torso, and limbs that leave the surface instead of
    poking through it. N is fixed so the bind pose and the animated pose match
    vertex for vertex.
    """
    N = 8
    P, F = [], []
    region, bone, tv, av, cl = [], [], [], [], []

    def add_ring(pts, reg, bn, t, ang, c):
        i0 = len(P)
        ang = np.asarray(ang, float)
        for k in range(len(pts)):
            P.append(np.asarray(pts[k], float))
            region.append(reg)
            bone.append(bn)
            tv.append(float(t))
            av.append(float(ang[k]))
            cl.append(int(c))
        return i0

    def circle(c, side, front, rx, rz):
        a = np.arange(N) * (2 * np.pi / N)
        pts = np.asarray(c, float) + np.outer(np.sin(a) * rx, side) + np.outer(np.cos(a) * rz, front)
        return pts, a

    def bridge_idx(a, b, n=N):
        for k in range(n):
            k2 = (k + 1) % n
            F.append((a + k, b + k, b + k2))
            F.append((a + k, b + k2, a + k2))

    def bridge_loop(loop, ring):
        n = len(loop)
        for k in range(n):
            k2 = (k + 1) % n
            F.append((loop[k], ring + k, ring + k2))
            F.append((loop[k], ring + k2, loop[k2]))

    def fan(center, ring, n=N, out=True):
        for k in range(n):
            k2 = (k + 1) % n
            F.append((center, ring + k2, ring + k) if out else (center, ring + k, ring + k2))

    def hole(a, b, seq):
        """Boundary of the removed panels. seq is the ring vertices of one side, including the far end."""
        top = [a + k for k in seq]
        bot = [b + k for k in reversed(seq)]
        return top + bot

    s = J['spine']
    side, front = _basis(s)
    # Hip, waist, chest, yoke, neck. Two rings per section so a hole can be cut.
    spec = [
        ('hips', 'spine', C['pants'], (p['wh'] + p['rth'] * 0.35, p['rzw'] * 0.82), 0.0),
        ('hips', 'spine', C['pants'], (p['wh'] + p['rth'] * 0.2, p['rzw'] * 0.9), 1.0),
        ('torso', 'spine', C['torso'], (p['rxw'], p['rzw']), 0.06),
        ('torso', 'spine', C['torso'], (p['rxw'], p['rzw']), 0.19),
        ('torso', 'spine', C['torso'], ((p['rxw'] + p['rxc']) * 0.5, (p['rzw'] + p['rzc']) * 0.5), 0.31),
        ('torso', 'spine', C['torso'], (p['rxc'] * 0.95, p['rzc'] * 0.95), 0.56),
        ('chest', 'spine', C['torso'], (p['rxc'], p['rzc']), 0.20),
        ('chest', 'spine', C['torso'], (max(p['ws'] * 0.72, p['rxc'] * 0.9), p['rzc'] * 0.82), 0.70),
        # YOKE_BACK is the back radius as a fraction of rzc, low ring to high ring.
        ('yoke', 'spine', C['torso'], (p['ws'] * 0.62, p['rzc'] * YOKE_BACK[0]), 0.16),
        ('yoke', 'spine', C['torso'], (p['ws'] * 0.55, p['rzc'] * YOKE_BACK[1]), 0.50),
        ('yoke', 'spine', C['torso'], (p['ws'] * 0.48, p['rzc'] * YOKE_BACK[2]), 0.83),
        ('neck', 'spine', C['skin'], (1.15, 1.05), 0.5),
    ]
    rings = []
    for i, (reg, bn, c, rad, t) in enumerate(spec):
        u = i / (len(spec) - 1)
        center = J['pelvis'] * (1 - u) + J['neck'] * u
        pts, ang = circle(center, side, front, rad[0], rad[1])
        rings.append(add_ring(pts, reg, bn, t, ang, c))
    # Quads, with holes where the limbs leave: legs in the hip, arms in the chest.
    cut = {0: (1, 2, 3, 5, 6, 7), 6: (1, 2, 3, 5, 6, 7)}
    for i in range(len(rings) - 1):
        skip = set(cut.get(i, ()))
        for k in range(N):
            if k in skip:
                continue
            a, b = rings[i], rings[i + 1]
            k2 = (k + 1) % N
            F.append((a + k, b + k, b + k2))
            F.append((a + k, b + k2, a + k2))
    # Close the pelvis. The neck stays open for the head.
    tip = add_ring([J['pelvis'] - 0.8 * s], 'hips', 'spine', 0.0, [0.0], C['pants'])
    fan(tip, rings[0], out=False)

    def limb_from(loop, joints_c, radii, reg, bn, c, nseg):
        """A tube whose first ring is `loop` (already on the body) and whose last ring is returned."""
        start = np.array([P[i] for i in loop])
        c0 = start.mean(0)
        end = np.asarray(joints_c[-1], float)
        direction = end - c0
        sd, fr = _basis(direction)
        # Spin the new rings so vertex 0 follows the first boundary vertex.
        aim = start[0] - c0
        prev_pts = start
        prev_idx = None
        last = None
        for sgm in range(1, nseg + 1):
            t = sgm / nseg
            if len(joints_c) == 2:
                center = (1 - t) * np.asarray(joints_c[0], float) + t * np.asarray(joints_c[1], float)
            else:
                center = (1 - t) * c0 + t * end
            r = radii[0] * (1 - t) + radii[1] * t
            pts, ang = circle(center, sd, fr, r, r * 0.82)
            delta = pts - center
            # Match vertex 0 to the boundary vertex's direction around the bone.
            bdir = prev_pts[0] - (prev_pts.mean(0) if sgm == 1 else center)
            if np.linalg.norm(bdir) > 1e-6 and np.linalg.norm(delta[0]) > 1e-6:
                # roll to the closest vertex, then the rest follow
                score = delta @ unit(bdir)
                roll = int(np.argmax(score))
                pts = np.roll(pts, -roll, axis=0)
                ang = np.roll(ang, -roll)
            idx = add_ring(pts, reg, bn, (sgm - 0.5) / nseg, ang, c)
            if sgm == 1:
                bridge_loop(loop, idx)
            else:
                bridge_idx(prev_idx, idx)
            prev_idx = idx
            prev_pts = pts
            last = idx
        return last

    right = hole(rings[0], rings[1], (1, 2, 3, 4))
    left = hole(rings[0], rings[1], (5, 6, 7, 0))
    for sd, loop in (('R', right), ('L', left)):
        knee = limb_from(loop, (J[sd + ' hip'], J[sd + ' knee']),
                         (p['rth'] * THIGH_SCALE[0], p['rth'] * THIGH_SCALE[1]),
                         sd + ' thigh', 'th' + sd, C['pants'], 6)
        ankle = limb_from([knee + k for k in range(N)], (J[sd + ' knee'], J[sd + ' ankle']),
                          (p['rsh'] * SHIN_SCALE[0], p['rsh'] * SHIN_SCALE[1]),
                          sd + ' shin', 'sh' + sd, C['sock'], 4)
        cap = add_ring([J[sd + ' ankle'] + 0.35 * unit(J[sd + ' ankle'] - J[sd + ' knee'])],
                       sd + ' shin', 'sh' + sd, 1.05, [0.0], C['sock'])
        fan(cap, ankle, out=True)

    right = hole(rings[6], rings[7], (1, 2, 3, 4))
    left = hole(rings[6], rings[7], (5, 6, 7, 0))
    wrists = {}
    for sd, loop in (('R', right), ('L', left)):
        elbow = limb_from(loop, (J[sd + ' shoulder'], J[sd + ' elbow']), (p['rua'], p['rua'] * 0.92),
                          sd + ' upper arm', 'up' + sd, C['sleeve'], 4)
        wrist = limb_from([elbow + k for k in range(N)], (J[sd + ' elbow'], J[sd + ' wrist']),
                          (p['rua'] * 0.92, p['rfa']), sd + ' forearm', 'fo' + sd, C['sleeve'], 6)
        cap = add_ring([J[sd + ' wrist'] + 0.3 * unit(J[sd + ' wrist'] - J[sd + ' elbow'])],
                       sd + ' forearm', 'fo' + sd, 1.05, [0.0], C['sleeve'])
        fan(cap, wrist, out=True)
        wrists[sd] = J[sd + ' wrist']

    # Helmet continues the neck ring. The face is painted on the front; the shell stays closed.
    neck_i = rings[-1]
    neck_pts = np.array([P[neck_i + k] for k in range(N)])
    up = unit(J['head'] - neck_pts.mean(0))
    hs, hf = _basis(up)
    head_c = J['head']
    prev = neck_i
    for i, (t, rad) in enumerate(((0.35, p['rh'] * 0.85), (0.7, p['rh'] * 1.05), (1.05, p['rh'] * 0.72))):
        center = neck_pts.mean(0) * (1 - t / 1.4) + (head_c + up * p['rh'] * 0.15) * (t / 1.4)
        pts, ang = circle(center, hs, hf, rad, rad * 0.78)
        idx = add_ring(pts, 'head', 'head', t - 0.5, ang, C['head'])
        bridge_idx(prev, idx)
        prev = idx
    pole = add_ring([head_c + up * p['rh'] * 0.95], 'head', 'head', 0.9, [0.0], C['head'])
    fan(pole, prev, out=True)

    pts = np.asarray(P, float)
    faces = np.asarray(F, np.int32)
    cls = np.asarray(cl, np.int16)
    ang = np.asarray(av, float)
    tt = np.asarray(tv, float)
    reg = np.asarray(region)
    face = (reg == 'head') & (np.abs(np.arctan2(np.sin(ang), np.cos(ang))) < 1.05) & (tt < 0.15)
    cls[face] = C['skin']
    return dict(name='body', cls=cls, pts=pts, t=tt, ang=ang, faces=faces, region=reg,
                bone=np.asarray(bone), keep_nrm=True)


def _geom(J, p, step, with_stick):
    # Upright sprites are wider than the closed tubes. A lying body is already
    # as wide as the sprite, and opening it again blows the silhouette out.
    scale = FILL if abs(float(p.get('lean', 0.0))) < 35.0 else 1.0
    for k in ('rua', 'rfa', 'rg', 'rth', 'rsh', 'rxw', 'rzw', 'rxc', 'rzc', 'rh', 'ws', 'wh'):
        p[k] = float(p[k]) * scale
    ex = np.array([1., 0, 0]); ez = np.array([0., 0, 1.]); s = J['spine']; out = []

    def add(name, cls, pts, t, ang, faces):
        out.append(dict(name=name, cls=np.full(len(pts), cls) if np.isscalar(cls) else cls, pts=pts, t=t, ang=ang, faces=np.asarray(faces, np.int32)))

    out.append(_body_mesh(J, p))
    for sd in 'RL':
        fd = unit(J[sd + ' glove'] - J[sd + ' wrist'])
        palm = np.cross(fd, np.array([0., 1., 0.]))
        if np.linalg.norm(palm) < 0.3:
            palm = np.cross(fd, ex)
        palm = unit(palm)
        # The cuff starts up the forearm and is wider than the sleeve, so it
        # sits over the forearm end. The hand is in front of the wrist.
        P, T, A, F = tube(J[sd + ' wrist'] - 1.15 * fd, J[sd + ' wrist'] + 2.05 * fd,
                          (p['rfa'] + 0.45, p['rfa'] * 0.72), (1.15, 0.62), None, step,
                          caps=(True, True), ez=palm, sq=0.42, capk=0.45)
        add(sd + ' glove', C['glove'], P, T, A, F)
        shin = unit(J[sd + ' ankle'] - J[sd + ' knee'])
        # The boot hangs off the ankle, not inside the shin. Upright keeps the blade on the ice.
        if abs(p['lean']) >= 45:
            down = np.array([0., -1., 0.]) - shin * float(np.dot(np.array([0., -1., 0.]), shin))
            down = unit(down) if np.linalg.norm(down) > 0.3 else np.array([0., 0., 1.])
            heel = J[sd + ' ankle'] + 0.2 * shin + 0.35 * down
            toe = J[sd + ' ankle'] + 3.2 * shin + 0.55 * down
            b0 = J[sd + ' ankle'] + 0.4 * shin + 1.7 * down
            b1 = J[sd + ' ankle'] + 2.8 * shin + 1.7 * down
            bez = unit(np.cross(toe - heel, down)) if np.linalg.norm(np.cross(toe - heel, down)) > 1e-6 else ex
        else:
            heel = J[sd + ' ankle'] + np.array([0, -0.9, -1.6])
            toe = J[sd + ' ankle'] + np.array([0, -0.9, 3.2])
            b0 = J[sd + ' ankle'] + np.array([0, -2.6, -1.5]); b1 = b0 + np.array([0, 0, 5.4]); bez = ex
        # Boot, then a short holder down to the blade.
        Pb, Tb, Ab, Fb = tube(heel, toe, (1.45, 1.2), (1.05, 0.9), None, step, caps=(True, True), ez=bez, sq=0.4, capk=0.5)
        # A ring on the sole carries the six blade colours. The boot stays the size the sprite sees.
        if len(Tb):
            Tb = np.array(Tb, copy=True)
            Tb[np.argsort(Tb)[:8]] = -0.2
        hold = unit(b0 - (heel + toe) * 0.5) if np.linalg.norm(b0 - (heel + toe) * 0.5) > 1e-6 else np.array([0., -1., 0.])
        mid = (heel + toe) * 0.5
        Ph, Th, Ah, Fh = tube(mid, mid + 1.15 * hold, (0.35, 0.45), (0.28, 0.3), None, step, caps=(False, False), ez=bez)
        add(sd + ' skate', C['skate'], np.concatenate([Pb, Ph]), np.concatenate([Tb, Th]), np.concatenate([Ab, Ah]), np.vstack([Fb, Fh + len(Pb)]))
        P, T, A, F = tube(b0, b1, (.22, .28), (.18, .22), None, step, caps=(False, False), ez=bez); add(sd + ' blade', C['skate'], P, T, A, F)
    if with_stick:
        P, T, A, F = tube(J['stick heel'], J['stick butt'], .2, .2, ez, step, caps=(False, False)); add('stick shaft', C['stick'], P, T, A, F)
        P, T, A, F = tube(J['stick heel'], J['stick toe'], (.2, .7), (.2, .7), None, step, caps=(False, False), ez=unit(np.cross(J['stick toe'] - J['stick heel'], [0, 1., 0]))); add('stick blade', C['stick'], P, T, A, F)
    return out


def _skin(parts, bind, J, Jb):
    """Move the rest-pose body with the bones. UV (t, ang) stays on the rest pose."""
    global PINCHED
    aff, rig = {}, {}
    for bone, (a, b) in _SEG.items():
        aff[bone] = _affine(Jb[a], Jb[b], J[a], J[b], bone in _LIMB)
        rig[bone] = _rigid(Jb[a], Jb[b], J[a], J[b])
    by = {}
    for q in bind:
        by.setdefault(q['name'], []).append(q)
    seen = {}
    recs = []
    for q in parts:
        if q.get('bone') is not None and q['name'] in by:
            i = seen.get(q['name'], 0)
            seen[q['name']] = i + 1
            bq = by[q['name']][i]
            rest = np.asarray(bq['pts'], float)
            outp = np.empty_like(rest)
            bones, wts = [], []
            for k, pnt in enumerate(rest):
                ww = _weights(pnt, str(bq['bone'][k]), Jb)
                acc = np.zeros(3)
                bs, ws = [], []
                for bn, w in ww:
                    X, t = aff[bn]
                    acc += w * (X @ pnt + t)
                    bs.append(bn)
                    ws.append(w)
                outp[k] = acc
                bones.append(tuple(bs))
                wts.append(tuple(ws))
            recs.append((q, bq, outp, bones, wts, rest))
            continue
        bone = _primary(q['name'])
        if bone is None or q['name'] not in by:
            continue
        i = seen.get(q['name'], 0)
        seen[q['name']] = i + 1
        group = by[q['name']]
        if i >= len(group) or len(group[i]['pts']) != len(q['pts']):
            continue
        bq = group[i]
        rest = np.asarray(bq['pts'], float)
        out = np.empty_like(rest)
        bones, wts = [], []
        for k, pnt in enumerate(rest):
            ww = _weights(pnt, bone, Jb)
            acc = np.zeros(3)
            bs, ws = [], []
            for bn, w in ww:
                X, t = aff[bn]
                acc += w * (X @ pnt + t)
                bs.append(bn); ws.append(w)
            out[k] = acc
            bones.append(tuple(bs)); wts.append(tuple(ws))
        recs.append((q, bq, out, bones, wts, rest))
    use = set()
    for jname, b0, b1 in _PAIRS:
        ratios = []
        ha, ta = _SEG[b0]
        for q, bq, out, bones, wts, rest in recs:
            for k, (bs, ws) in enumerate(zip(bones, wts)):
                if b0 not in bs or b1 not in bs or min(ws) <= 0.05:
                    continue
                rr = _radius(rest[k], Jb[ha], Jb[ta])
                if rr < 0.35:
                    continue
                ratios.append(_radius(out[k], J[ha], J[ta]) / rr)
        if len(ratios) >= 8 and float(np.median(ratios)) < 0.78:
            use.add((b0, b1))
    PINCHED = [name for name, a, b in _PAIRS if (a, b) in use]
    for q, bq, out, bones, wts, rest in recs:
        for k, (bs, ws) in enumerate(zip(bones, wts)):
            pair = bs if len(bs) == 2 else None
            if pair is None or (pair not in use and (pair[1], pair[0]) not in use):
                continue
            dqs = [_dq_from(*rig[bn]) for bn in bs]
            qr, qd = _dq_blend(dqs, ws)
            out[k] = _dq_point(qr, qd, rest[k])
        q['rest'] = np.array(rest, copy=True)
        q['pts'] = out
        q['t'] = np.array(bq['t'], copy=True)
        q['ang'] = np.array(bq['ang'], copy=True)


def build(x, step=0.45, stick=None):
    """Parts of one skinned body, plus rigid equipment. t and ang are the rest pose."""
    x = np.asarray(x, float)
    J, p = joints(x, stick)
    parts = _geom(J, p, step, True)
    Jb, pb = joints(_bind_x(x), None)
    _skin(parts, _geom(Jb, pb, step, False), J, Jb)
    return parts, J, p


def _cycle(ang, colors):
    colors = np.asarray(colors, np.int16)
    k = len(colors)
    slot = np.floor(np.mod(ang, 2 * math.pi) / (2 * math.pi) * k).astype(int) % k
    return colors[slot]


def _coloured(name, cls, pts, t, ang, colors, faces):
    """A rigid piece with its own colours. Not run through the skater band painter."""
    cols = _cycle(ang, colors)
    n = len(pts)
    return dict(name=name, cls=np.full(n, cls), pts=pts, t=t, ang=ang, faces=np.asarray(faces, np.int32),
                iL=cols, iM=cols, iD=cols, step=np.ones(n, np.int16),
                row=np.zeros(n, np.int16), u=np.mod(ang, 2 * math.pi) / (2 * math.pi),
                v=np.clip(t, 0, 1), ellipsoid=False, nbands=1,
                nrm=np.zeros((n, 3)))


_FUHR = {}
MASK_ZONES = (189, 185, 186, 184, 187, 164, 0, 188)
# Abdul's goalie sheet stores 95 PC zone indices (goalie10). The Fuhr RGB
# sheets do not: their nearest palette slots are not these zones.
# Boxes are inclusive, from sprite-textures/v2_38x32/goalie10/g10tex.py.
_GEAR_PNG = 'sprite-textures/v2_38x32/goalie10/goalie_texture_v2_indexed.png'
_GEAR_BOX = {
    'blocker': (0, 0, 9, 6),
    'mask': (12, 0, 20, 7),
    'pad': (0, 9, 12, 22),
    'catcher': (15, 10, 22, 21),
}


def _pal_act():
    if 'act' not in _FUHR:
        import os
        here = os.path.dirname(os.path.abspath(__file__))
        repo = os.path.dirname(os.path.dirname(here))
        raw = np.frombuffer(open(os.path.join(repo, 'NHL-exclusive-sprites-PC-colors', 'abdul', 'act', 'abdul_palette_complete.act'), 'rb').read()[:768], np.uint8)
        _FUHR['act'] = raw.reshape(256, 3).astype(int)
        _FUHR['repo'] = repo
    return _FUHR['act']


def _tex(path):
    if path not in _FUHR:
        import os
        from PIL import Image
        _pal_act()
        im = np.asarray(Image.open(os.path.join(_FUHR['repo'], path)).convert('RGB')).astype(int)
        pal = _pal_act()
        d = ((im.reshape(-1, 1, 3) - pal[None]) ** 2).sum(2)
        _FUHR[path] = d.argmin(1).reshape(im.shape[:2]).astype(np.int16)
    return _FUHR[path]


def _sample(idx, u, v):
    h, w = idx.shape
    x = np.clip((np.mod(np.asarray(u, float), 1) * (w - 1)).astype(int), 0, w - 1)
    y = np.clip(((1 - np.clip(np.asarray(v, float), 0, 1)) * (h - 1)).astype(int), 0, h - 1)
    return idx[y, x]


def _snap(cols, allow):
    pal = _pal_act()
    allow = np.asarray(allow, int)
    d = ((pal[np.asarray(cols, int)][:, None, :] - pal[allow][None, :, :]) ** 2).sum(2)
    return allow[d.argmin(1)].astype(np.int16)


def _paint_tex(q, path, allow=None, crop=None):
    idx = _tex(path)
    if crop is not None:
        idx = idx[crop[0]:crop[1], crop[2]:crop[3]]
    u = np.mod(q['ang'], 2 * np.pi) / (2 * np.pi)
    col = _sample(idx, u, np.clip(q['t'], 0, 1))
    if allow is not None:
        col = _snap(col, allow)
    col = np.asarray(col, np.int16)
    for k in ('iL', 'iM', 'iD'):
        q[k] = col
    q['step'] = np.ones(len(col), np.int16)


def _paint_tex_idx(q, idx):
    """Sample a sheet that is already 95 PC palette indices."""
    u = np.mod(q['ang'], 2 * np.pi) / (2 * np.pi)
    col = _sample(idx, u, np.clip(q['t'], 0, 1)).astype(np.int16)
    # 255 is the sheet's empty cell, not a colour.
    col = np.where(col == 255, q['iL'], col)
    for k in ('iL', 'iM', 'iD'):
        q[k] = col
    q['step'] = np.ones(len(col), np.int16)


def _write_cols(q, mask, col):
    col = np.asarray(col, np.int16)
    for k in ('iL', 'iM', 'iD'):
        q[k][mask] = col
    q['step'][mask] = 1


def _gear(name):
    """One piece of the zone-index goalie sheet, as palette indices."""
    if 'gear' not in _FUHR:
        import os
        from PIL import Image
        _pal_act()
        im = np.array(Image.open(os.path.join(_FUHR['repo'], _GEAR_PNG)))
        out = {}
        for key, (x0, y0, x1, y1) in _GEAR_BOX.items():
            out[key] = im[y0:y1 + 1, x0:x1 + 1].astype(np.int16)
        _FUHR['gear'] = out
    return _FUHR['gear'][name]


def dress_goalie(parts):
    """Goalie chest stays on the jersey zones. The mask reads the zone-index sheet.

    Arms and pants keep their straight stripe bands. The green pant stripe
    (178, 179) is the skater's, so on a goalie it becomes the magenta pants.
    """
    mask_tex = _gear('mask')
    jersey = (165, 166, 167)
    yoke_cols = (165, 166, 167, 161, 162, 163, 186)
    for q in parts:
        if q.get('region') is None or 'iL' not in q:
            continue
        reg = np.asarray(q['region'])
        ang = np.asarray(q['ang'], float)
        t = np.asarray(q['t'], float)
        u = np.mod(ang, 2 * np.pi) / (2 * np.pi)
        v = np.clip(t, 0, 1)
        body = np.isin(reg, ['torso', 'chest'])
        if body.any():
            col = np.array(q['iL'][body], copy=True)
            bad = ~np.isin(col, jersey)
            col[bad] = np.int16(166)
            _write_cols(q, body, col)
        yoke = reg == 'yoke'
        if yoke.any():
            col = np.array(q['iL'][yoke], copy=True)
            bad = ~np.isin(col, yoke_cols)
            col[bad] = np.int16(166)
            _write_cols(q, yoke, col)
        # The pad covers the shin. Sock stripes would show green beside the black pad.
        leg = np.array(['shin' in str(r) for r in reg])
        if leg.any():
            _write_cols(q, leg, np.full(int(leg.sum()), 0, np.int16))
        # The skater pant stripe is green. The goalie pants are the magenta zones.
        thigh = np.array(['thigh' in str(r) for r in reg])
        if thigh.any():
            col = np.array(q['iL'][thigh], copy=True)
            col[np.isin(col, (178, 179))] = np.int16(180)
            _write_cols(q, thigh, col)
        head = np.isin(reg, ['head', 'neck'])
        if not head.any():
            continue
        aa = np.arctan2(np.sin(ang), np.cos(ang))
        uu = np.clip(0.5 + aa / 2.2, 0, 1)
        pts = np.asarray(q['pts'], float)
        ys = pts[:, 1]
        span = float(ys.max() - ys.min()) or 1.0
        vv = np.clip((ys.max() - ys) / span, 0, 1)
        front = head & (np.abs(aa) < 1.15)
        shell = head & ~front
        if front.any():
            _write_cols(q, front, _snap(_sample(mask_tex, uu[front], vv[front]), MASK_ZONES))
        if shell.any():
            _write_cols(q, shell, np.full(int(shell.sum()), 186, np.int16))


def goalie(J, p, step=0.45):
    """Mask, trapper, blocker, pads and a wide paddle. Rigid on the joints.

    Not called from build(), so a skater fit cannot grow pads.
    Names follow colour_zone_map.json and goalie_pc_snes_map.json:
    mask 189/185/186/184/187/164/0/188, blocker 147/144/146,
    trapper 144-152, pads 164.
    """
    ex = np.array([1., 0., 0.])
    out = []
    up = unit(J['head'] - J['neck'])
    fwd = np.array([0., 0., 1.]) - up * float(np.dot(np.array([0., 0., 1.]), up))
    fwd = unit(fwd) if np.linalg.norm(fwd) > 0.3 else np.array([0., 0., 1.])
    P, U, F = ellipsoid(J['head'] + 0.4 * fwd, (p['rh'] * 1.05, p['rh'] * 1.15, p['rh'] * 0.7), step)
    # Shell with a cage. A few bars stay so the mask colours, including index 0, remain.
    opening = (U[:, 2] > 0.25) & (U[:, 1] < 0.1)
    keep = ~opening
    hole = np.flatnonzero(opening)
    if len(hole):
        keep[hole[::3]] = True
    F = _remap(F, keep)
    P, U = P[keep], U[keep]
    ang = np.arctan2(U[:, 0], U[:, 2])
    mask = _coloured('goalie mask', C['head'], P, U[:, 1], ang, MASK_ZONES, F)
    _paint_tex_idx(mask, _gear('mask'))
    out.append(mask)
    for sd, colors, name in (
        ('L', (144, 145, 146, 147, 148, 149, 150, 151, 152), 'L trapper'),
        ('R', (147, 144, 146), 'R blocker'),
    ):
        fd = unit(J[sd + ' glove'] - J[sd + ' wrist'])
        palm = np.cross(fd, np.array([0., 1., 0.]))
        if np.linalg.norm(palm) < 0.3:
            palm = np.cross(fd, ex)
        wide = (2.8, 1.45) if sd == 'L' else (2.7, 0.8)
        P, T, A, F = tube(J[sd + ' wrist'] - 0.4 * fd, J[sd + ' wrist'] + 3.6 * fd, wide, (wide[0] * 0.7, wide[1] * 0.7), None, step, caps=(True, True), ez=unit(palm), sq=0.35, capk=0.4)
        piece = _coloured(name, C['glove'], P, T, A, colors, F)
        _paint_tex_idx(piece, _gear('catcher' if sd == 'L' else 'blocker'))
        out.append(piece)
    for sd in 'RL':
        shin = unit(J[sd + ' ankle'] - J[sd + ' knee'])
        top = J[sd + ' knee'] - 0.4 * shin
        bot = J[sd + ' ankle'] + 0.8 * shin
        side = unit(np.cross(shin, np.array([0., 0., 1.]))) if np.linalg.norm(np.cross(shin, np.array([0., 0., 1.]))) > 0.2 else ex
        P, T, A, F = tube(top, bot, (2.4, 1.3), (2.2, 1.2), None, step, caps=(True, True), ez=side, sq=0.35, capk=0.25)
        pad = _coloured(sd + ' pad', C['pants'], P, T, A, (164,), F)
        _paint_tex_idx(pad, _gear('pad'))
        out.append(pad)
    # Wide paddle. The heel and the toe stay the stick joints; the shaft is a board.
    shaft = unit(J['stick butt'] - J['stick heel'])
    wide = unit(np.cross(shaft, np.array([0., 1., 0.]))) if np.linalg.norm(np.cross(shaft, np.array([0., 1., 0.]))) > 0.2 else ex
    P, T, A, F = tube(J['stick heel'], J['stick butt'], (0.5, 2.3), (0.4, 2.0), None, step, caps=(False, False), ez=wide, sq=0.3)
    shaft = _coloured('goalie paddle', C['stick'], P, T, A, (136,), F)
    _tape(shaft)
    out.append(shaft)
    P, T, A, F = tube(J['stick heel'], J['stick toe'], (0.35, 1.8), (0.3, 1.2), None, step, caps=(False, False), ez=wide, sq=0.35)
    blade = _coloured('goalie paddle blade', C['stick'], P, T, A, (136,), F)
    _tape(blade)
    out.append(blade)
    return out


def _tape(q):
    """Black tape on the middle of the paddle. The ends stay shaft wood."""
    mid = (q['t'] > 0.35) & (q['t'] < 0.65)
    for k in ('iL', 'iM', 'iD'):
        q[k] = np.where(mid, np.int16(0), np.int16(136))
