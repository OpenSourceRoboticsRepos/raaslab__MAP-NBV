# MAP-NBV (IROS 2024): ROS Melodic, MoveIt, AirSim 1.6.0 client, PoinTr-C (CPU inference).
#   docker/fetch_data.sh <data>                              # weights and 25 ShapeNet clouds (about 0.4 GB)
#   docker build -t mapnbv:demo .
#   docker run --rm -v <data>:/data:ro mapnbv:demo           # Fig. 6 comparison, CPU
# The ROS packages of the AirSim experiment are built too, but no AirSim run is included.
FROM ros:melodic-perception-bionic

ENV DEBIAN_FRONTEND=noninteractive
SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# snapshots.ros.org answers 403: use packages.ros.org with the current signing key
RUN rm -f /etc/apt/sources.list.d/*.list \
    && apt-get update && apt-get install -y --no-install-recommends curl ca-certificates gnupg \
    && curl -fsSL --retry 5 https://raw.githubusercontent.com/ros/rosdistro/master/ros.key \
       | gpg --dearmor -o /usr/share/keyrings/ros-archive-keyring.gpg \
    && echo "deb [signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] http://packages.ros.org/ros/ubuntu bionic main" \
       > /etc/apt/sources.list.d/ros1-latest.list \
    && apt-get -o Acquire::Retries=5 update \
    && apt-get -o Acquire::Retries=5 install -y --no-install-recommends \
        ros-melodic-moveit ros-melodic-joint-state-publisher ros-melodic-robot-state-publisher ros-melodic-xacro \
        ros-melodic-octomap-ros ros-melodic-octomap-msgs ros-melodic-octomap ros-melodic-hector-sensors-description \
        ros-melodic-mavros-msgs ros-melodic-geographic-msgs ros-melodic-tf2-sensor-msgs \
        ros-melodic-tf2-geometry-msgs ros-melodic-joy ros-melodic-tf-conversions \
        python-catkin-tools python-pip python-numpy python-opencv \
    && rm -rf /var/lib/apt/lists/*
RUN apt-get update && apt-get -o Acquire::Retries=5 install -y --no-install-recommends \
        g++-8 git unzip rsync procps python3-pip python3-dev libgomp1 libgl1 \
    && rm -rf /var/lib/apt/lists/*

# Python 2 (ROS nodes) and Python 3.6 (PoinTr, planner, AirSim client)
RUN pip2 install --no-cache-dir python-lzf==0.2.4 pypcd==0.1.1
RUN python3 -m pip install --no-cache-dir "pip==21.3.1" "setuptools==59.6.0" wheel \
    && python3 -m pip install --no-cache-dir --retries 10 --timeout 60 torch==1.10.2+cpu torchvision==0.11.3+cpu \
        -f https://download.pytorch.org/whl/cpu/torch_stable.html
RUN python3 -m pip install --no-cache-dir --retries 10 --timeout 60 numpy==1.19.5 scipy==1.5.4 \
        addict==2.4.0 matplotlib==3.3.4 pandas==1.1.5 scikit-learn==0.24.2 tqdm==4.64.1 pillow==8.4.0 \
        timm==0.4.12 easydict==1.9 PyYAML==5.4.1 plotly==5.6.0 msgpack-rpc-python==0.4.1 \
        opencv-contrib-python-headless==4.5.4.60 tensorboardX==2.5.1 h5py==3.1.0 transforms3d==0.4.1 \
    && python3 -m pip install --no-cache-dir --no-build-isolation --no-deps airsim==1.6.0 open3d==0.15.2

# The authors' scripts use fixed /home/user paths
RUN useradd -m -u 1000 user && mkdir -p /home/user/Code /home/user/catkin_ws/src

# AirSim 1.6.0 (the version closest to the authors' ROS wrapper): client library sources, rpclib and Eigen as in its setup.sh
RUN cd /home/user/Code && git clone -q --depth 1 -b v1.6.0-linux https://github.com/microsoft/AirSim \
    && cd AirSim && rm -rf .git Unreal Unity docs && mkdir -p external/rpclib \
    && curl -fsSL --retry 5 -o /tmp/rpclib.zip https://github.com/rpclib/rpclib/archive/v2.3.0.zip \
    && unzip -q /tmp/rpclib.zip -d external/rpclib && rm /tmp/rpclib.zip \
    && ln -s rpclib-2.3.0 external/rpclib/rpclib-2.2.1 \
    && curl -fsSL --retry 5 -o /tmp/eigen.zip https://gitlab.com/libeigen/eigen/-/archive/3.3.7/eigen-3.3.7.zip \
    && unzip -q /tmp/eigen.zip -d /tmp && mkdir -p AirLib/deps/eigen3 \
    && mv /tmp/eigen-3.3.7/Eigen AirLib/deps/eigen3/ && rm -rf /tmp/eigen*

# The modified airsim_ros_pkgs wrapper comes from the authors' GATSBI repository (it publishes the
# segmented lidar that this repository needs)
RUN git clone -q https://github.com/raaslab/GATSBI /tmp/gatsbi \
    && git -C /tmp/gatsbi checkout -q be7d100 \
    && cp -r /tmp/gatsbi/airsim_ros_pkgs /home/user/catkin_ws/src/ && rm -rf /tmp/gatsbi \
    && git clone -q https://github.com/yuxumin/PoinTr /home/user/Code/PoinTr \
    && git -C /home/user/Code/PoinTr checkout -q 2e53e72 && rm -rf /home/user/Code/PoinTr/.git \
    && git clone -q --depth 1 -b kinetic-devel https://github.com/tu-darmstadt-ros-pkg/hector_quadrotor /tmp/hq \
    && cp -r /tmp/hq/hector_quadrotor_description /home/user/catkin_ws/src/ && rm -rf /tmp/hq

COPY airsim_moveit_config /home/user/catkin_ws/src/airsim_moveit_config
COPY airsim_moveit_navigation /home/user/catkin_ws/src/airsim_moveit_navigation
COPY basic_next_best_view /home/user/catkin_ws/src/basic_next_best_view
COPY depth_image_proc /home/user/catkin_ws/src/depth_image_proc
COPY octomap_mapping /home/user/catkin_ws/src/octomap_mapping
COPY point_cloud_processing /home/user/catkin_ws/src/point_cloud_processing
COPY docker/patch_sources.py /tmp/patch_sources.py

RUN python3 /tmp/patch_sources.py /home/user/catkin_ws/src && cd /home/user/catkin_ws \
    && catkin config --extend /opt/ros/melodic --cmake-args -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_C_COMPILER=gcc-8 -DCMAKE_CXX_COMPILER=g++-8 \
    && catkin build --no-status -p1 -j2 airsim_ros_pkgs airsim_moveit_navigation
# octomap_server/cfg is excluded by the repository's own .gitignore: take it from the authors' GATSBI repository
RUN cd /home/user/catkin_ws && mkdir -p src/octomap_mapping/octomap_server/cfg \
    && curl -fsSL --retry 5 -o src/octomap_mapping/octomap_server/cfg/OctomapServer.cfg \
        https://raw.githubusercontent.com/raaslab/GATSBI/be7d100592e330eebb7e9cda4cc4c47861dc5e7f/GATSBI/3D_bridge_meshes/octomap_mapping/octomap_server/cfg/OctomapServer.cfg \
    && chmod +x src/octomap_mapping/octomap_server/cfg/OctomapServer.cfg \
    && catkin build --no-status -p1 -j2 octomap_server basic_next_best_view depth_image_proc \
        airsim_moveit_config hector_quadrotor_description \
    && catkin build --no-status -p1 -j2 --no-deps point_cloud_processing --make-args point_cloud_merge_node

COPY docker /home/user/map_nbv/docker
COPY set_segmentation.py /home/user/map_nbv/set_segmentation.py
RUN g++-8 -O3 -mpopcnt -shared -fPIC -o /home/user/map_nbv/docker/shapenet/liboptimal.so \
        /home/user/map_nbv/docker/shapenet/optimal.cpp \
    && mkdir -p /data /out && chown -R user:user /home/user /out

# used by hector_quadrotor_description's xacro files, which MoveIt loads as robot_description
RUN apt-get update && apt-get -o Acquire::Retries=5 install -y --no-install-recommends ros-melodic-hector-xacro-tools \
    && rm -rf /var/lib/apt/lists/*

ENV OUT_DIR=/out OMP_NUM_THREADS=1
WORKDIR /home/user/map_nbv
USER user
CMD ["/home/user/map_nbv/docker/run_demo.sh"]
