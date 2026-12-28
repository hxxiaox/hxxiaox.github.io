---
title: "Maya Stretchy Spine Spline IK — Notes"
aliases:
  - Spine Spline IK
  - Stretchy IK Spine
  - Maya Spine IK Rig
tags:
  - maya
  - rigging
  - spine
  - spline-ik
  - ik
layout: "default"
category: "Technical Art & Rigging"
permalink: "/notes/technical-art-rigging/maya-stretchy-spine-spline-ik-notes/"
---

This explains how to add a simple, stretchy spline IK system to an existing bound spine in Maya. The bind skeleton is driven by a duplicated IK joint chain. Clusters on the spline curve are controlled by the hip and thorax controls, while Node Editor connections add independent hip/thorax twist and curve-length-based stretch.

Related: [Maya Arm IK-FK Automation - Notes](/notes/technical-art-rigging/maya-arm-ik-fk-automation-notes/) · Arm Leg Combined Rig Control Builder - Notes

## Scene Requirements and Naming

Start from a model that is already bound to the spine. The manual workflow below assumes these controls already exist; the Python builder creates the hip/thorax controls itself by default, or reuses pre-created ones when **Use pre-created hip / thorax controls** is checked:

```text
root_CTRL
├── hip_CTRL
└── spine_CTRL          (mid-spine control)
    └── thorax_CTRL
```

The example bind chain is:

```text
hip
└── spine1
    └── spine2
        └── spine3
            └── spine4   (base of the neck)
                ├── L_clavicle
                └── R_clavicle
```

> [!warning] tip
> Save a copy of the scene with the bound skeleton before building the spline IK system.

- The hip control is independent from the mid-spine control: both are children of the root control.
- The thorax control is a child of the mid-spine control, so rotating the mid-spine also carries the thorax.
- Only the hip through `spine3` are duplicated for the IK chain. `spine4`, the clavicles, and anything above them keep following the bind chain.
- The twist setup in this note assumes the hip and thorax controls twist around their local **Y axis** (`rotateY`). If a control is oriented differently, use its actual twist axis instead.
- The stretch setup assumes the IK joints are oriented with **X down the bone**, so stretch is applied to `scaleX`. If the joints are oriented Y-down-the-bone, use `scaleY` instead.

## Overview

```text
hip_CTRL   ──parentConstraint──> hip_cluster   ──> bottom CVs ┐
                                                                 ├─> spine_curve ─> spine_IK handle
thorax_CTRL ──parentConstraint──> thorax_cluster ──> top CVs    ┘        │
                                                                          ▼
                                            hip_IK → spine1_IK → spine2_IK → spine3_IK
                                                                          │ parentConstraint
                                                                          ▼
                                            hip    → spine1    → spine2    → spine3 (bind)

hip_CTRL.rotateY   ─────────────────────────────────────────────> spine_IK.roll
thorax_CTRL.rotateY - hip_CTRL.rotateY ─────────────────────────> spine_IK.twist
spine_curve length / rest length ────────────────────────────────> IK joint scaleX
```

## 1. Duplicate the IK Joint Chain

1. Duplicate the bind spine chain (`Ctrl+D`).
2. Delete everything above `spine3` in the duplicate, including the clavicles. Keep only:

   ```text
   hip_IK
   └── spine1_IK
       └── spine2_IK
           └── spine3_IK
   ```

3. Rename the duplicated joints with an `_IK` suffix.
4. Put the IK chain on its own display layer so it can be shown or hidden separately from the bind skeleton and controls.
5. Give the IK joints a different color (for example, a darker blue) and reduce their joint radius so they are easy to distinguish from the bind joints.

> [!note] 中文理解
> 和手臂 IK/FK 一样：bind skeleton 只负责蒙皮，真正被 IK 解算的是复制出来的 IK chain，最后再用 constraint 把 bind joints 拉过去。

## 2. Create the IK Spline Handle

1. Hide the controls, bind skeleton, and geometry so only the IK chain is visible.
2. Open **Skeleton > Create IK Spline Handle** option box and reset the settings.
3. Use these settings:
   - **Auto Create Curve**: on
   - **Auto Parent Curve**: **off**
   - **Auto Simplify Curve**: on
   - **Number of Spans**: `3`
   - **Root Twist Mode**: on
   - **Twist Type**: `Ease In-Out` to start; `Linear` is tested later (see step 7)
4. Select the start joint (`hip_IK`) first, then the end joint (`spine3_IK`) to create the handle.
5. Rename the handle to `spine_IK` and the curve to `spine_curve`.

