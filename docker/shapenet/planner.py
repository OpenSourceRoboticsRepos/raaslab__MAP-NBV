"""MAP-NBV view selection (Algorithm 1 of the paper) and its two comparison methods.

The repository calls find_multiagent_candidate_poses.py and find_multiagent_nbv.py, which are not
in the repository. This file is our own version of them.
From the paper: 36 candidates (three circles, 30 degree steps, their radii and heights), hidden point
removal, closest view above the information threshold, sequential greedy choice.
From the authors' single-robot code (Pred-NBV), because the paper does not give them: information
threshold 0.90, "new point" distance 0.01, removal radius 100 x diameter, 90 degree field of view.
Differences from Pred-NBV: visible points are counted, not occupied pixels of a 480 x 480 image; the
distance 0.01 is relative to the radius of the observed cloud; the prediction is not aligned with ICP.
The y axis points up, as in ShapeNet and in the "pointr" frame of the ROS pipeline.
"""
import ctypes
import itertools
import os

import numpy as np
import open3d as o3d
from scipy.spatial import cKDTree

LAMBDA = 0.90
NEW_POINT_DIST = 1e-2


def candidate_poses(predicted):
    centre = predicted.mean(0)
    d_max = np.linalg.norm(predicted - centre, axis=1).max()
    shift = 0.25 * np.ptp(predicted[:, 1])
    ang = np.radians(np.arange(0, 360, 30))
    rings = []
    for radius, height in ((1.5 * d_max, 0.0), (1.2 * d_max, shift), (1.2 * d_max, -shift)):
        rings.append(np.stack([radius * np.cos(ang), np.full(len(ang), height), radius * np.sin(ang)], 1))
    return np.concatenate(rings) + centre


def visible(points, camera, look_at):
    """Boolean mask of the points seen from camera (yaw only, facing look_at horizontally)."""
    pcd = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(points))
    diameter = np.linalg.norm(np.ptp(points, axis=0))
    _, ids = pcd.hidden_point_removal(np.asarray(camera, dtype=float), diameter * 100)
    mask = np.zeros(len(points), bool)
    mask[ids] = True
    fwd = np.array([look_at[0] - camera[0], 0.0, look_at[2] - camera[2]])
    fwd /= np.linalg.norm(fwd)
    right = np.array([-fwd[2], 0.0, fwd[0]])
    rel = points - camera
    depth = rel @ fwd
    in_view = (depth > 1e-6) & (np.abs(rel @ right) <= depth) & (np.abs(rel[:, 1]) <= depth)
    return mask & in_view


def new_point_views(predicted, observed, candidates):
    """k x N mask: predicted points, not observed so far, that each candidate would see."""
    scale = np.linalg.norm(observed - observed.mean(0), axis=1).max()
    dist, _ = cKDTree(observed).query(predicted)
    new = dist > NEW_POINT_DIST * scale
    centre = predicted.mean(0)
    return np.stack([visible(predicted, c, centre) & new for c in candidates])


def nearest_informative(gain, dist, lam=LAMBDA):
    """Closest candidate with at least lam of the best gain; the current pose is not a candidate."""
    ok = (dist > 1e-3) & (gain >= lam * gain.max())
    if not ok.any():
        ok = dist > 1e-3
    return int(np.where(ok, dist, np.inf).argmin())


def greedy(views, dists, lam=LAMBDA):
    """Sequential greedy assignment in robot order. dists: robots x candidates."""
    seen = np.zeros(views.shape[1], bool)
    picks = []
    for dist in dists:
        best = nearest_informative((views & ~seen).sum(1), dist, lam)
        seen |= views[best]
        picks.append(best)
    return picks


_LIB = None


def optimal(views, dists):
    """Largest joint gain over all view sets, then the assignment with the smallest longest move."""
    global _LIB
    if _LIB is None:
        _LIB = ctypes.CDLL(os.path.join(os.path.dirname(os.path.abspath(__file__)), "liboptimal.so"))
    n, k = dists.shape
    used = views.any(0)
    bits = np.packbits(views[:, used], axis=1)
    pad = (-bits.shape[1]) % 8
    bits = np.ascontiguousarray(np.pad(bits, ((0, 0), (0, pad)), mode="constant"))
    out = (ctypes.c_int * n)()
    _LIB.max_coverage(bits.ctypes.data_as(ctypes.c_void_p), k, bits.shape[1] // 8, n, out)
    return min(itertools.permutations(out), key=lambda p: max(dists[r, c] for r, c in enumerate(p)))
