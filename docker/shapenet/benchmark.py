"""Fig. 6 of the paper: directional chamfer distance over 6 iterations for teams of 2, 4 and 6 robots.

Methods: CO(c)-CP(c)-Optimal, CO(d)-CP(d)-Greedy (MAP-NBV, fully connected team) and IO-IP.
Objects: ShapeNet-55 point clouds (8192 points, PoinTr test split), 5 per class of the paper.
"""
import argparse
import csv
import multiprocessing as mp
import os
import sys
import time

import numpy as np
import torch
from scipy.spatial import cKDTree

import planner
from pointr_c import PoinTrC

METHODS = ("optimal", "mapnbv", "ioip")
ITERATIONS = 6
NET = None


def init_worker():
    global NET
    torch.set_num_threads(1)
    NET = PoinTrC()


def start_poses(rng, n, spacing=5.0):
    """Random azimuth at 1.5 x the object radius; the robots stand side by side, 5 degrees apart."""
    ang = np.radians(rng.uniform(0, 360) + spacing * np.arange(n))
    return np.stack([1.5 * np.cos(ang), np.zeros(n), 1.5 * np.sin(ang)], 1)


def run(task):
    label, path, team, method, seed = task
    gt = np.load(path, allow_pickle=False)
    gt = gt - gt.mean(0)
    gt = gt / np.linalg.norm(gt, axis=1).max()
    pos = start_poses(np.random.RandomState([seed, int(os.path.basename(path)[9:15], 16) % 2**31, team]), team)
    look = np.zeros((team, 3))
    seen = np.zeros((team, len(gt)), bool)
    rows, travelled, plan_time = [], 0.0, 0.0
    for it in range(1, ITERATIONS + 1):
        for r in range(team):
            seen[r] |= planner.visible(gt, pos[r], look[r])
        union = seen.any(0)
        dist, _ = cKDTree(gt[union]).query(gt)
        rows.append([label, os.path.basename(path), team, method, seed, it, dist.mean(), (dist ** 2).mean(),
                     union.mean(), travelled, plan_time])
        if it == ITERATIONS:
            break
        t0 = time.time()
        new = pos.copy()
        if method == "ioip":
            for r in range(team):
                pred = NET.predict(gt[seen[r]])
                cand = planner.candidate_poses(pred)
                views = planner.new_point_views(pred, gt[seen[r]], cand)
                best = planner.nearest_informative(views.sum(1), np.linalg.norm(cand - pos[r], axis=1))
                new[r], look[r] = cand[best], pred.mean(0)
        else:
            pred = NET.predict(gt[union])
            cand = planner.candidate_poses(pred)
            views = planner.new_point_views(pred, gt[union], cand)
            dists = np.linalg.norm(cand[None] - pos[:, None], axis=2)
            picks = (planner.greedy if method == "mapnbv" else planner.optimal)(views, dists)
            new, look = cand[list(picks)], np.repeat(pred.mean(0)[None], team, 0)
        plan_time += time.time() - t0
        travelled += np.linalg.norm(new - pos, axis=1).sum()
        pos = new
    return rows


def summarise(rows, seed, teams):
    ok = True
    for team in teams:
        cd = {}
        for m in METHODS:
            sel = np.array([[r[5], r[6], r[7], r[8], r[9]] for r in rows if r[2] == team and r[3] == m and r[4] == seed])
            by_it = [sel[sel[:, 0] == i] for i in range(1, ITERATIONS + 1)]
            cd[m] = by_it[-1][:, 1].mean()
            print("[shapenet] seed %d %d robots %-8s CD mean %s | median %s | final: CD^2 %.5f seen %.3f path %.2f" % (
                seed, team, m, " ".join("%.4f" % b[:, 1].mean() for b in by_it),
                " ".join("%.4f" % np.median(b[:, 1]) for b in by_it),
                by_it[-1][:, 2].mean(), by_it[-1][:, 3].mean(), by_it[-1][:, 4].mean()))
        gain, ratio = 100 * (1 - cd["mapnbv"] / cd["ioip"]), cd["mapnbv"] / cd["optimal"]
        a1, a2 = gain >= 10.0, ratio <= 1.35
        ok &= a1 and a2
        print("[shapenet] seed %d %d robots: MAP-NBV vs IO-IP %+.1f %% (paper 17-22, need >= 10): %s; "
              "MAP-NBV / optimal %.2f (need <= 1.35): %s" % (seed, team, gain, "PASS" if a1 else "FAIL",
                                                             ratio, "PASS" if a2 else "FAIL"))
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="/data/shapenet_pc")
    ap.add_argument("--objects", default="/data/objects.txt")
    ap.add_argument("--teams", type=int, nargs="+", default=[2, 4, 6])
    ap.add_argument("--seeds", type=int, nargs="+", default=[0])
    ap.add_argument("--limit", type=int, default=0, help="objects per class (0 = all)")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--csv", default="")
    a = ap.parse_args()
    objects, count = [], {}
    for line in open(a.objects):
        label, name = line.split()
        count[label] = count.get(label, 0) + 1
        if not a.limit or count[label] <= a.limit:
            objects.append((label, os.path.join(a.data, name)))
    tasks = [(l, p, t, m, s) for s in a.seeds for t in a.teams for l, p in objects for m in METHODS]
    print("[shapenet] %d objects, %d runs" % (len(objects), len(tasks)), flush=True)
    rows, t0 = [], time.time()
    with mp.get_context("spawn").Pool(a.workers, init_worker) as pool:
        for i, res in enumerate(pool.imap_unordered(run, tasks), 1):
            rows += res
            if i % 25 == 0:
                print("[shapenet] %d/%d runs, %.0f s" % (i, len(tasks), time.time() - t0), flush=True)
    rows.sort(key=lambda r: (r[4], r[2], r[0], r[1], METHODS.index(r[3]), r[5]))
    if a.csv:
        with open(a.csv, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow("class object robots method seed iteration cd_l2 cd_l2_squared seen path plan_s".split())
            w.writerows(rows)
    ok = all([summarise(rows, s, a.teams) for s in a.seeds])
    print("[shapenet] RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