> [!important]
> **Auto Parent Curve** stays off so the curve is not parented under the start joint. The curve must be free to be deformed by the clusters; parenting it into the joint chain can cause double transforms.

## 3. Cluster the Curve CVs

The spline curve is edited through clusters, and the clusters are what the animator controls actually move.

1. Select `spine_curve`, right-click, and choose **Control Vertex**.
2. Select the **top three CVs**.
3. Open **Deform > Cluster** option box, reset the settings, turn on **Relative**, and apply.
4. Select the curve again, enter **Control Vertex** mode, and select the **bottom three CVs**.
5. Create a second cluster with the same settings.
6. Rename them:
   - Top cluster: `thorax_cluster`
   - Bottom cluster: `hip_cluster`

Dragging a cluster now bends the curve, and the IK chain follows the curve.

> [!tip]
> **Relative** mode means the cluster only applies the offset from where it was created, instead of snapping the CVs to the cluster handle's position. For finer, more local control later, cluster only the top/bottom **two** CVs instead of three, or add more clusters and controls.

## 4. Connect the Controls to the Clusters

1. Turn the controls and bind skeleton back on.
2. Select `hip_CTRL`, then Shift-select `hip_cluster`, and apply **Constrain > Parent Constraint**.
3. Select `thorax_CTRL`, then Shift-select `thorax_cluster`, and apply **Constrain > Parent Constraint**.

> [!note]
> In older workflows the cluster was simply parented under the control. In this rig, parenting did not behave correctly, so a **parent constraint** is used instead. The result is the same from the animator's point of view: moving or rotating the hip/thorax control moves its end of the curve.

At this point, rotating the hip and thorax controls bends the IK chain. The bind skeleton does not follow yet.

## 5. Drive the Bind Skeleton from the IK Chain

For each pair below, select the IK joint first, then Shift-select the bind joint, and apply **Constrain > Parent Constraint**. Press `G` to repeat the last constraint command for the next pair.

| Driver (select first) | Driven (select second) |
| --- | --- |
| `hip_IK` | `hip` |
| `spine1_IK` | `spine1` |
| `spine2_IK` | `spine2` |
| `spine3_IK` | `spine3` |

Now manipulating the controls bends the curve, the IK chain follows the curve, and the bind skeleton follows the IK chain. Turn the geometry back on and test.

### Final tweak: top bind joint follows the thorax control

After testing, the top of the spine can be made to rotate more directly with the thorax control:

1. Select `spine3` (bind) and delete its existing parent constraint.
2. Select `thorax_CTRL`, then Shift-select `spine3`, and apply **Constrain > Parent Constraint**.

`spine4`, the clavicles, and the neck/head above them now pick up more of the thorax rotation. Keep this only if the deformation looks better on the model; the plain IK-driven version from the table above is the safer default.

## 6. Twist: Roll, Twist, and Compensation

The spline IK handle has two twist attributes:

- **`roll`** — twists the whole chain from the root (hip end).
- **`twist`** — adds twist along the chain toward the end (thorax end).

The goal is:

- Rotating the hip twists the spine from the bottom, independently.
- Rotating the thorax twists the spine from the top.
- The two should not fight or double up.

### Why compensation is needed

The obvious first attempt is:

```text
hip_CTRL.rotateY   ──> spine_IK.roll
thorax_CTRL.rotateY ──> spine_IK.twist
```

This does not work well on its own. Because the thorax control sits in a hierarchy that already carries the hip rotation, feeding the raw thorax `rotateY` into `twist` counts the hip rotation twice. The fix is to subtract the hip rotation back out:

```text
spine_IK.roll  = hip_CTRL.rotateY
spine_IK.twist = thorax_CTRL.rotateY - hip_CTRL.rotateY
```

> [!note] 中文理解
> `roll` 负责从 hip 开始整体扭，`twist` 负责沿着 spine 往 thorax 方向加扭。直接把 thorax 的 rotateY 接到 twist 会把 hip 的旋转重复计算一次，所以要先用 multiplyDivide 做出 `-hip.rotateY`，再用 plusMinusAverage 和 thorax.rotateY 相加，相当于做减法补偿。

### Node Editor setup

1. Open the **Node Editor**. Add `spine_IK`, `hip_CTRL`, and `thorax_CTRL` (Add Selected Nodes), remove their shape nodes, and press `P` to pin all three.
2. Expand the `rotate` attributes on both controls and the `roll` / `twist` attributes on `spine_IK`.
3. Connect:

   ```text
   hip_CTRL.rotateY ──> spine_IK.roll
   ```

