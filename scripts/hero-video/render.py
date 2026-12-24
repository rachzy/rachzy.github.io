"""Rebuild the hero video (public/media/killua.{webm,mp4} and killua-poster.jpg).

The source art draws every stroke as a *pair* of thin parallel edges with a gap
between them, and its edges are stair-stepped. This script traces one centre line
per pair, turns it into long smooth curves and redraws it:

1. Take the per-pixel maximum over all frames, so every stroke is visible once
   (the art never moves; only light travels along the strokes). Doing the
   geometry once from this image keeps the lines from flickering.
2. Keep thin lines with a top-hat filter (drops the smooth glow halo), fill the
   narrow gaps between paired edges, and skeletonize. The glowing pupils are
   found separately.
3. Trace the skeleton into a graph, drop short spurs, and join the straightest
   branches through each junction into long strokes.
4. Split strokes at real corners and fit Bezier curves (Schneider's algorithm).
   A long stroke may move up to MAX_TOLERANCE px to become a single clean curve.
5. For each frame, draw the strokes with tapered ends, coloured by the brightest
   nearby pixel of that frame (so the travelling light is kept), plus a soft
   glow. Pupils keep the frame's colours inside a smoothed outline.
6. Insert a blended frame between each pair (the last blends into the first, so
   the loop stays seamless): 15 fps -> 30 fps.

Usage (needs ffmpeg on PATH):
    python3 -m venv .venv && .venv/bin/pip install -r scripts/hero-video/requirements.txt
    .venv/bin/python scripts/hero-video/render.py design-assets/killua2-hd3-with-eyes.webm public/media
"""

import argparse
import glob
import math
import os
import subprocess
import tempfile
import warnings

import cv2
import numpy as np
from scipy import ndimage as ndi
from skimage.morphology import remove_small_objects, skeletonize

warnings.filterwarnings("ignore", category=FutureWarning)

# Lengths are px at 1600x1600 (shown at ~1150 px on a 1080p screen).
LINE_WIDTH = 2.3
TOPHAT_THRESHOLD = 30  # 0-255; lower keeps fainter strokes
MAX_GAP_RADIUS = 6     # enclosed gaps narrower than ~2x this are filled
MAX_HOLE_AREA = 200    # px^2; enclosed gaps smaller than this are filled
SPUR_LENGTH = 17       # free branches shorter than this are dropped
BRIDGE_LENGTH = 13     # junctions closer than this are merged
MIN_LENGTH = 26        # isolated strokes shorter than this are dropped
TOLERANCE = 3.5        # how far a curve may stray from the traced line
MAX_TOLERANCE = 12     # the same for long strokes (3.5% of their length)
SS = 4                 # supersampling factor for drawing
# (x0, y0, x1, y1) where the source is a ladder of beads: sleeve and temple
LADDERS = ((430, 1385, 540, 1600), (1005, 370, 1062, 580))


