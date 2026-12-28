---
title: "Maya Arm IK-FK Automation — English Notes"
aliases:
  - Arm IK FK Automation English
  - Maya Arm Rigging Script Guide (English)
tags:
  - maya
  - rigging
  - python
  - ik-fk
layout: "default"
category: "Technical Art & Rigging"
permalink: "/notes/technical-art-rigging/maya-arm-ik-fk-automation-notes/"
---

This explains how to build an arm IK/FK rig from an existing bind skeleton using this script. It covers the expected scene setup, each build step, the generated controls and nodes, and the optional stretchy IK system.
## Scene Requirements and Naming

By default, the script expects these bind joint chains:

```text
L_clavicle
└── L_arm
    └── L_elbow
        └── L_wrist

R_clavicle
└── R_arm
    └── R_elbow
        └── R_wrist
```
## Scene Requirements and Script Notes

> [!warning] tip
Saving a copy of scene with binded skeleton before running this script is highly recommended. 

- The bind skeleton and skin weights must be prepared before running the script
- The script duplicates only the `arm`, `elbow`, and `wrist` joints into the IK and FK chains; twist joints are not duplicated
- Joint name suffixes are set in the UI and stored in `SOURCE_NAMES`. Enter the suffix only; the script adds the selected side prefix (`L_` or `R_`). Suffixes may contain underscores。
- The shoulder controller (`L_shoulder_CTRL` / `R_shoulder_CTRL`) is reused if it already exists in the scene; otherwise the script creates it and constrains it to the bind shoulder joint. Control names are fixed by convention and are not configurable in the UI
- Control circle radius values must be greater than zero
- When creating `Both`, the script adds a `fk2ik` attribute (value `0`-`1`) to the clavicle controller as FK/IK switch
- Optional stretchy IK can be enabled in the IK controls step
- If generated names already exist, the script stops instead of overwriting them
- To rebuild, use a clean scene or remove the generated nodes first; the script stops if output names already exist
## Using the Script

1. Choose the build sides (`Both`, `Left`, or `Right`) and build mode (`Both (IK/FK)`, `FK only`, or `IK only`)
2. Change bind joint names if needed
3. Can change control circle radius in the relevant steps (must be greater than 0).
4. Enable Stretchy IK if needed 
5. Set wrist orientation option if needed
6. Build each step in order or use `Build All Steps for Selected`
## Build Modes

Choose the build mode before Step 1. Changing modes does not remove nodes that have already been generated. Use a clean starting scene when rebuilding with a different mode.
## Generated Node Reference

| Node type              | Example                                      | Purpose                                        |
| ---------------------- | -------------------------------------------- | ---------------------------------------------- |
| Joint groups           | `L_arm_IK_JOINTS_GRP`, `L_arm_FK_JOINTS_GRP` | Organizes the duplicated chains                |
| Controls group         | `L_arm_CONTROLS_GRP`                         | Organizes arm controls and zero groups         |
| Zero group             | `L_arm_FK_ZERO`                              | Holds the control's initial offset             |
| FK control             | `L_arm_FK_CTRL`                              | Rotates the FK arm joint                       |
| IK wrist control       | `L_wrist_IK_CTRL`                            | Positions and rotates the IK wrist             |
| Pole Vector control    | `L_arm_PV_CTRL`                              | Adjusts the elbow bend plane                   |
| IK handle              | `L_arm_IK_HANDLE`                            | Solves the IK chain                            |
| Bind orient constraint | `L_arm_IKFK_ORIENT_CNS`                      | Blends IK and FK rotation on the bind skeleton |
| Stretch blend          | `L_arm_BIND_STRETCH_BLEND`                   | Applies the switch value to bind scale         |