4. Press `Tab` and create a **multiplyDivide** node. This node makes the negative hip value:
   - `hip_CTRL.rotateY` → `multiplyDivide.input1X`
   - In the Attribute Editor, set `input2X` to `-1`
   - Operation: `Multiply` (default)
   - Result: `outputX = -hip_CTRL.rotateY`
5. Press `Tab` and create a **plusMinusAverage** node. This node adds the thorax value and the negative hip value:
   - `thorax_CTRL.rotateY` → `plusMinusAverage.input1D[0]`
   - `multiplyDivide.outputX` → `plusMinusAverage.input1D[1]`
   - Operation: `Sum` (default)
   - `plusMinusAverage.output1D` → `spine_IK.twist`
6. Suggested names: `spine_twist_negate_MD` and `spine_twist_PMA`.
7. Maya inserts **unitConversion** nodes on the angle connections automatically. Leave them in place; they convert between degrees and radians and are part of the connection.
8. Pin the new nodes, rename the Node Editor tab to `Twist`, and add a bookmark named `Twist` so this network is easy to return to.

> [!tip]
> When connections are made, nodes may jump around the Node Editor as unitConversion nodes appear. Re-arrange and re-pin them afterwards. Also disconnect any earlier direct `thorax_CTRL.rotateY → spine_IK.twist` connection before connecting the plusMinusAverage output, since `twist` can only have one input.

### Test the twist

- Rotate `hip_CTRL` around Y: the spine twists from the hip, independently.
- Rotate `thorax_CTRL` around Y: twist travels down the spine from the top.
- Rotate both: the deformation stays smooth, with no double-twist.

If the twist goes the wrong direction, the control's twist axis or joint orientation differs from this setup — flip the sign (`input2X = 1` with a subtraction, or negate the thorax value instead) and re-test.

## 7. Check the Twist Type

Select `spine_IK` and look at **Twist Type** in the Attribute Editor:

- `Ease In-Out` concentrates twist change near the ends and eases through the middle.
- `Linear` distributes twist evenly along the chain.

The handle was created with `Ease In-Out`; switching to `Linear` is worth testing on the actual model. Keep whichever gives the better deformation — this is an artistic choice, not a correctness one.

## 8. Stretchy Scale from Curve Length

Stretch is driven by the spline curve's length: when the controls pull the curve longer, the IK joints scale to match.

```text
stretch ratio = current curve length / rest curve length
```

At rest the ratio is `1`, so nothing changes. Pulling the thorax up lengthens the curve, the ratio goes above `1`, and the IK joints scale along the bone.

### Node Editor setup

1. Make sure all controls are at their **rest pose** before starting. The rest length must be captured unstretched.
2. Create a new Node Editor tab and rename it `Scale`.
3. Add `spine_curve` and the IK joints. This time **keep the curve's shape node** — the length comes from the shape. Pin the nodes and expand the joints' `scale` attributes.
4. Press `Tab` and create a **curveInfo** node:
   - Connect `spine_curveShape.worldSpace[0]` → `curveInfo.inputCurve`
     (drag from `worldSpace` to the curveInfo input circle and choose **Other**, then pick `inputCurve` in the Connection Editor if it does not appear directly)
   - `curveInfo.arcLength` now outputs the live length of the curve
5. Press `Tab` and create a **multiplyDivide** node:
   - `curveInfo.arcLength` → `multiplyDivide.input1X`
   - Read the current `arcLength` value (this is the rest length) and type that exact number into `input2X` in the Attribute Editor
   - Set Operation to `Divide`
   - Result: `outputX = currentLength / restLength`
6. Connect `multiplyDivide.outputX` to `scaleX` on the IK joints (`hip_IK`, `spine1_IK`, `spine2_IK`). The joints are oriented X-down-the-bone, so `scaleX` lengthens each segment. `spine3_IK` is the end joint with no segment after it, so scaling it has no visible effect on the chain.
7. Suggested names: `spine_curveInfo` and `spine_stretch_MD`.
8. Pin the new nodes and add a bookmark named `Scale`.

> [!warning]
> The number typed into `input2X` is a snapshot of the rest length. If the curve or joint positions are changed later, re-measure `arcLength` at rest and update `input2X`, or the spine will be permanently stretched or compressed at rest. The same applies if the whole rig is scaled — check the ratio still reads `1` in the rest pose.

### Test the stretch

- Pull `thorax_CTRL` up: the spine stretches smoothly.
- Rotate `thorax_CTRL`: twist still works while stretched.
- Rotate `hip_CTRL`: the hip still rotate independently.
- Rotate `spine_CTRL` (mid-spine): the upper spine and thorax follow, giving a mid-spine bend on top of the IK.

## 9. Cleanup: Lock and Hide Channels

