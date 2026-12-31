---
title: "Combined Rig Control Builder — Notes"
aliases:
  - Combined Rig Control Builder
  - Arm + Leg + Spine Rig Builder
tags:
  - maya
  - rigging
  - python
  - ik-fk
  - spine
layout: "default"
category: "Technical Art & Rigging"
permalink: "/notes/technical-art-rigging/combined-rig-control-builder-notes/"
---

Using **`Combined Rig Control Builder.py`** along with the 3 standalone builders to generate IK/FK rigs controls for bilateral arms and legs and a stretchable spline-IK spine.

The UI combines 3 individual builders into 3 tabs — **`ARM`**, **`LEG`**, and **`SPINE`** — with a **`Build Arm + Leg + Spine`** button for one-step execution. Each tab holds its specific settings, allowing controls to be built separately or all at once.

Standalone builders: [Maya Arm IK-FK Automation - Notes](/notes/technical-art-rigging/maya-arm-ik-fk-automation-notes/) · [Maya Stretchy Spine Spline IK - Notes](/notes/technical-art-rigging/maya-stretchy-spine-spline-ik-notes/)

## Walkthrough

<video class="video-player" controls preload="metadata" src="/notes/assets/technical-art-rigging/combined-rig-control-builder-walkthrough.mp4"></video>
*Walkthrough recording of the Combined Rig Control Builder running in Maya.*

> **Tip**
> Saving a copy of the clean scene with the bind skeleton before running these scripts is highly recommended.

## At A Glance

| System | Color  | Build                                                               | Chain placement               | Key attributes                                                                                                      |
| ------ | ------ | ------------------------------------------------------------------- | ----------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| Arm    | Blue   | IK/FK chains, FK controls, IK wrist + PV, stretch, IK/FK switch     | Under the bind shoulder joint | **`fk2ik`** on the shoulder control                                                                                 |
| Leg    | Orange | IK/FK chains, FK controls, reverse foot + PV, stretch, IK/FK switch | Under the bind thigh's parent | **`fk2ik`** on the thigh FK control; **`heelPeel`**, **`toeTap`**, **`toeTwist`**, **`toeTip`** on the foot control |
| Spine  | Purple | Spline IK chain, hip/thorax controls, twist, stretch                | Outside bind skeleton         | n/a                                                                                                                 |

*Arm/leg chains inherit motion from bind joints hierarchy; whereas spine IK chain is driven by a spline curve and its associated hip/thorax controls, and is situated outside the bind skeleton.*


## Script Files

Have these four files in the same folder:

```text
Combined Rig Control Builder.py
Arm Rig Control Builder.py
Leg Rig Control Builder.py
Spine Rig Control Builder.py
```

Run **`Combined Rig Control Builder.py`** in Maya's Python Script Editor.

