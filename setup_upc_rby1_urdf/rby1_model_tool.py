#!/usr/bin/env python3
"""Inspect, back up and switch the robot model (URDF) that the RBY1 controller uses.

The RBY1 controller (UPC) enforces joint limits and computes dynamics from the URDF
selected by the robot parameter "model_name". Changing the model:
  1. import_robot_model(name, urdf)  -> stores the URDF on the robot under a new name
  2. set_parameter("model_name", ...) -> selects it (written to the robot's DB)
  3. power-cycle the robot           -> the controller loads it at boot
Previously imported models stay on the robot, so "revert" is just selecting the old name.

Usage (Python with rby1_sdk, e.g. ~/miniconda3/envs/cholin/bin/python):
  rby1_model_tool.py status                       # active model name + head/torso/arm limits
  rby1_model_tool.py backup  [-o out.urdf]        # download the active URDF
  rby1_model_tool.py apply   FILE.urdf NAME       # import FILE as NAME and select it
  rby1_model_tool.py revert  NAME                 # select an already imported model
Robot address: --address HOST:PORT, or the environment variable RBY1_ADDRESS
(e.g. export RBY1_ADDRESS=<ROBOT_IP>:50051). The address is not stored in this repo.
apply/revert ask for confirmation unless --yes is given. Reboot the robot afterwards,
then run "status" to check that the new limits are active.

Requirements / source:
  Uses the Rainbow Robotics rby1-sdk Python API (https://github.com/RainbowRobotics/rby1-sdk,
  Apache License 2.0): create_robot, connect, get_parameter, set_parameter,
  get_robot_model, import_robot_model. The string-parameter quoting follows the
  set_parameter docstring example in rby1-sdk. Tested with rby1-sdk 0.10.2 on the PC
  against robot software 0.10.7 (2026-12-08). This script contains no rby1-sdk code.

Example (2026-12-08 neck upgrade):
  rby1_model_tool.py apply rby1_261208_head_updated.urdf rby1_261208_head_updated
  # rollback:
  rby1_model_tool.py revert temp_ee_mass_up
"""
import argparse
import datetime
import json
import math
import os
import sys
import xml.etree.ElementTree as ET

import rby1_sdk as rby

WATCH = ["head_0", "head_1", "torso_2", "torso_5", "right_arm_6", "left_arm_6"]


def connect(address):
    robot = rby.create_robot(address, "m")
    if not robot.connect():
        sys.exit(f"cannot connect to {address}")
    return robot


def model_name(robot):
    raw = robot.get_parameter("model_name")
    try:
        return json.loads(raw)
    except (TypeError, ValueError):
        return raw


def limits(urdf_text):
    root = ET.fromstring(urdf_text)
    out = {}
    for j in root.findall("joint"):
        lim = j.find("limit")
        if j.get("name") in WATCH and lim is not None:
            out[j.get("name")] = (float(lim.get("lower")), float(lim.get("upper")))
    return root.get("name"), out


def print_limits(title, urdf_text):
    name, lim = limits(urdf_text)
    print(f"{title}  (<robot name=\"{name}\">)")
    for j in WATCH:
        if j in lim:
            lo, hi = lim[j]
            print(f"  {j:12s} {math.degrees(lo):8.1f} .. {math.degrees(hi):7.1f} deg")


def confirm(args, text):
    print(text)
    if args.yes:
        return
    if input("Proceed? [y/N] ").strip().lower() != "y":
        sys.exit("aborted, nothing changed")


def select(robot, name):
    ok = robot.set_parameter("model_name", json.dumps(name))
    now = model_name(robot)
    print(f"set model_name -> {ok}; robot now reports model_name = {now!r}")
    if now != name:
        sys.exit("model_name did not change")
    print("Power-cycle the robot, then run 'status' to confirm the new limits are active.")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--address", default=os.environ.get("RBY1_ADDRESS"),
                   help="robot HOST:PORT (default: $RBY1_ADDRESS)")
    p.add_argument("--yes", action="store_true", help="do not ask for confirmation")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    b = sub.add_parser("backup")
    b.add_argument("-o", "--output")
    a = sub.add_parser("apply")
    a.add_argument("urdf")
    a.add_argument("name")
    r = sub.add_parser("revert")
    r.add_argument("name")
    args = p.parse_args()
    if not args.address:
        p.error("robot address not set: export RBY1_ADDRESS=<ROBOT_IP>:50051 or pass --address")

    robot = connect(args.address)
    current = model_name(robot)
    print(f"robot {args.address}: active model_name = {current!r}")

    if args.cmd == "status":
        print_limits("active model limits:", robot.get_robot_model())

    elif args.cmd == "backup":
        out = args.output or f"rby1_backup_{current}_{datetime.datetime.now():%y%m%d_%H%M%S}.urdf"
        with open(out, "w") as f:
            f.write(robot.get_robot_model())
        print(f"saved {out}")

    elif args.cmd == "apply":
        with open(args.urdf) as f:
            text = f.read()
        ET.fromstring(text)  # refuse malformed XML before touching the robot
        if args.name == current:
            sys.exit(f"'{args.name}' is the active model; pick a new name so the old one stays for rollback")
        print_limits("current (on robot):", robot.get_robot_model())
        print_limits(f"new ({args.urdf}):", text)
        confirm(args, f"\nImport {args.urdf} as '{args.name}' and select it (was '{current}')."
                      f"\nRollback later with: revert {current}")
        backup = f"rby1_backup_{current}_{datetime.datetime.now():%y%m%d_%H%M%S}.urdf"
        with open(backup, "w") as f:
            f.write(robot.get_robot_model())
        print(f"backup of the current model: {backup}")
        if not robot.import_robot_model(args.name, text):
            sys.exit("import_robot_model failed; model_name not changed")
        print(f"imported '{args.name}'")
        select(robot, args.name)

    elif args.cmd == "revert":
        confirm(args, f"Select model '{args.name}' (was '{current}').")
        select(robot, args.name)


if __name__ == "__main__":
    main()
