---
venue: IROS
year: 2024
repo: raaslab__MAP-NBV
url: "https://github.com/raaslab/MAP-NBV"
commit: a9b00a3
paper: "MAP-NBV: Multi-agent Prediction-guided Next-Best-View Planning for Active 3D Object Reconstruction"
languages: "Python, C++"
ros: ROS 1 Melodic
upstream_docker: none
replication_files: "CLAUDE.md, .dockerignore, Dockerfile, docker/patch_sources.py, docker/fetch_data.sh, docker/run_demo.sh, docker/shapenet/ (pointr_c.py, planner.py, optimal.cpp, benchmark.py, object list and hashes)"
base_image: "ros:melodic-perception-bionic"
gpu_required: "no (only the AirSim experiment needs one)"
data: "authors' PoinTr-C weights (public); 25 ShapeNet-55 test clouds of our own random choice. The paper's 20 AirSim models, its settings.json and its list of 25 ShapeNet objects are not released"
demo: "Fig. 6 comparison: MAP-NBV, centralised optimum and IO-IP with 2, 4 and 6 robots on 25 ShapeNet objects, 6 iterations, authors' PoinTr-C weights on the CPU"
run_command: "docker run --rm -v <data>:/data:ro mapnbv:demo"
result: partial
result_detail: "Fig. 6 only, with the authors' PoinTr-C weights but re-implemented view selection (the scripts are not released) and our own 25 ShapeNet objects: directional CD of MAP-NBV vs IO-IP +20.3 / +34.5 / +19.3 % for 2 / 4 / 6 robots (paper 17-22 %), 1.07-1.14x the optimum; for 2 robots only +7.9 % with the two planned seeds, two more were added after a failure. 7 of 8 team/seed comparisons meet the criterion; 2 robots with seed 1 fails (-3.4 %). Table I (AirSim, 19.41 % more points) not replicated: object models not released, and trials with a stand-in object stopped after the first planned flight. Speed claim not reproduced"
fixes: "in a copy inside the image: two missing commas in airsim_multiagent_client.cpp, absent dependencies of octomap_server removed, octomap_server/cfg restored from the authors' GATSBI repository, unused airsim_nbv_planner left out; view-selection scripts that the repository calls but does not contain re-implemented from the paper and Pred-NBV"
image_size: 7.5 GB
build_minutes: 20
work_minutes: 95
date: "2026-12-23"
---

## Summary

MAP-NBV plans the next views of a team of drones that reconstruct an object. A network (PoinTr-C) completes
the observed cloud, candidate views are scored by the predicted points they would newly show, and the robots
choose in turn. The paper reports 17-22 % lower directional Chamfer distance than independent robots (IO-IP,
Fig. 6) and 19.41 % more observed points than a frontier baseline in AirSim (Table I).

- The repository holds the ROS nodes of the AirSim experiment, but not the scripts that generate and choose
  the views, nor the ShapeNet experiment. **The view selection tested here is our re-implementation**, from
  the paper and the authors' single-robot code (Pred-NBV). The network weights are the authors' own.
- Fig. 6: MAP-NBV is better than IO-IP on average for every team size (+20 %, +35 %, +19 % over all our
  runs) and close to the optimum (1.07-1.14 times its error). For 2 robots, the two seeds planned at first give
  only +7.9 %; two more were added after a failure.
- One of our eight team/seed comparisons goes the other way (2 robots, seed 1: -3.4 %), so the criterion is
  **not** met in every run.
- Table I is **not replicated**. The object models are not released. In short trials with a stand-in
  object, the repository's nodes planned and flew one round of views and then stopped. The baseline was not run.

## Repository

- Commit a9b00a3, branch `main` only; no releases, no issues, open or closed.
- `airsim_moveit_navigation`: planner loop (`pointr_reconstruction_multiagent.py`), frontier baseline
  (`multiagent_baseline_nbv.py`), drone client, MoveIt navigator, depth segmentation.
- Copies of `depth_image_proc`, `octomap_mapping`, `basic_next_best_view`, a lidar merge node, MoveIt config.

Called by the code but absent from the repository:

