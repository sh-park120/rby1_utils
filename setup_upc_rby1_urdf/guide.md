# RB-Y1 neck upgrade: applying the new model to the robot

Written: 2026-12-08
Robot: RB-Y1 M (`<ROBOT_IP>`, gRPC `:50051`, web UI `http://<ROBOT_IP>:5173/control-pannel`)
This folder: `setup_upc_rby1_urdf/` in the `rby1_utils` repository

The robot's IP address is deliberately not stored in this repository. Set it with the `RBY1_ADDRESS` environment variable (section 3).

---

## 0. Summary

- **Problem:** the neck was replaced with the new one (yaw ±170°), but the web UI still stops head yaw at ±30°.
- **Cause:** the robot controller (UPC) was still running a URDF with the **old pan-tilt neck** (`model_name` `temp_ee_mass_up`, `<robot name="RBY1_M_v1.1">`). In that URDF, `head_0` is limited to ±0.523 rad (±30°).
- **Fix:** upload a URDF in which only the neck has been replaced (`rby1_261208_head_updated.urdf`), select it, and power-cycle the robot.
- **The web UI is not the problem.** It follows the limits of the model that the controller has loaded.

---

## 1. Background

### 1-1. Official RB-Y1 M model versions (rby1-sdk `main`, SDK v0.10.2)

| Version | Neck | Wrist and gripper |
|---|---|---|
| v1.0 / v1.1 | Pan-tilt (yaw ±30°, pitch −20°…+90°) | Old wrist (`LINK_19_v1.1` etc.) |
| **v1.2** | **New neck (yaw ±170°, pitch ±120°)** | Old wrist |
| v1.3 | New neck (same as v1.2) | New wrist (`_WY/_WP/_WR`), new gripper |

- From v1.1 to v1.2, **only the neck** changes. From v1.2 to v1.3, **only the wrist and gripper** change.
- Our robot (old wrist + new neck) is **exactly the official v1.2 configuration**.
- **Do not use the v1.3 URDF.** Its wrist geometry is different (for example, the arm_4 offset changes from 0.256 m to 0.3095 m), so the arm kinematics would be wrong.

### 1-2. What the previous robot model was

- `model_name` = `temp_ee_mass_up`
- It is the **official v1.1 URDF (SDK v0.9.0 / v0.10.0) with a single change:**
  - `ee_left` and `ee_right` (gripper bodies) mass: 0.467 kg → **0.967 kg** (+0.5 kg each)
  - Centre of mass and inertia were not changed.
- **The Zivid and the other cameras are not in the model.** Who added the +0.5 kg at the end effectors, and why, still has to be confirmed within the team.

### 1-3. What changes in the neck (both yaw and pitch)

| Item | Old (pan-tilt) | New neck (official v1.2) |
|---|---|---|
| `head_0` yaw range | ±30° | **±170°** |
| `head_1` pitch range | −20° … +90° | **±120°** |
| Yaw axis height (`head_0` origin z) | 0.02 m | **0.08 m** |
| Neck link masses (`link_head_0/1/2`) | 0.076 / 0.075 / 0.036 kg (about 0.19 kg in total) | 0.64 / 0.68 / 0.14 kg (about 1.46 kg in total) |
| Centre of mass, inertia | Pan-tilt values | New-neck values |
| Meshes | `PAN_TILT_1~3` | `NECK_0~2` |
| effort | 1000 | 31 |

### 1-4. Why changing the URDF is enough

1. The robot controller (UPC) can store several URDFs, **each under a name**.
2. The `model_name` parameter selects which one is used.
3. At boot, the controller loads that URDF and uses it for:
   - **Joint limits:** commands beyond `<limit lower/upper>` are clipped or rejected. This is why yaw stopped at ±30°.
   - **Dynamics:** gravity compensation and torques are computed from the masses, centres of mass, inertias and joint positions.
4. The web UI and SDK commands all go through this controller, so changing the model applies everywhere at once.

