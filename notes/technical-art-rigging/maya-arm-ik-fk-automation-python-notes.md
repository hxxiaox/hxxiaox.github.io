---
title: "Maya Arm IK-FK Automation"
aliases:
  - Arm IK FK Python Script Notes
tags:
  - maya
  - rigging
  - python
  - ik-fk
layout: "default"
category: "Technical Art & Rigging"
permalink: "/notes/technical-art-rigging/maya-arm-ik-fk-automation-python-notes/"
---

这篇笔记说明如何使用配套 Maya Python UI 脚本，从已有 bind skeleton 建立手臂 IK/FK rig，包含场景要求、构建步骤、控制器与节点，以及可选的 stretchy IK。

## 场景要求与脚本说明

> [!warning] 提示
> 运行脚本前，强烈建议先保存一份包含 bind skeleton 的场景副本。

默认要求以下 bind joint hierarchy：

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

- 运行前应准备好 bind skeleton 和 skin weights
- 脚本只会将 `arm`、`elbow` 和 `wrist` joints 复制到 IK/FK chains，不会复制 twist joints
- Joint name suffixes 在 UI 中设置，并保存在 `SOURCE_NAMES`。只输入名称后缀，脚本会自动添加所选 side 前缀（`L_` 或 `R_`）；后缀可以包含下划线
- 每个选中的 side 都会新建 clavicle controller，并约束到对应的 bind clavicle joint。名称由 side 前缀和 UI 中输入的 clavicle 后缀组成，例如 `L_clavicle_CTRL`
- Control circle radius 必须大于 0
- 选择 `Both (IK/FK)` 时，脚本会在 clavicle controller 上添加 `fk2ik` 属性，范围为 0–1，用作 IK/FK switch
- Stretchy IK 可在 IK controls 步骤中启用
- 如果输出名称已存在，脚本会停止而不会覆盖。重新构建时请使用干净场景，或先删除之前生成的节点

## 使用脚本

1. 选择 build sides（`Both`、`Left` 或 `Right`）和 build mode（`Both (IK/FK)`、`FK only` 或 `IK only`）
2. 如有需要，修改 bind joint 名称
3. 在对应步骤中调整 control circle radius，数值必须大于 0
4. 需要伸缩功能时启用 Stretchy IK
5. 按需设置 wrist orientation 选项
6. 按顺序执行各步骤，或点击 `Build All Steps for Selected`

## Code Walkthrough

脚本用 helper functions 处理命名、场景检查、控制器对齐和 Maya 节点创建。UI 将建 rig 流程分为四步：复制 joint chains、创建 FK controls、创建 IK controls，以及建立 IK/FK switch。

Stretchy IK 可在 IK controls 步骤中启用。在 Both 模式下，同一个 `fk2ik` 值也会控制 bind joints 的 stretch。完整源码单独保存在 [Maya Advance Arm IK-FK auto rig controls.py](/notes/assets/technical-art-rigging/maya-advance-arm-ik-fk-auto-rig-controls.py)。
## Build Modes

- `Both (IK/FK)`：创建 IK/FK chains、两套 controls、bind constraints 和 `fk2ik` switch
- `FK only`：只创建 FK chain 与 controls，不创建 IK controls 或 switch
- `IK only`：只创建 IK chain 与 controls，不创建 FK controls 或 switch

请在 Step 1 前选择 build mode。切换模式不会自动清理已生成节点；更换模式重新构建时使用干净场景。

## 生成节点速查

| 节点 | 示例 | 作用 |
| --- | --- | --- |
| FK control | `L_arm_FK_CTRL` | 旋转 FK arm joint |
| Zero group | `L_arm_FK_ZERO` | 保存 control 初始 offset |
| IK wrist control | `L_wrist_IK_CTRL` | 定位及旋转 IK wrist |
| Pole Vector control | `L_arm_PV_CTRL` | 调整 elbow 弯曲平面 |
| IK handle | `L_arm_IK_HANDLE` | 解算 IK chain |
| Controls group | `L_arm_CONTROLS_GRP` | 收纳 arm controls 与 zero groups |
| Joint groups | `L_arm_IK_JOINTS_GRP`、`L_arm_FK_JOINTS_GRP` | 收纳复制的关节链 |
| Bind orient constraint | `L_arm_IKFK_ORIENT_CNS` | 在 bind skeleton 上混合 IK/FK 旋转 |
| Stretch blend | `L_arm_BIND_STRETCH_BLEND` | 使用 switch 控制 bind scale stretch |

## 注意事项

- 脚本不会创建 bind skeleton、twist joints、skinCluster 或 skin weights
- PV 初始位置取决于手臂弯曲平面，构建后请在 Maya 中检查并调整
- 构建后请在 Maya 场景中检查 rig 的实际行为
