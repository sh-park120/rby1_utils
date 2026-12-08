# Third-party notices

## Rainbow Robotics rby1-sdk

- Repository: https://github.com/RainbowRobotics/rby1-sdk
- Copyright: Rainbow Robotics
- License: Apache License 2.0. Full text: [`LICENSES/Apache-2.0_rby1-sdk.txt`](LICENSES/Apache-2.0_rby1-sdk.txt)
- Upstream NOTICE: "This product includes software developed by Rainbow Robotics."

### What this repository uses from it

| File in this repo | What comes from rby1-sdk | Upstream source | Our changes |
|---|---|---|---|
| `setup_upc_rby1_urdf/rby1_261208_robot_backup_temp_ee_mass_up.urdf` | Whole file (URDF of the RB-Y1 M, downloaded from our robot on 2026-12-08) | `models/rby1m/urdf/model_v1.1.urdf`, tags `v0.9.0` (`d06bbf8`) and `v0.10.0` (`9af8a73`) | Not by us. The model on our robot already had `ee_left`/`ee_right` mass changed 0.46704998 → 0.96704998 kg (+0.5 kg each). Mesh paths are as on the robot |
| `setup_upc_rby1_urdf/rby1_261208_head_updated.urdf` | Base model as above, plus the neck blocks (`link_head_0/1/2`, `head_0`, `head_1`) | Neck: `models/rby1m/urdf/model_v1.2.urdf` at `main` `dc2b2c3` (SDK v0.10.2; file last changed in `a910fe4`, 2026-11-27) | Modified 2026-12-08: the neck blocks were replaced with the upstream v1.2 neck, the robot name was changed, and comments were added. The changes are listed in the file header |
| `setup_upc_rby1_urdf/rby1_model_tool.py` | No code copied. It calls the rby1-sdk Python API (`create_robot`, `get_parameter`, `set_parameter`, `get_robot_model`, `import_robot_model`) | rby1-sdk Python package 0.10.2 | — |

The mesh files referenced by the URDFs (`./meshes/*.dae`) are **not** included in this repository. They are in the rby1-sdk repository under `models/rby1m/urdf/meshes/`.

### Versions used

| Item | Version |
|---|---|
| rby1-sdk (PC, Python) | 0.10.2 |
| Robot software (UPC, from `get_robot_info().version`) | 0.10.7 |
| Upstream URDF snapshot (neck) | `main` @ `dc2b2c35cfc41f9dc0a2793540e94ec25566e8a1` (2026-11-30) |
