"""Build fixes applied to the COPY of the repository inside the image (the repository is not edited).

1. airsim_multiagent_client.cpp: two ROS_INFO calls lack the comma after the format string, so the
   file does not compile (the authors fixed the same lines in their GATSBI repository).
2. octomap_server: the package depends on hector_moveit_navigation and gtsp, which are not in the
   repository. Only the GATSBI executables use them; they are left out, and so are the dependencies.
3. airsim_nbv_planner is left out: MAP-NBV does not use it and it does not compile.
"""
import re
import sys
from pathlib import Path

root = Path(sys.argv[1])

src = root / "airsim_moveit_navigation/src/airsim_multiagent_client.cpp"
text = src.read_text()
fixed, n = re.subn(r'(collision free position: \[%\.2f, %\.2f, %\.2f\]\.") (freePosition)', r"\1, \2", text)
if n != 2:
    raise SystemExit("expected 2 ROS_INFO lines to fix, found %d" % n)
src.write_text(fixed)

# std:: and an include are missing in airsim_nbv_planner.cpp
cmake = root / "airsim_moveit_navigation/CMakeLists.txt"
text, n = re.subn(r"^(add_executable|target_compile_options|target_link_libraries)\(airsim_nbv_planner .*\)\s*$", "",
                  cmake.read_text(), flags=re.M)
if n != 3:
    raise SystemExit("airsim_nbv_planner: %d lines removed, expected 3" % n)
cmake.write_text(text)

GATSBI_ONLY = ("kevin", "airsim_GATSBI", "airsim_MODGATSBI", "hardware_offline_GATSBI", "sandBox", "baseline")
cmake = root / "octomap_mapping/octomap_server/CMakeLists.txt"
text = re.sub(r"^\s*(hector_moveit_navigation|gtsp)\s*$", "", cmake.read_text(), flags=re.M)
for name in GATSBI_ONLY:
    text, n = re.subn(r"^\s*(add_executable|target_link_libraries)\(%s .*\)\s*$" % name, "", text, flags=re.M)
    if n != 2:
        raise SystemExit("octomap_server target %s: %d lines removed, expected 2" % (name, n))
cmake.write_text(text)

xml = root / "octomap_mapping/octomap_server/package.xml"
xml.write_text(re.sub(r"^.*(hector_moveit_navigation|gtsp).*$", "", xml.read_text(), flags=re.M))
print("patched: 2 ROS_INFO lines, %d GATSBI-only targets removed" % len(GATSBI_ONLY))