**Why widening only the range is not enough:** with a wider range alone, the head would turn, but the controller would still assume a neck of about 0.19 kg. The real neck is about 1.46 kg, so the 1.3 kg difference would cause errors in gravity compensation and in the upper-body torques. That is why the masses and the height are replaced as well.

> Note: that the controller loads the model at boot was inferred from how the SDK behaves. It was confirmed on 2026-12-08: after the reboot, `status` reported the new limits (section 9).

---

## 2. Files in this folder

| File | Contents |
|---|---|
| `rby1_model_tool.py` | Script to inspect, back up, apply and revert the robot model |
| `rby1_261208_head_updated.urdf` | **The new model for the robot.** The previous robot model with only the five neck blocks (`head_0`, `head_1`, `link_head_0~2`) replaced by the official v1.2 ones. Comments at the top of the file and before every changed block |
| `rby1_261208_robot_backup_temp_ee_mass_up.urdf` | Backup of the previous robot model (`temp_ee_mass_up`) |
| `guide.md` | This document |

The repository root contains `README.md`, `THIRD_PARTY_NOTICES.md` (attribution), `LICENSES/Apache-2.0_rby1-sdk.txt` (rby1-sdk license text) and `.gitignore`.
Files the tool writes automatically (`rby1_backup_*.urdf`) and `my.urdf` are listed in `.gitignore` and are not committed. Only one backup, `rby1_261208_robot_backup_temp_ee_mass_up.urdf`, is in the repository. All the backups have the same content.