| Missing | Used at | What we did |
|---|---|---|
| `find_multiagent_candidate_poses.py`, `find_multiagent_nbv.py` | `pointr_reconstruction_multiagent.py:457,571` | re-implemented (`docker/shapenet/planner.py`) |
| `filter_pc.py`, `voxel_filter.py`, `voxel_filter_observations.py` | lines 116, 310, 372, 382, 811 | not needed for Fig. 6 |
| changed PoinTr `test.sh` that saves `dense.npy` | line 422 | own inference code, `docker/shapenet/pointr_c.py` |
| weights `norm_360_0.2.pth` | line 422 | `PoinTr_C_final.pth`, linked from the Pred-NBV project page; we assume it is the same model |
| AirSim `settings.json`, 20 object models | README | not included here; own settings and one stand-in object in the trials |
| modified `airsim_ros_pkgs` | README | authors' GATSBI repository (be7d100) |
| ShapeNet experiment and object list | paper Sec. V-D | written from the paper; 5 random test objects per class |

## Steps

1. Availability check: weights, AirSim binaries, ShapeNet clouds. The PoinTr Google Drive file was over its
   quota, so the clouds come from a public mirror with 9,998 of them.
2. Pass criterion written before the first run:
   - A (Fig. 6): for each team size, mean CD over the 25 objects after 6 iterations at least 10 % lower than
     IO-IP, and at most 1.35 times the optimum.
   - B (Table I): on average at least 10 % more points than the baseline (stand-in objects).
3. Image: ROS Melodic, all packages that the README's commands use, PoinTr-C on the CPU. The benchmark ran with
   3 worker processes, on a shared machine.
4. Fig. 6 benchmark: seeds 0 and 1 for all teams. After the failed 2-robot comparison of seed 1 we added
   seeds 2 and 3 for 2 robots only. The criterion was not changed.
5. AirSim, without a GPU, with stand-in objects made of primitive shapes: scene, segmentation labels, lidar and
   take-off of both drones checked with rendering off; MoveIt, navigator, OctoMap and the baseline's view node
   started from the repository's launch files. The first image request stops the simulator when rendering is off. CPU rendering failed too: Mesa
   20.0 (`llvmpipe`) could not give Blocks the OpenGL 4.3 context it asks for.
6. Final image: default demo run once more. Its seed 0 results are identical to the first run.
7. AirSim with a GPU, later the same day: 40 minutes, one stand-in object ("747"), only MAP-NBV (see criterion B).
8. For this pull request the stand-in scene, settings and scripts of the AirSim part are left out, because they do
   not complete a run, and with them the simulator, its graphics libraries and one change to the GATSBI wrapper
   (item 4 of the problems). The image was built again from this branch, and the default demo
   gives the same seed 0 results as before.

## Result

### Criterion A: Fig. 6, ShapeNet

Mean directional CD (ground truth to observed cloud, normalised units) after 6 iterations, 25 objects:

| Robots | Seed | Optimum | MAP-NBV | IO-IP | MAP-NBV vs IO-IP | MAP-NBV / optimum | Criterion |
|---|---|---|---|---|---|---|---|
| 2 | 0 | 0.0084 | 0.0096 | 0.0117 | +17.5 % | 1.15 | pass |
| 2 | 1 | 0.0084 | 0.0102 | 0.0099 | -3.4 % | 1.22 | **fail** |
| 2 | 2 | 0.0082 | 0.0090 | 0.0120 | +24.5 % | 1.10 | pass |
| 2 | 3 | 0.0085 | 0.0094 | 0.0146 | +35.2 % | 1.10 | pass |
| 4 | 0 | 0.0051 | 0.0056 | 0.0097 | +41.8 % | 1.11 | pass |
| 4 | 1 | 0.0053 | 0.0057 | 0.0076 | +25.1 % | 1.06 | pass |
| 6 | 0 | 0.0044 | 0.0048 | 0.0055 | +12.3 % | 1.10 | pass |
| 6 | 1 | 0.0047 | 0.0048 | 0.0065 | +25.3 % | 1.03 | pass |

All runs of one team size together, against the paper:

| Robots | Runs per method | MAP-NBV vs IO-IP, mean (95 % interval over objects) | same, median | Paper | MAP-NBV / optimum, mean | Paper, medians read from the plots |
|---|---|---|---|---|---|---|
| 2 | 100 | +20.3 % (5.7 to 33.2) | +9.6 % | 17-22 % | 1.14 | about 1.3 |
| 4 | 50 | +34.5 % (16.9 to 49.1) | +21.8 % | 17-22 % | 1.09 | about 1.1 |
| 6 | 50 | +19.3 % (-1.0 to 35.4) | +14.4 % | 17-22 % | 1.07 | about 1.1 |

