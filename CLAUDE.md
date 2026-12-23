# CLAUDE.md

## What this is
MAP-NBV (IROS 2024): two or more drones choose their next views of an object. PoinTr-C completes the observed point
cloud; candidate views on three circles are scored by the predicted points they would newly show; the drones pick in
turn (sequential greedy), each taking the closest view with at least a fraction lambda of the best gain. ROS 1 Melodic,
MoveIt (RRT-Connect), OctoMap, AirSim. No tests, no data and no weights in the repository.

## Architecture (MAP-NBV path)
- `airsim_moveit_navigation/src/pointr_reconstruction_multiagent.py` (Python 2): main loop. Merges the depth clouds of
  both drones, calls PoinTr and the planner scripts through `os.system` with fixed `/home/user/...` paths, asks for an
  RRT path to every candidate, commands the drones, stops when old/new points > 0.95.
- `airsim_multiagent_client.cpp`: take-off and motion commands. `AirSim_Navigator.cpp`: RRT-Connect through MoveIt.
- `depth_segmentation.cpp` + `depth_image_proc`: segmented depth to cloud. `point_cloud_processing`: lidar merge for MoveIt.
- `multiagent_baseline_nbv.py` + `basic_next_best_view` + `octomap_server`: the frontier baseline.
- Frames: `world_ned`, `world_enu`, `pointr` (y up, ShapeNet convention). drone_2 starts 4 m along NED x.

## Missing in the repository
`find_multiagent_candidate_poses.py`, `find_multiagent_nbv.py`, `PoinTr/filter_pc.py`, `voxel_filter*.py`, the changed
PoinTr test script, AirSim `settings.json`, the object models and the ShapeNet experiment (Fig. 6).
`airsim_multiagent_client.cpp` does not compile as committed (two missing commas).

## Docker
- `Dockerfile`: ROS Melodic image; build fixes are applied to a copy by `docker/patch_sources.py`. The modified
  `airsim_ros_pkgs` comes from the authors' GATSBI repository, planner constants from their Pred-NBV repository.
- `docker/fetch_data.sh <data>`: PoinTr-C weights, 25 ShapeNet-55 clouds.
- `docker/shapenet/`: `pointr_c.py` (inference), `planner.py` (re-implemented view selection), `benchmark.py` (Fig. 6).
- `docker/run_demo.sh shapenet`. The AirSim part (Table I) is not included: short GPU trials with a
  stand-in object stopped after the first planned flight, see `docker/REPLICATION_LOG.md`.
