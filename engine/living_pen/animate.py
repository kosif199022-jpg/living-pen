"""Stage 5/6, real part: mesh animation of a drawing - as-rigid-as-possible (ARAP) deformation.

* ``grid_mesh`` lays a triangle mesh over the picture (optionally only where the alpha / mask is
  set, so the background does not bend with the character);
* ``ARAP`` deforms it from handle positions with the local-global solver of Sorkine & Alexa 2007
  ("As-Rigid-As-Possible Surface Modeling", here in 2D, cotangent weights clipped >= 0): every
  triangle stays as close to a rotation of itself as the handles allow, so limbs bend instead of
  shearing;
* ``warp`` renders the deformed picture by an affine map per triangle (inverse mapping, bilinear);
* ``flicker`` measures frame-to-frame jitter on pixels that should stay still, and ``flow`` gives
  optical flow when OpenCV is installed (Farneback), to check motion against the handles.

Not done (still prose): Igarashi's two-step scale-adjusted solver, automatic skinning from a
skeleton, temporal coherence of re-drawn lines. Numpy + Pillow; ``flow`` needs cv2.
"""
from __future__ import annotations

import numpy as np
from PIL import Image


def grid_mesh(width, height, step=16, mask=None):
    """(vertices (n,2) float x,y, triangles (m,3) int). With `mask` (HxW bool), keep triangles whose
    centre is inside it and drop unused vertices."""
    xs = np.linspace(0, width - 1, max(2, int(round((width - 1) / step)) + 1))
    ys = np.linspace(0, height - 1, max(2, int(round((height - 1) / step)) + 1))
    V = np.array([(x, y) for y in ys for x in xs], np.float64)
    nx = len(xs)
    T = []
    for r in range(len(ys) - 1):
        for c in range(nx - 1):
            a, b, d, e = r * nx + c, r * nx + c + 1, (r + 1) * nx + c, (r + 1) * nx + c + 1
            T += [(a, b, e), (a, e, d)]
    T = np.array(T, np.int64)
    if mask is not None:
        m = np.asarray(mask, bool)
        cen = V[T].mean(1)
        keep = m[np.clip(cen[:, 1].round().astype(int), 0, m.shape[0] - 1),
                 np.clip(cen[:, 0].round().astype(int), 0, m.shape[1] - 1)]
        T = T[keep]
        used = np.unique(T)
        remap = -np.ones(len(V), np.int64)
        remap[used] = np.arange(len(used))
        V, T = V[used], remap[T]
    return V, T


def _cot_weights(V, T):
    n = len(V)
    W = np.zeros((n, n))
    for tri in T:
        for k in range(3):
            i, j, o = tri[k], tri[(k + 1) % 3], tri[(k + 2) % 3]
            u, v = V[i] - V[o], V[j] - V[o]
            cross = abs(u[0] * v[1] - u[1] * v[0])
            cot = float(u @ v) / max(cross, 1e-12)
            W[i, j] += 0.5 * cot
            W[j, i] += 0.5 * cot
    return np.clip(W, 1e-4, None) * (W != 0)


class ARAP:
    """Pre-factor once for a mesh and a set of handle vertices, then solve for any handle positions."""

    def __init__(self, V, T, handles):
        self.V = np.asarray(V, np.float64)
        self.T = np.asarray(T, np.int64)
        self.h = np.asarray(handles, np.int64)
        if len(self.h) == 0:
            raise ValueError("ARAP needs at least one handle")
        n = len(self.V)
        self.W = _cot_weights(self.V, self.T)
        L = np.diag(self.W.sum(1)) - self.W
        self.free = np.setdiff1d(np.arange(n), self.h)
        self.L = L
        self.Lff = L[np.ix_(self.free, self.free)]
        self.Lfh = L[np.ix_(self.free, self.h)]
        self.nbr = [np.nonzero(self.W[i])[0] for i in range(n)]

    def solve(self, targets, iterations=10):
        """New vertex positions with handle i at targets[i]."""
        P = self.V
        Q = P.copy()
        Q[self.h] = np.asarray(targets, np.float64)
        # start: keep the original edge vectors (naive Laplacian editing)
        b0 = self.L @ P
        Q[self.free] = np.linalg.solve(self.Lff, b0[self.free] - self.Lfh @ Q[self.h])
        n = len(P)
        for _ in range(iterations):
            R = np.empty((n, 2, 2))
            for i in range(n):                                   # local step: best rotation per vertex
                js = self.nbr[i]
                e, f = P[i] - P[js], Q[i] - Q[js]
                S = (self.W[i, js][:, None] * e).T @ f
                U, _, Vt = np.linalg.svd(S)
                r = Vt.T @ U.T
                if np.linalg.det(r) < 0:
                    Vt[-1] *= -1
                    r = Vt.T @ U.T
                R[i] = r
            b = np.zeros((n, 2))                                 # global step
            for i in range(n):
                js = self.nbr[i]
                e = (P[i] - P[js])
                Rs = (R[i][None] + R[js]) * 0.5
                b[i] = (self.W[i, js][:, None] * np.einsum("kab,kb->ka", Rs, e)).sum(0)
            Q[self.free] = np.linalg.solve(self.Lff, b[self.free] - self.Lfh @ Q[self.h])
        return Q

    def rigidity(self, Q):
        """Mean |edge length change| / edge length over all triangle edges (0 = perfectly rigid)."""
        E = np.concatenate([self.T[:, [0, 1]], self.T[:, [1, 2]], self.T[:, [2, 0]]])
        a = np.linalg.norm(self.V[E[:, 0]] - self.V[E[:, 1]], axis=1)
        b = np.linalg.norm(Q[E[:, 0]] - Q[E[:, 1]], axis=1)
        return float(np.mean(np.abs(b - a) / np.maximum(a, 1e-9)))