Lock and hide the channels the animator should not touch, especially **scale** on every control — scale is now driven by the curve-length network, and manual control scale would fight it.

A sensible starting point for this rig:

| Control | Keep | Lock / hide |
| --- | --- | --- |
| `root_CTRL` | Translate, Rotate | Scale |
| `hip_CTRL` | Rotate (Translate only if the rig needs hip shifting) | Scale |
| `spine_CTRL` | Rotate | Scale |
| `thorax_CTRL` | Translate, Rotate | Scale |

Adjust to the rig's needs, but keep scale locked everywhere.

## Generated Node Reference

| Node | Type | Purpose |
| --- | --- | --- |
| `hip_IK` … `spine3_IK` | Joints | Duplicated IK chain solved by the spline handle |
| `spine_IK` | IK spline handle | Solves the IK chain along the curve; carries `roll` and `twist` |
| `spine_curve` | NURBS curve | The spline the IK chain follows; its length drives stretch |
| `hip_cluster` | Cluster | Deforms the bottom three CVs; parent-constrained to `hip_CTRL` |
| `thorax_cluster` | Cluster | Deforms the top three CVs; parent-constrained to `thorax_CTRL` |
| `spine_twist_negate_MD` | multiplyDivide | Outputs `-hip_CTRL.rotateY` |
| `spine_twist_PMA` | plusMinusAverage | Outputs `thorax_CTRL.rotateY - hip_CTRL.rotateY` into `spine_IK.twist` |
| `spine_curveInfo` | curveInfo | Outputs the live `arcLength` of `spine_curve` |
| `spine_stretch_MD` | multiplyDivide (Divide) | Outputs `currentLength / restLength` into IK joint `scaleX` |

## Connection Summary

```text
hip_CTRL   ──parentConstraint──> hip_cluster
thorax_CTRL ──parentConstraint──> thorax_cluster

{hip,spine1,spine2,spine3}_IK ──parentConstraint──> {hip,spine1,spine2,spine3} (bind)

 hip_CTRL.rotateY ────────────────────────────────> spine_IK.roll
 hip_CTRL.rotateY ──> multiplyDivide (× -1) ──┐
 thorax_CTRL.rotateY ──────────────────────────┴─> plusMinusAverage (Sum) ──> spine_IK.twist

 spine_curveShape.worldSpace[0] ──> curveInfo.inputCurve
 curveInfo.arcLength ──> multiplyDivide.input1X
 rest arcLength (typed value) ──> multiplyDivide.input2X   [Operation: Divide]
 multiplyDivide.outputX ──> hip_IK.scaleX, spine1_IK.scaleX, spine2_IK.scaleX
```

## Troubleshooting