- MAP-NBV had the lower error in 61 of 100 runs with 2 robots, 41 of 50 with 4 and 40 of 50 with 6.
- **2 robots:** +20.3 % includes seeds 2 and 3, added after seed 1 had failed. The two planned seeds alone give
  +7.9 %, below our limit of 10 %.
- The interval for 6 robots includes zero: with 25 objects the gain there is not certain.
- The table uses the mean distance, not squared (the criterion was fixed that way). "CD-l2" often means squared
  distances, which give more weight to a few badly covered objects. With them the gains are +0.8 % (2 robots,
  planned seeds; +53.2 % with all four), +49.3 % (4) and +23.0 % (6), and seed 1 with 2 robots is worse:
  -43.0 %. The error is then 1.55 times the optimum for 2 robots with the planned seeds (1.39 with all four),
  1.11 for 4 and 1.09 for 6.
- Our absolute errors are about 4 times lower than the paper's medians (for 2 robots 0.007 against about
  0.031). We use point clouds with hidden point removal, the paper renders depth images of meshes, so only
  the comparison between methods is meaningful.
- **Speed claim not reproduced** (MAP-NBV 2x faster than the optimum with 4 robots, 10x with 6). Prediction
  and planning took 4.3 s against 4.3 s with 4 robots and 4.8 s against 5.0 s with 6 (sum of the five
  planning rounds). Our optimum tries every set of views in C++ and assigns the robots afterwards; the paper tries
  every robot-view assignment, which is far more work. Prediction on the CPU dominates our times. This does not contradict
  the paper, but it shows that the optimum need not be slow at this size.
- The released weights load with every key matched and complete the 25 objects sensibly: predicted points lie
  0.002-0.007 from the true surface, and the completed cloud always covers the object better than the
  observed one.

### Criterion B: Table I, AirSim

**Not replicated.** What was checked, all with stand-in objects or no object:

| Step | Outcome |
|---|---|
| Build of the packages used by the README's commands | works after the fixes in `docker/patch_sources.py` |
| MoveIt (`multiprednbv.launch`), navigator, OctoMap server, baseline view node | start, no crash in 12 s |
| Blocks with two drones, stand-in "747", `set_segmentation.py` | object labelled 20, seen by both lidars; both drones take off |
| Camera images, depth clouds, planner loop (with a GPU) | one round of views planned and flown, stops in the second round |
| Baseline loop | not run |

There were five trials with a GPU:

- Trial 1: no path to any candidate, because the start pose was always "in collision". The `hector_quadrotor`
  model that we installed has a `sonar_link` touching `base_link`, and `quadrotor.srdf` does not exempt this pair.
  We exempted it in the later trials. The authors may have used another version of the model.
- Trials 2 and 3: both drones flew to the chosen views and the observed points grew from about 2,450 to about
  5,150. In the second round no candidate was reachable: a few wrong points (sky, then ground at the outline of
  the object) passed our stand-in for `filter_pc.py` and moved the candidates far away.
- Trial 4: the simulator crashed at the start (segmentation fault in `getImages`).
- Trial 5, with a stricter filter: 2,475 points, then 5,173 after the first flight, all on the object. In the
  second round drone 2 could reach 29 candidates and drone 1 none, because MoveIt's map had an obstacle at its
  position. The planner then stops ("Valid candidate pose list is different for drones [0 != 29]"). Our lidar
  settings may be the cause; we did not look further.

This says nothing about Table I: the object is not the authors', no run finished and the baseline did not fly. The
scripts for these trials are therefore not part of this pull request.

### Problems found in the released code

1. `airsim_multiagent_client.cpp:114,191`: comma missing after the format string of `ROS_INFO`, so the drone
   client does not compile. The authors corrected both lines in GATSBI (lines 113 and 190 of the same file).
2. `octomap_server` cannot be built: it needs `hector_moveit_navigation` and `gtsp`, which are not included,
   and its `cfg` folder is excluded by `octomap_mapping/.gitignore`.