def disk(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def skeleton(frames):
    lum = np.max([cv2.imread(f) for f in frames], axis=0).max(2).astype(np.float32)
    core = cv2.morphologyEx((lum > 170).astype(np.uint8), cv2.MORPH_OPEN, disk(9)) > 0
    lines = cv2.morphologyEx(lum, cv2.MORPH_TOPHAT, disk(5)) > TOPHAT_THRESHOLD
    gaps, n = ndi.label(~lines)
    idx = np.arange(1, n + 1)
    rad = ndi.maximum(ndi.distance_transform_edt(~lines), gaps, index=idx)
    area = ndi.sum(~lines, gaps, index=idx)
    cy, cx = np.array(ndi.center_of_mass(~lines, gaps, idx)).T
    ladder = np.zeros(n, bool)                       # spots where the source is a chain of beads
    for x0, y0, x1, y1 in LADDERS:
        ladder |= (cx > x0) & (cx < x1) & (cy > y0) & (cy < y1) & (area < 1500)
    fill = lines | np.isin(gaps, idx[(rad <= MAX_GAP_RADIUS) | (area < MAX_HOLE_AREA) | ladder])
    fill = cv2.morphologyEx(fill.astype(np.uint8), cv2.MORPH_CLOSE, disk(2)) > 0
    fill = remove_small_objects(fill, 60) & ~ndi.binary_dilation(core, iterations=3)
    soft = cv2.GaussianBlur(fill.astype(np.float32), (0, 0), 2.2)
    return skeletonize(soft > 0.42), core

def trace(sk):
    """Skeleton -> nodes (xy) and edges [a, b, points]."""
    H, W = sk.shape
    pix = set(zip(*np.nonzero(sk)))
    N8 = [(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]
    nb = {p: [(p[0]+a, p[1]+b) for a, b in N8 if (p[0]+a, p[1]+b) in pix] for p in pix}
    nodepix = {p for p in pix if len(nb[p]) != 2}
    m = np.zeros((H, W), bool)
    for p in nodepix: m[p] = True
    lab, n = ndi.label(m, np.ones((3, 3)))
    nodes = [np.array(c[::-1], float) for c in ndi.center_of_mass(m, lab, range(1, n + 1))]
    edges, seen = [], set()
    for p in nodepix:
        for q in nb[p]:
            if q in nodepix or (p, q) in seen: continue
            path, prev, cur = [p], p, q
            while True:
                path.append(cur)
                if cur in nodepix: break
                nxt = [r for r in nb[cur] if r != prev and r not in path[-3:]]
                if not nxt: break
                nn = [r for r in nxt if r in nodepix]
                prev, cur = cur, (nn or nxt)[0]
            seen.add((p, q)); seen.add((path[-1], path[-2]))
            a, b = lab[p] - 1, lab[path[-1]] - 1
            if b < 0: continue
            pts = np.array(path, float)[:, ::-1]
            pts = ease(pts, nodes[a], nodes[b])
            if a == b and len(pts) < 40: continue
            edges.append([a, b, pts])
    used = set().union(*[{tuple(q.astype(int)[::-1]) for q in e[2]} for e in edges]) if edges else set()
    lab2, k = ndi.label(sk, np.ones((3, 3)))   # closed rings have no node
    for i in range(1, k + 1):
        ys, xs = np.nonzero(lab2 == i)
        comp = list(zip(ys, xs))
        if len(comp) < 40 or any(c in nodepix for c in comp): continue
        path = [comp[0]]; s = {comp[0]}
        while True:
            nx = [r for r in nb[path[-1]] if r not in s]
            if not nx: break
            path.append(nx[0]); s.add(nx[0])
        nodes.append(np.array(comp[0][::-1], float)); pts = np.array(path + [comp[0]], float)[:, ::-1]
        edges.append([len(nodes) - 1, len(nodes) - 1, pts])
    return nodes, edges

plen = lambda p: float(np.hypot(*np.diff(p, axis=0).T).sum())

def simplify(nodes, edges):
    while True:
        deg = np.zeros(len(nodes), int)
        for a, b, _ in edges: deg[a] += 1; deg[b] += 1
        # drop short spurs, shortest first at each junction
        spurs = [e for e in edges if (deg[e[0]] == 1) != (deg[e[1]] == 1) and plen(e[2]) < SPUR_LENGTH]
        if spurs:
            s = min(spurs, key=lambda e: plen(e[2])); edges = [e for e in edges if e is not s]
        else:
            br = [e for e in edges if e[0] != e[1] and deg[e[0]] > 1 and deg[e[1]] > 1 and plen(e[2]) < BRIDGE_LENGTH]
            if not br: break
            s = min(br, key=lambda e: plen(e[2])); a, b, _ = s
            nodes[a] = (nodes[a] + nodes[b]) / 2; edges = [e for e in edges if e is not s]
            for e in edges:
                if e[0] == b: e[0] = a
                if e[1] == b: e[1] = a
            edges = [e for e in edges if not (e[0] == e[1] == a and plen(e[2]) < 45)]
        # parallel duplicates between the same two nodes, close together: keep the shorter
        out = []
        for e in sorted(edges, key=lambda e: plen(e[2])):
            if any({e[0], e[1]} == {o[0], o[1]} and e[0] != e[1] and plen(e[2]) < 60 and
                   np.abs(e[2][len(e[2])//2] - o[2][len(o[2])//2]).max() < 14 for o in out): continue
            out.append(e)
        edges = out
    return nodes, [e for e in edges]

def dirn(p, k=16):
    q = p[min(k, len(p) - 1)] - p[min(2, len(p) - 1)]
    return q / (np.hypot(*q) + 1e-9)

def ease(p, a, b, r=14.0):
    """Move a path's ends onto its nodes, spreading the shift so it leaves no kink."""
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; L = d[-1]; r = min(r, L / 4 + 1e-6)
    q = p + np.exp(-(d / r) ** 2)[:, None] * (a - p[0]) + np.exp(-((L - d) / r) ** 2)[:, None] * (b - p[-1])
    q[0], q[-1] = a, b
    return q

def chains(nodes, edges):
    """Join the straightest pairs through each junction into long strokes."""
    ends = {}
    for i, (a, b, p) in enumerate(edges):
        ends.setdefault(a, []).append((i, 0)); ends.setdefault(b, []).append((i, 1))
    link = {}
    for n, es in ends.items():
        c = []
        for x in range(len(es)):
            for y in range(x + 1, len(es)):
                if es[x][0] == es[y][0]: continue
                d = [dirn(edges[i][2] if s == 0 else edges[i][2][::-1]) for i, s in (es[x], es[y])]
                c.append((float(d[0] @ d[1]), es[x], es[y]))
        for dot, x, y in sorted(c, key=lambda t: t[0]):
            if dot > (-0.2 if len(es) == 2 else -0.72): break
            if x in link or y in link: continue
            link[x] = y; link[y] = x
    done, out = set(), []
    order = [(i, s) for i in range(len(edges)) for s in (0, 1) if (i, s) not in link] + [(i, 0) for i in range(len(edges))]
    for i, s in order:
        if i in done: continue
        pts, ns = [], []; start = edges[i][s]
        while True:
            done.add(i); a, b, p = edges[i]; p = ease(p, nodes[a], nodes[b])
            p = p if s == 0 else p[::-1]
            pts.append(p if not pts else p[1:]); end = edges[i][1 - s]
            nx = link.get((i, 1 - s))
            if not nx or nx[0] in done: break
            i, s = nx
        out.append((start, end, np.concatenate(pts)))
    return out, {n: len(es) for n, es in ends.items()}

def resample(p, step=1.0):
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    keep = np.r_[True, np.diff(d) > 1e-6]; p, d = p[keep], d[keep]
    n = max(2, int(d[-1] / step) + 1); t = np.linspace(0, d[-1], n)
    return np.c_[np.interp(t, d, p[:, 0]), np.interp(t, d, p[:, 1])]

def corners(p, k=15, deg=58):
    """Indices where the stroke really turns (kept sharp)."""
    q = np.c_[ndi.gaussian_filter1d(p[:, 0], 4, mode="nearest"), ndi.gaussian_filter1d(p[:, 1], 4, mode="nearest")]
    n = len(q); ang = np.zeros(n)
    for i in range(k, n - k):
        a, b = q[i] - q[i - k], q[i + k] - q[i]
        ang[i] = math.degrees(math.acos(np.clip(a @ b / (np.hypot(*a) * np.hypot(*b) + 1e-9), -1, 1)))
    out = []
    while ang.max() > deg:
        i = int(ang.argmax()); out.append(i); ang[max(0, i - 20):i + 21] = 0
    return sorted(out)

# --- Schneider's curve fitting ---
def bez(c, t):
    t = np.asarray(t)[:, None]; u = 1 - t
    return u**3*c[0] + 3*u*u*t*c[1] + 3*u*t*t*c[2] + t**3*c[3]
def unit(v): return v / (np.hypot(*v) + 1e-9)
def gen(p, u, t1, t2):
    b1, b2 = 3*u*(1-u)**2, 3*u*u*(1-u); b0, b3 = (1-u)**3, u**3
    A1, A2 = b1[:, None]*t1, b2[:, None]*t2
    C = np.array([[np.sum(A1*A1), np.sum(A1*A2)], [np.sum(A1*A2), np.sum(A2*A2)]])
    r = p - ((b0+b1)[:, None]*p[0] + (b2+b3)[:, None]*p[-1])
    X = np.array([np.sum(A1*r), np.sum(A2*r)]); L = np.hypot(*(p[-1]-p[0])); det = np.linalg.det(C)
    al = np.linalg.solve(C, X) if abs(det) > 1e-9 else np.array([0, 0])
    if al[0] < .08*L or al[1] < .08*L or al.max() > 2.5*L + 1: al = np.array([L/3, L/3])
    return np.array([p[0], p[0]+t1*al[0], p[-1]+t2*al[1], p[-1]])
def reparam(c, p, u):
    d1 = 3*np.diff(c, axis=0); d2 = 2*np.diff(d1, axis=0); t = u[:, None]
    q = bez(c, u) - p; a = (1-t)**2*d1[0]+2*(1-t)*t*d1[1]+t*t*d1[2]; b = (1-t)*d2[0]+t*d2[1]
    den = np.sum(a*a, 1)+np.sum(q*b, 1); den[np.abs(den) < 1e-9] = 1e-9
    return np.maximum.accumulate(np.clip(u - np.sum(q*a, 1)/den, 0, 1))
def endtan(p):
    k = min(len(p) - 1, 14); return unit(p[k] - p[0])
def fit(p, t1, t2, tol):
    L = plen(p)
    if len(p) < 5 or L < 6: return [np.array([p[0], p[0]+(p[-1]-p[0])/3, p[-1]-(p[-1]-p[0])/3, p[-1]])]
    u = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; u /= u[-1]
    for _ in range(14):
        c = gen(p, u, t1, t2); e = np.hypot(*(bez(c, u) - p).T)
        if e.max() < max(tol, min(MAX_TOLERANCE, .035 * L)): return [c]
        u = reparam(c, p, u)
    i = int(np.clip(e.argmax(), min(12, len(p)//3), len(p) - 1 - min(12, len(p)//3)))
    k = min(16, i, len(p) - 1 - i); t = unit(p[i-k] - p[i+k])
    return fit(p[:i+1], t1, t, tol) + fit(p[i:], -t, t2, tol)

def strokes(sk):
    nodes, edges = simplify(*trace(sk))
    ch, deg = chains(nodes, edges); out = []
    for a, b, p in ch:
        p = resample(p)
        if deg[a] == 1 and deg[b] == 1 and len(p) < MIN_LENGTH: continue
        cs = [0] + [c for c in corners(p) if 8 < c < len(p) - 9] + [len(p) - 1]
        seg = []
        for i, j in zip(cs, cs[1:]):
            q = p[i:j+1]
            s = np.c_[ndi.gaussian_filter1d(q[:, 0], 6, mode="nearest"), ndi.gaussian_filter1d(q[:, 1], 6, mode="nearest")]
            s[0], s[-1] = q[0], q[-1]
            for c in fit(s, endtan(s), endtan(s[::-1]), TOLERANCE):
                n = max(8, int(plen(c) * 1.2)); r = bez(c, np.linspace(0, 1, n)); seg.append(r if not seg else r[1:])
        out.append([a, b, np.concatenate(seg), len(p)])
    # branches meet the smoothed stroke they grow from
    for s in out:
        for end, n in ((0, s[0]), (-1, s[1])):
            if deg[n] < 3: continue
            pt = s[2][end].copy(); best = None
            for o in out:
                if o is s: continue
                d = np.hypot(*(o[2] - pt).T); k = int(d.argmin())
                if best is None or d[k] < best[0]: best = (d[k], o[2][k])
            if best and best[0] < 17:
                w = np.exp(-np.arange(len(s[2])) / 12.0); w = w if end == 0 else w[::-1]
                s[2] = s[2] + w[:, None] * (best[1] - pt)
    return out, deg

def draw(out, deg, shape):
    h, w = shape; big = np.zeros((h * SS, w * SS), np.uint8); sh = 4
    for a, b, p, _ in out:
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; L = d[-1]; tp = min(46, L * .4)
        wd = np.full(len(p), LINE_WIDTH)
        if deg[a] == 1: wd *= np.clip(.3 + .7 * np.sqrt(np.clip(d / tp, 0, 1)), 0, 1)
        if deg[b] == 1: wd *= np.clip(.3 + .7 * np.sqrt(np.clip((L - d) / tp, 0, 1)), 0, 1)
        q = np.round((p + .5) * SS * 2**sh).astype(int)
        for i in range(len(p) - 1):
            cv2.line(big, tuple(map(int, q[i])), tuple(map(int, q[i+1])), 255, max(1, int(round(wd[i] * SS))), cv2.LINE_AA, sh)
    return cv2.resize(big.astype(np.float32) / 255, (w, h), interpolation=cv2.INTER_AREA)


def to8(img):
    return np.clip(img * 255 + 0.5, 0, 255).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("outdir")
    args = ap.parse_args()

    with tempfile.TemporaryDirectory() as tmp:
        src_dir, out_dir = os.path.join(tmp, "src"), os.path.join(tmp, "out")
        os.makedirs(src_dir)
        os.makedirs(out_dir)
        subprocess.run(["ffmpeg", "-v", "error", "-i", args.source,
                        os.path.join(src_dir, "f%03d.png")], check=True)
        frames = sorted(glob.glob(os.path.join(src_dir, "f*.png")))

        sk, eyecore = skeleton(frames)
        core = draw(*strokes(sk), sk.shape)
        m = core > .3; _, (iy, ix) = ndi.distance_transform_edt(~m, return_indices=True)
        # pupils: same flat shapes, outline smoothed
        pup = cv2.GaussianBlur(cv2.resize(eyecore.astype(np.float32), None, fx=SS, fy=SS, interpolation=cv2.INTER_CUBIC), (0, 0), 4.5 * SS)
        pup = cv2.resize((pup > .5).astype(np.float32), sk.shape[::-1], interpolation=cv2.INTER_AREA)
        _, (py, px) = ndi.distance_transform_edt(~ndi.binary_erosion(eyecore, iterations=3), return_indices=True)
        pcore = cv2.GaussianBlur(pup, (0, 0), .6)[..., None]
        def render(i):
            f = cv2.imread(frames[i % len(frames)]).astype(np.float32) / 255
            col = cv2.GaussianBlur(cv2.dilate(f, disk(10))[iy, ix], (0, 0), 1.5); lum = col.max(2, keepdims=True)
            col = col / np.maximum(lum, 1e-3) * np.clip(lum * 1.15, 0, 1)
            line = col * core[..., None]
            blur = lambda a, g: cv2.GaussianBlur(a, (0, 0), g)
            img = 1 - (1 - line) * (1 - np.clip(blur(line, 2.5) * .75 + blur(line, 9) * .6, 0, 1))
            base = np.median(f[eyecore], axis=0)
            eye = blur(np.maximum(f[py, px], base), 1.2)
            halo = blur(eye * pcore, 11) * .95
            img = 1 - (1 - img) * (1 - np.clip(halo, 0, 1))
            return img * (1 - pcore) + eye * pcore

        n = 0
        nxt = render(0)
        for i in range(len(frames)):
            cur, nxt = nxt, render(i + 1)
            for img in (cur, 0.5 * (cur + nxt)):
                cv2.imwrite(os.path.join(out_dir, f"o{n:03d}.png"), to8(img))
                n += 1

        seq = os.path.join(out_dir, "o%03d.png")
        ff = ["ffmpeg", "-v", "error", "-y", "-framerate", "30", "-i", seq]
        subprocess.run(ff + ["-c:v", "libvpx-vp9", "-crf", "18", "-b:v", "0", "-row-mt", "1",
                             "-pix_fmt", "yuv420p", "-an",
                             os.path.join(args.outdir, "killua.webm")], check=True)
        subprocess.run(ff + ["-c:v", "libx264", "-crf", "18", "-preset", "slow",
                             "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an",
                             os.path.join(args.outdir, "killua.mp4")], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(out_dir, "o015.png"),
                        "-q:v", "3", os.path.join(args.outdir, "killua-poster.jpg")], check=True)
    print(f"wrote {n} frames at 30 fps to {args.outdir}")


if __name__ == "__main__":
    main()