This searches for the 3 standalone builders (in the current working directory, Maya's Python/script paths, and in the current Maya workspace **`scripts`** folder). If any of the builders cannot be found, the script stops with an import error.

Opening the combined UI closes the arm, leg, and spine builder windows if they are open.

Each builder can also run on its own. The individual builders can build by each individual Step, on top of a **`Build All Steps`** button.

## Scene Setup

Bind skeleton and  skin weights must be prepared before running the scripts.

If any of the required bind joints are missing, the build stops entirely.

By default, the builders expect these bind joint chains:

```text
L_shoulder
└── L_arm
    └── L_elbow
        └── L_wrist

R_shoulder
└── R_arm
    └── R_elbow
        └── R_wrist

L_thigh
└── L_knee
    └── L_ankle
        └── L_ball
            └── L_toe

R_thigh
└── R_knee
    └── R_ankle
        └── R_ball
            └── R_toe

hip
└── spine1
    └── spine2
        └── spine3
```

## Using the Combined Builder

Each tab builds a different part of the rig and contains the relevant settings. Configure all settings before building; changing settings after building does not affect rigs already created. Use a clean scene when rebuilding with different settings.

- In the ARM and LEG tabs, enter joint name **suffixes only**, without **`L_`** or **`R_`**. Suffixes may contain underscores. SPINE tab names are full node names.
- The script duplicates only the named joints into the IK and FK chains; twist joints are not duplicated.
- All control sizes and foot dimensions must be greater than zero.
- ARM and LEG have independent sides, build mode, joint names, control sizes, and options.
- Controls that do not apply to the selected build mode are disabled in the UI.

1. In the ARM tab, choose the build sides (**`Both`**, **`Left`**, or **`Right`**) and build mode (**`Both IK/FK`**, **`FK only`**, or **`IK only`**); adjust bind joint suffixes and control sizes, and enable stretchy IK / wrist orientation options as needed.

| Setting | Description |
| --- | --- |
| **`Build sides`** | Which side(s) to build: **`Both`**, **`Left`**, or **`Right`**. |
| **`Build mode`** | **`Both IK/FK`** builds IK and FK chains and controls + the **`fk2ik`** switch (**`0`** = FK, **`1`** = IK); **`FK only`** / **`IK only`** build only that chain and its controls, with the other mode's options disabled. |
| **Circle radius** | FK and IK control sizes. |
| **`Stretchy IK`** | Adds length-axis stretch with volume compensation to the IK chain. |
| **Drive IK wrist orientation from FK wrist control** | Drives the IK wrist joint's orientation from the FK wrist control. |

2. In the LEG tab, choose the build sides and build mode the same way; adjust bind joint suffixes, control sizes, and foot control dimensions, and enable stretchy leg / ankle orientation options as needed.

| Setting | Description |
| --- | --- |
| **`heelPeel`** | Reverse-foot attribute on the foot control: lifts the heel/ankle around the ball while ball and toe stay planted. |
| **`toeTap`** | Reverse-foot attribute: rotates the ball and toe IK handles at the ball to tap/raise the toe; the ankle stays. |
| **`toeTip`** | Reverse-foot attribute: tips the whole foot onto the toe. |
| **`toeTwist`** | Reverse-foot attribute: twists/yaws the whole foot around the toe. |

3. In the SPINE tab, set the hip joint name, spine joint prefix, spine joint count (3–6; bind joints are **`<prefix>1`**…**`<prefix>N`** above hip), control names, and the spline/twist/stretch options.

- Hip/thorax controls are created by the builder by default; check **`Use pre-created hip / thorax controls`** to reuse controls already in the scene instead.
- Build the spine with the controls in their rest pose, since the stretch rest length is captured at build time; twist rest-pose offsets are compensated automatically.

| Setting | Description |
| --- | --- |
| **Hip joint / spine prefix / joint count** | Bind spine naming: hip joint name, prefix for the joints above it (**`<prefix>1`**…**`<prefix>N`**), and how many spine joints there are (3–6). |
| **Control names** | Names of the root, hip, mid-spine, and thorax controls. |
| **Hip / thorax circle radius** | Size of the created hip/thorax controls. |
| **`Number of spans`** / **`CVs per end cluster`** | Shape the spline curve and its end clusters. |
| **`Twist type`** | How twist is distributed along the spine. |
| **`Control twist axis`** | The axis the hip/thorax controls rotate around for twist. |
| **`Top bind joint follows thorax control directly`** | Makes the top spine joint follow the thorax control instead of the spline result. |
| **`Lock and hide scale on spine controls`** | Locks and hides the scale channels on the spine controls. |
| **`Include twist / stretch in build`** | Toggles whether the twist compensation and stretchy scale steps run. |

4. Click **Build Arm**, **Build Leg**, or **Build Spine** to build each part, or **`Build Arm + Leg + Spine`**  all at once.

- **`Build Arm + Leg + Spine`** preflights all three systems (required joints/controls, output names, existing constraints) before creating a single node, then builds in **spine → arm → leg** order. Every build runs in a single undo chunk, so one Ctrl+Z removes it.

## Control Colors

Only controls are colored on the built rig — joints, groups, and the bind skeleton are not recolored by the control-color feature (the spine IK joints are set to Maya's blue index color when writable). Colors are exact RGB overrides (**`overrideRGBColors`**) on the control curve shapes, matching the builder buttons.

Reused pre-existing controls (an existing shoulder control, or pre-created hip/thorax controls) keep their original color; only controls the builder creates are colored.
## Arm Tab (Blue)

<img src="/notes/assets/technical-art-rigging/combined-rig-builder-arm-tab.png" alt="Combined Rig Builder - ARM Tab" width="250" style="max-width:100%;height:auto"> <img src="/notes/assets/technical-art-rigging/arm-rig-builder-standalone-window.png" alt="Arm Rig Builder - Standalone Window" width="250" style="max-width:100%;height:auto">
*Combined builder ARM tab (left) and standalone Arm Builder (right) — same settings and default values; the standalone window has individual Step 1–4 buttons (dark blue) under the light-blue Build All button.*

## Leg Tab (Orange)

<img src="/notes/assets/technical-art-rigging/combined-rig-builder-leg-tab.png" alt="Combined Rig Builder - LEG Tab" width="250" style="max-width:100%;height:auto"> <img src="/notes/assets/technical-art-rigging/leg-rig-builder-standalone-window.png" alt="Leg Rig Builder - Standalone Window" width="250" style="max-width:100%;height:auto">
*Combined builder LEG tab (left) and standalone Leg Builder (right) — same settings and default values; the standalone window has individual Step 1–4 buttons (dark orange) under the light-orange Build All button.*

## Spine Tab (Purple)

<img src="/notes/assets/technical-art-rigging/combined-rig-builder-spine-tab-top.png" alt="Combined Rig Builder - SPINE Tab Top" width="250" style="max-width:100%;height:auto"> <img src="/notes/assets/technical-art-rigging/combined-rig-builder-spine-tab-bottom.png" alt="Combined Rig Builder - SPINE Tab Bottom" width="250" style="max-width:100%;height:auto">
*Combined builder SPINE tab — top (left): bind joint and control names, Step 1–2; scrolled down (right): Step 3 twist compensation (axis X) and Step 4 stretchy scale.*

<img src="/notes/assets/technical-art-rigging/spine-rig-builder-standalone-window-top.png" alt="Spine Rig Builder - Standalone Window Top" width="250" style="max-width:100%;height:auto"> <img src="/notes/assets/technical-art-rigging/spine-rig-builder-standalone-window-bottom.png" alt="Spine Rig Builder - Standalone Window Bottom" width="250" style="max-width:100%;height:auto">
*Standalone Spine Builder — top (left): Build All Steps (light purple) and Step 1–2 buttons (dark purple); scrolled down (right): Step 3 Build Twist and Step 4 Build Stretch.*

## Troubleshooting

- **"These output nodes already exist"** — a previous (or partial) build is still in the scene. Undo it or delete the generated nodes, then rebuild.
- **Spine twists or bends oddly** — check that the control twist axis matches the axis the hip/thorax controls rotate around for twist (default X), and that the build was done in rest pose.