3. `pointr_reconstruction_multiagent.py:582-595`: visited poses are joined with `np.concatenate(axis=0)` as
   one-dimensional arrays, so two poses give shape (6,), not (2, 3). Line 480 then compares a candidate with
   single numbers. In a small check, the distance of a pose to itself was 16.6 instead of 0. The rule against
   repeated views therefore does not do what it seems to intend.
4. GATSBI's AirSim wrapper (another repository, not changed in this image): the camera tf frames have no drone
   prefix. If both drones use the same camera names (as the topic names here suggest), each overwrites the
   other's camera pose. A minimal tf test with two publishers put each image at the other drone's position, 4 m
   away. The authors' settings may avoid it.
5. The README does not mention the missing scripts, settings, weights or versions.
6. In Table I, "improvement" is the difference divided by the mean of both counts (all 20 rows match, and their
   average is the 19.41 % of the text). Relative to the baseline the average is 21.9 %.

## How to reproduce

```bash
git clone -b osrr-replication https://github.com/OpenSourceRoboticsRepos/raaslab__MAP-NBV.git
cd raaslab__MAP-NBV
docker/fetch_data.sh <data>                       # 0.4 to 0.6 GB
docker build -t mapnbv:demo .
# Fig. 6, seed 0, 15 to 20 minutes with 3 worker processes
docker run --rm -v <data>:/data:ro mapnbv:demo
# other seeds (seed 1 prints FAIL)
docker run --rm -v <data>:/data:ro mapnbv:demo docker/run_demo.sh shapenet --seeds 1
```

## Limitations / notes

- Not `success`: the multi-robot view selection is ours, the objects are not the paper's, and one comparison
  failed. A difference from the paper may come from our re-implementation.
- From the paper: 36 candidate views (three circles, steps of 30 degrees, their radii and heights), hidden point
  removal, the choice of the closest view above the threshold. Not stated there and taken from the Pred-NBV code:
  information threshold 0.90, new-point distance 0.01, hidden point removal radius of 100 diameters, field of
  view of 90 degrees.
- Differences from the Pred-NBV code: we count visible points, not occupied image pixels; the distance 0.01 is
  relative to the radius of the observed cloud; the prediction is not aligned to the observation with ICP.
- Our own choice: the robots start at a random angle, 5 degrees apart, at 1.5 times the object radius (the paper
  says "close to each other").
- All robots are always connected here, so MAP-NBV equals a central greedy choice. Limited communication
  range, the decentralised part of the method, was not tested.
- The demo's default is seed 0, which passes; seed 1 does not. This is stated so that the demo's PASS is not
  read as "always".
- The real-world flight of the paper (Fig. 7) cannot be replicated.

## Reviewer note (main session, 2026-12-23)

- Result `partial` confirmed: the view selection is our re-implementation, the objects are our choice, and Table I (AirSim) was not replicated.
- All eight team/seed comparisons, the pooled gains, the medians, the win counts and the intervals were recomputed from the raw files with a separate script and agree with the tables.
- **The +20.3 % for 2 robots includes seeds 2 and 3, which were added after seed 1 had failed.** With the two planned seeds alone the gain is +7.9 %, below the limit of 10 %. For 4 and 6 robots only the planned seeds were run.
- The criterion was written at 04:21, before the first benchmark (finished at 04:55), and was not changed. The demo runs seed 0, which passes; seed 1 fails.
- Confirmed in the source: the missing commas in `airsim_multiagent_client.cpp`, the ignored `octomap_server/cfg`, the missing view-selection scripts, and the poses joined as one-dimensional arrays. The "improvement" of Table I is the difference divided by the mean of both counts (checked on the 747 row: 19.26 %).
- The planning times in the first version of this log did not match the saved files and were corrected (4.3 s for both methods with 4 robots, 4.8 and 5.0 s with 6). The conclusion is the same: the speed claim is not reproduced.
- Added while preparing the pull request: the formula of Table I was checked on all 20 rows; the gains with squared distances were computed; the origin of the planner constants was checked against the paper and the Pred-NBV code (the 36 candidates are in the paper, an earlier version of this log said otherwise); the AirSim trials with a GPU were made.
- The gains with squared distances were recomputed from the raw files and agree. With them the 2-robot result does not hold for the planned seeds (+0.8 %, seed 1: -43.0 %); the 4- and 6-robot results do. The branch was built from a fresh clone.