- **Curve flies away when a cluster is created** — the cluster was not created in **Relative** mode, or the cluster handle was moved before constraining. Recreate it with Relative on.
- **Bending the controls does nothing to the model** — the bind joints are not parent-constrained to the IK joints yet (step 5), or the constraint driver/driven order was reversed. Select the IK joint first.
- **Twist doubles up or the hip and thorax fight** — the compensation network is missing or bypassed. Check `spine_IK.twist` is driven by the plusMinusAverage output, not directly by `thorax_CTRL.rotateY`.
- **Twist direction is reversed** — control twist axis or joint orientation differs from the Y-axis assumption. Flip the sign in the multiplyDivide node and re-test.
- **Spine is stretched or squashed at rest** — the rest length in `spine_stretch_MD.input2X` no longer matches the curve. Return all controls to rest, read `curveInfo.arcLength`, and update `input2X`.
- **Stretch scales the joints sideways** — the joints are not X-down-the-bone. Connect the ratio to the actual length axis (`scaleY` for Y-oriented joints).
- **Whole upper body twists 90° after building** — the spline solver points the joint X axis along the curve; if the bind joints use Y or Z as their length axis, a duplicated IK chain gets solved a quarter-turn off. Step 1 duplicates the chain and reorients each duplicate X-forward (Y from the bind joint's perpendicular axis), and Step 2 drives the bind joints with maintain-offset constraints, which is posture-independent (biped or quadruped).
- **`overrideEnabled` is locked or connected on an IK joint** — IK joints can inherit locked/connected display attributes. The builder warns and skips the cosmetic radius/override-color change instead of aborting the build.
- **Whole spine double-transforms when the root moves** — check **Auto Parent Curve** was off, and that the curve/clusters are not parented somewhere inside the moving hierarchy twice.

## Python Builder

`Spine Rig Control Builder.py` (in `maya-arm-ik-fk-tool/scripts/`, beside the arm/leg builders) automates this whole setup with the same step-by-step UI pattern:

- **Spine joint count** is customizable from 3 to 6 (default 3): set the hip joint name, the spine joint prefix (default `spine`, so bind joints are `spine1`…`spineN` above hip), and the count. The span count defaults to a fixed `3`, independent of the joint count, so the two end clusters (3 CVs each) cover the curve without leaving middle CVs uncontrolled when more spine joints are used; spans can still be edited manually.
- **Step 1 — IK Joint Chain**: like the arm/leg builders, duplicates `hip`..`spineN` into an IK chain (`hip_IK_JNT`..`spineN_IK_JNT` under `spine_IK_JOINTS_GRP`, on `spine_IK_LAYER`). Each duplicate is reoriented with its X axis along the spine (the spline solver always points X along the curve, so a plain duplicate of Y/Z-length bind joints would twist 90° when solved; the reoriented chain works for upright bipeds and quadrupeds alike). No FK chain is created: the hip/thorax controls already give FK-style operation.
- **Step 2 — Spline IK + Clusters**: creates the hip/thorax circle controls plus zero groups by default; with **Use pre-created hip / thorax controls** checked, existing controls are reused and only a missing one is created. The created controls are (`hip_CTRL`/`hip_ZERO`, `thorax_CTRL`/`thorax_ZERO`, radius default `15`) aligned to the hip and top spine bind joints, parented under the existing root/spine control when available. It then creates the spline handle (spans, twist type, and CVs-per-end-cluster are UI options), clusters both curve ends to the hip/thorax controls, and parent-constrains the bind joints to the IK chain with maintain offset (absorbing the bind/IK frame difference). Options include the top bind joint thorax-follow tweak and locking control scale.
- **Step 3 — Twist Compensation**: builds the roll/twist network. Unlike the manual setup, it also captures the controls' rest-pose rotation and subtracts it back out (`spine_ROLL_PMA` plus a constant term on `spine_TWIST_PMA`), so controls with non-zero rest rotation do not make the spine jump. The twist axis (X/Y/Z) is a UI option, defaulting to X.
- **Step 4 — Stretchy Scale**: builds the curveInfo ratio network, auto-detecting each IK joint's length axis like the arm/leg stretch instead of assuming `scaleX`. IK and bind length axes are detected separately, because Step 1 reorients the IK chain X-forward while the bind chain keeps its own length axis (often Y or Z); reusing the IK axis for the bind joints would drive volume on the bind length axis and miss a true perpendicular axis. Volume compensation is always on, matching the arm/leg stretch (not a UI option): `1 / ratio` drives the perpendicular scale axes of both the IK joints and the bind segment joints (every joint except the top one), so the skin cross-section actually compensates. The bind length axis is deliberately not driven — bind positions already stretch via the parent constraints, so length scale would double-stretch the skin. The builder also ensures `segmentScaleCompensate` is on for the spine bind joints so the bind scale applies per segment instead of accumulating into the joints above/clavicles.

Script naming follows the arm/leg convention, so generated nodes differ slightly from the manual names above: `hip_IK_JNT` … `spineN_IK_JNT`, `spine_IK_HANDLE`, `spine_IK_CURVE`, `hip_CLUSTER_HANDLE`, `thorax_CLUSTER_HANDLE`, `spine_TWIST_NEGATE_MD`, `spine_TWIST_PMA`, `spine_CURVE_INFO`, `spine_STRETCH_MD`. The IK joints go on a `spine_IK_LAYER` display layer, and the curve, handle, and cluster handles are hidden.

Like the other builders, it preflights before creating anything: missing bind joints, existing hip/thorax control or zero-group names in default create mode (enable **Use pre-created hip / thorax controls** to reuse them), existing output names, bind joints that already have incoming constraints, or controls parented under bind joints (dependency cycle) all stop the build with an error instead of overwriting. Build with the controls in their rest pose so the stretch rest length is captured correctly.

The same builder is also integrated as the SPINE column of the three-column combined UI in `Arm Leg Combined Rig Control Builder.py` (ARM / LEG / SPINE), where `Build Arm + Leg + Spine` preflights all three systems before building spine → arm → leg. See Arm Leg Combined Rig Control Builder - Notes.

## Possible Extensions

- Add more spine joints and a second mid control for finer bending.
- Cluster only the top/bottom two CVs for more local control at the ends.
- Add a mid cluster driven by `spine_CTRL` so the mid-spine control bends the curve directly, not only through the thorax hierarchy.
- Drive a `stretch` on/off or amount attribute by blending the ratio toward `1` (for example with a blendColors or remapValue node) so animators can limit the stretch.