**Not changed** in `rby1_261208_head_updated.urdf`:
- Torso and arm joint limits (section 6, pending the manufacturer's answer)
- Any mass other than the neck (including the +0.5 kg end effectors)
- Camera masses (Zivid etc.; not modelled)

---

## 3. Using the script

Use a Python environment with `rby1_sdk` installed (tested with rby1-sdk 0.10.2).

```bash
# Robot address (once per shell, or add it to ~/.bashrc)
export RBY1_ADDRESS=<ROBOT_IP>:50051

cd rby1_utils/setup_upc_rby1_urdf
PY=python   # a Python that has rby1_sdk

$PY rby1_model_tool.py status          # active model name and head/torso/arm limits (read-only)
$PY rby1_model_tool.py backup          # save the active robot model to a file (read-only)
$PY rby1_model_tool.py backup -o my.urdf
$PY rby1_model_tool.py apply <file.urdf> <new_name>   # upload and select (asks y/N)
$PY rby1_model_tool.py revert <name>                  # select a model already on the robot (asks y/N)
```

### `apply <file.urdf> <new_name>`: the file name and the model name are different things

| Name | What it is | Example |
|---|---|---|
| `<file.urdf>` | **A file path on the PC.** Decides what content is uploaded | `rby1_261208_head_updated.urdf` |
| `<new_name>` | **The model name stored on the robot.** This is the value of the robot's `model_name` parameter | `rby1_261208_head_updated` |
| `<robot name="...">` inside the URDF | A label only, not used to select the model. `status` prints it, which helps to check which file is loaded | `rby1_261208_head_updated` |

- The robot never sees the PC file name. It receives the file's **content** and stores it as `<new_name>`.
- The name shown by `status`, the name given to `revert <name>`, and `temp_ee_mass_up` are all **names on the robot**.
- **Recommended:** use the file name without `.urdf`, so you can always tell which file a robot model came from. Use only letters, digits and `_`.
- **Rules**
  - You cannot use the name of the active model (for example `temp_ee_mass_up`); the script refuses. Overwriting the active model would leave nothing to roll back to.
  - When you upload an edited file, use a **new name every time**, for example `rby1_261209_head_updated_pitchlimited`.
  - The script only blocks the **active** name. Reusing the name of another model uploaded earlier may overwrite that model.

### Options

- `--address HOST:PORT`: robot address. Defaults to the `RBY1_ADDRESS` environment variable. If neither is set, the script exits with a message.
- `--yes`: skip the confirmation prompt. **Do not use it the first time.**

### Safeguards

- Always asks y/N before changing anything on the robot.
- Refuses malformed URDF files without touching the robot.
- Refuses to upload under the active model's name, so the original model stays available for rollback.
- Every `apply` first saves the current robot model as `rby1_backup_<model_name>_<date_time>.urdf` in the current directory.

**Test status (2026-12-08):** `status`, `backup` and `apply` have been run successfully on the real robot, and the new limits were active after the reboot (section 9). `revert` has not been run yet.

---

## 4. Step-by-step procedure

### Step 1. Preparation (at the robot)

- [ ] **Clear the area around the robot**, especially around the head: cables, camera brackets, people.
- [ ] **Check the neck cables:** turn the new neck by hand towards ±170° and make sure the camera cables (Zivid etc.) are not pulled or twisted. If the cables are short, **they are the real limit, not the software range.**
- [ ] **Check pitch clearance:** make sure the head and cameras do not hit the torso or brackets at pitch ±120°. If they do, make a URDF with a narrower range before applying (section 5).
- [ ] Locate the emergency stop.
- [ ] Make sure nobody else is using the robot. A model change needs a reboot.

### Step 2. Record the current state (read-only, no effect on the robot)

```bash
$PY rby1_model_tool.py status
$PY rby1_model_tool.py backup
```

- [ ] Check that `status` shows (before the upgrade):
  ```
  active model_name = 'temp_ee_mass_up'
  head_0  -30.0 .. 30.0 deg
  head_1  -20.1 .. 90.0 deg
  ```
- [ ] If it shows something else, **stop.** Someone may have changed the model already. Find out what changed first.

### Step 3. Apply the new model

```bash
$PY rby1_model_tool.py apply rby1_261208_head_updated.urdf rby1_261208_head_updated
```

- [ ] Check the comparison table that is printed:
  - `head_0`: -30 .. 30 → **-170 .. 170**
  - `head_1`: -20.1 .. 90 → **-120 .. 120**
  - `torso_2`, `torso_5`, `right_arm_6`, `left_arm_6`: **unchanged** (must not change)
- [ ] If it is correct, enter `y`.
- [ ] Check these three lines in the output:
  - `backup of the current model: rby1_backup_temp_ee_mass_up_....urdf`
  - `imported 'rby1_261208_head_updated'`
  - `robot now reports model_name = 'rby1_261208_head_updated'`
- [ ] If you see `import_robot_model failed` or `model_name did not change`, **stop.** The robot is unchanged or only partly changed. See section 7.

### Step 4. Reboot

- [ ] Power the robot off and on again.
- [ ] Once it is up, check:
  ```bash
  $PY rby1_model_tool.py status
  ```
  - `active model_name = 'rby1_261208_head_updated'`
  - `<robot name="rby1_261208_head_updated">`
  - `head_0 -170.0 .. 170.0`, `head_1 -120.0 .. 120.0`
- [ ] If the name changed but the limits are still ±30°, see section 7.

### Step 5. Open RViz (watch the real robot)

In another terminal (kflex2 workspace, see section 8):

```bash
cd ~/sh/kflex2_ws && source install/setup.bash
ros2 launch kflex2_visualization rby1.launch.py address:=$RBY1_ADDRESS
```

- It only **reads** the robot state and shows it in RViz at 30 Hz. It sends no commands.
- Check that the RViz model has the same pose as the real robot.

### Step 6. Move the neck (in small steps)

- [ ] Using the web UI or the SDK, **increase yaw step by step:** 30° → 45° → 60° → 90° → 120° → 150° → 170°.
  - At each step, check cable tension, unusual noise, vibration and error messages.
  - Move especially slowly near the end of the range (±170°).
- [ ] Then **move pitch step by step:** 0° → ±30° → ±60° → ±90° → ±120°.
  - Stop just before the head would touch the torso or a camera. Write down that angle (you need it for section 5).
- [ ] Hold the neck in several poses and check that the torso does not sag or shake. This checks the gravity compensation.
- [ ] If anything goes wrong, press the emergency stop and go to step 7.

### Step 7. Roll back (if there is a problem)

```bash
$PY rby1_model_tool.py revert temp_ee_mass_up
# after the reboot
$PY rby1_model_tool.py status      # check that head_0 is back to ±30°
```

- The previous model is still stored on the robot, so selecting its name is enough.

### Step 8. Update the PC-side URDFs (after the robot is done)

If the neck in the PC-side models differs from the robot, IK, RViz and camera pose calculations will be off.

- [ ] `~/dsc_teleop/rviz/description/urdf/rby1m_model_v1.2.urdf`
  - Called v1.2, but **its content is v1.1 (pan-tilt neck).** Replace the neck.
- [ ] `~/Desktop/DSC/darpa_surgical_challenge/src/team_registration/urdf/rby1_m_v1_2_head_chain.urdf`
  - Its `head_0` range is ±0.523. The new yaw axis is **6 cm higher** (0.02 → 0.08 m), so the camera extrinsics and registration results must be checked again.
- [ ] `kflex2_description/urdf/rby1/model_v1.2.urdf` in `~/sh/kflex2_ws`
  - Already the official v1.2 (new neck). Use it as it is.
- [ ] `kflex2_visualization/launch/kflex2.launch.py` in `~/sh/kflex2_ws`
  - Has an uncommitted change that makes RBY1 its default model. RBY1 now has its own `rby1.launch.py`, so reverting is recommended:
    ```bash
    git -C ~/sh/kflex2_ws/src/kflex2 checkout kflex2_visualization/launch/kflex2.launch.py
    ```
- [ ] `~/sh/darpa_surgical_challenge/src/robot_description/urdf/third_party/rby1m/model_v1_3.urdf`
  - An older copy with the neck at ±90°. Do not use it as a reference for our robot.

---

## 5. If the pitch range has to be narrower

If step 1 or step 6 shows that pitch ±120° is unsafe, make a new file with only the range changed:

1. Copy `rby1_261208_head_updated.urdf` under a new name, for example `rby1_YYMMDD_head_updated_pitchlimited.urdf`.
2. Change `<limit lower=... upper=...>` in `<joint name="head_1">` to the measured safe range. The unit is **rad**; for example −20° → `-0.349`, +90° → `1.571`.
3. Describe the change and the reason in the comment at the top of the file.
4. Apply it with `apply <new file> <new name>`. Use a **new name every time**.

---

## 6. Pending: questions for the manufacturer (Rainbow Robotics)

The torso and arm limits in the robot model differ from the latest official v1.2. **Do not change them until the manufacturer has answered.**

| Joint | Robot model (current) | Latest official | Official change |
|---|---|---|---|
| `torso_2` | −150° … +90° | −140° … +80° | SDK v0.10.1 "correct" (a **narrowing**, safety-related). The darpa_surgical_challenge repository also uses it (commit `8304429`) |
| `torso_5` | ±135° | ±170° | SDK v0.10.2 "widen" |
| `right_arm_6`, `left_arm_6` | ±155° | ±170° | SDK v0.10.2 "widen" |

**Questions to ask**
1. What are the correct ranges of these three joints for our hardware (old wrist + new neck = v1.2 configuration)?
2. Can the official new-neck ranges (yaw ±170°, pitch ±120°) be used on our robot as they are, with the cameras and cables attached?
3. Do the neck motor drivers or firmware have their own angle limits (in case changing the URDF is not enough)?
4. How should the end-effector mass (+0.5 kg) and the Zivid/camera masses be put into the model?

---

## 7. Troubleshooting

| Symptom | What to check |
|---|---|
| `apply` prints `import_robot_model failed` | Robot connection and SDK versions (PC rby1-sdk 0.10.2 / robot 0.10.7). `model_name` has not been changed |
| `apply` prints `model_name did not change` | The model was uploaded but not selected. Check with `status`, then select it again with `revert rby1_261208_head_updated` |
| After the reboot the name changed but the limit is still ±30° | Make sure the reboot was complete (power fully off). If it persists, the limit may be in the **motor drivers or firmware**; ask the manufacturer (section 6, question 3) |
| The web UI allows the wider range but the neck stops part-way | Check for snagged cables or mechanical contact. Stop immediately and `revert` |
| The torso sags or shakes depending on the neck pose | The masses or centres of mass may not match the hardware. `revert`, then ask the manufacturer |
| Meshes do not show in RViz | Mesh paths in the URDF must start with `file://` or `package://` |
| The RViz model does not move | Check that `ros2 topic hz /joint_states` shows about 30 Hz and that the launch log contains `connected to <ROBOT_IP>:50051` |

---

## 8. Sources and references

### Sources (details in `THIRD_PARTY_NOTICES.md` at the repository root)

- **Rainbow Robotics rby1-sdk**: https://github.com/RainbowRobotics/rby1-sdk
  - License: Apache License 2.0 (full text: `LICENSES/Apache-2.0_rby1-sdk.txt`)
  - Base model: `models/rby1m/urdf/model_v1.1.urdf` (identical in tags `v0.9.0` `d06bbf8` and `v0.10.0` `9af8a73`). Verified by comparing it with the model downloaded from the robot
  - New neck: `models/rby1m/urdf/model_v1.2.urdf`, `main` `dc2b2c3` (SDK v0.10.2; file last changed in `a910fe4`, 2026-11-27)
  - Version history: rby1-sdk `CHANGELOG.md` and GitHub releases (v0.9.0 "add initial m v1.3 model", v0.10.1 "correct the torso_2 joint limit", v0.10.2 "widen the torso_5, arm_6 and head joint ranges")
  - SDK API used by the script: `create_robot`, `connect`, `get_parameter`, `set_parameter`, `get_robot_model`, `import_robot_model`. Quoting of string parameters follows the `set_parameter` docstring example
- **Versions used:** rby1-sdk 0.10.2 on the PC, robot software 0.10.7
- The mesh files (`.dae`) are not in this repository. They are in rby1-sdk under `models/rby1m/urdf/meshes/`.

### References

- Official URDFs: `https://github.com/RainbowRobotics/rby1-sdk/tree/main/models/rby1m/urdf` (`model_v1.1.urdf`, `model_v1.2.urdf`, `model_v1.3.urdf`)
- The official v1.2 neck ranges are the values after SDK v0.10.2 (2026-11-30), "widen ... head joint ranges". The v1.2 file in older SDK releases may have narrower ranges.
- RViz files (in the separate `kflex2_ws` workspace, not in this repository)
  - `kflex2_visualization/launch/rby1.launch.py`
    - `source:=robot` (default): the real robot
    - `source:=gui`: sliders; needs `sudo apt install ros-jazzy-joint-state-publisher-gui`
  - `kflex2_visualization/scripts/rby1_joint_state_bridge.py`: node that publishes the robot state on `/joint_states` (read-only)

---

## 9. Work log

| Date | Action | Result |
|---|---|---|
| 2026-12-08 | Found the cause: `head_0` in robot model `temp_ee_mass_up` is ±30° | Confirmed |
| 2026-12-08 | Wrote `rby1_261208_head_updated.urdf` (neck replaced with official v1.2) | Compared with the previous model: only the five neck blocks differ |
| 2026-12-08 16:13 | First `apply` run (automatic backup `..._161310.urdf`) | Output not recorded |
| 2026-12-08 16:15 | `apply rby1_261208_head_updated.urdf rby1_261208_head_updated` | Success. `model_name` = `rby1_261208_head_updated` |
| 2026-12-08 | Step 4: reboot, then `status` | Success. `<robot name="rby1_261208_head_updated">`, `head_0` ±170°, `head_1` ±120° active |
| (next) | Step 6: increase yaw and pitch in small steps | To do |
| (next) | Step 8: update the PC-side URDFs | To do |
| (pending) | Torso and arm limits (section 6) | Waiting for the manufacturer |