def warp(image, V, T, Q, background=(0, 0, 0, 0)):
    """Render `image` (PIL) deformed from mesh V to Q: inverse affine map per triangle, bilinear."""
    src = np.asarray(image.convert("RGBA")).astype(np.float64)
    H, W = src.shape[:2]
    out = np.empty((H, W, 4))
    out[:] = background
    for tri in T:
        q = Q[tri]
        p = V[tri]
        x0, y0 = np.floor(q.min(0)).astype(int)
        x1, y1 = np.ceil(q.max(0)).astype(int)
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W - 1), min(y1, H - 1)
        if x1 < x0 or y1 < y0:
            continue
        yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
        M = np.array([[q[1, 0] - q[0, 0], q[2, 0] - q[0, 0]], [q[1, 1] - q[0, 1], q[2, 1] - q[0, 1]]])
        det = np.linalg.det(M)
        if abs(det) < 1e-12:
            continue
        Mi = np.linalg.inv(M)
        dx, dy = xx - q[0, 0], yy - q[0, 1]
        u = Mi[0, 0] * dx + Mi[0, 1] * dy
        v = Mi[1, 0] * dx + Mi[1, 1] * dy
        inside = (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9)
        if not inside.any():
            continue
        sx = p[0, 0] + u * (p[1, 0] - p[0, 0]) + v * (p[2, 0] - p[0, 0])
        sy = p[0, 1] + u * (p[1, 1] - p[0, 1]) + v * (p[2, 1] - p[0, 1])
        sx, sy = np.clip(sx, 0, W - 1.001), np.clip(sy, 0, H - 1.001)
        ix, iy = sx.astype(int), sy.astype(int)
        fx, fy = (sx - ix)[..., None], (sy - iy)[..., None]
        c = (src[iy, ix] * (1 - fx) * (1 - fy) + src[iy, ix + 1] * fx * (1 - fy)
             + src[iy + 1, ix] * (1 - fx) * fy + src[iy + 1, ix + 1] * fx * fy)
        out[y0:y1 + 1, x0:x1 + 1][inside] = c[inside]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")


def flicker(frames, still_mask=None):
    """Mean |frame k+1 - frame k| /255 over pixels that should not move (all pixels if no mask)."""
    A = [np.asarray(f.convert("L") if isinstance(f, Image.Image) else f, np.float64) for f in frames]
    if len(A) < 2:
        return 0.0
    m = np.ones_like(A[0], bool) if still_mask is None else np.asarray(still_mask, bool)
    return float(np.mean([np.abs(b - a)[m].mean() for a, b in zip(A, A[1:])]))


def flow(a, b):
    """Dense optical flow (HxWx2, px) from a to b with OpenCV Farneback. Raises ImportError without cv2."""
    import cv2
    ga = np.asarray(a.convert("L") if isinstance(a, Image.Image) else a, np.uint8)
    gb = np.asarray(b.convert("L") if isinstance(b, Image.Image) else b, np.uint8)
    return cv2.calcOpticalFlowFarneback(ga, gb, None, 0.5, 3, 15, 3, 5, 1.2, 0)
