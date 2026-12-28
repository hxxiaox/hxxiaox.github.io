---
layout: "default"
title: "Advanced Rigging 2 + Automation"
category: "Technical Art & Rigging"
permalink: "/notes/technical-art-rigging/advanced-rigging-2-automation/"
---

**Advanced Rigging + Automation**

The learning outcomes for this assignment include the ability to do advanced rigging techniques using utility nodes and basic Python scripting.  
It is a lot to take in, but there are comprehensive video links provided below.  

Please remember to Freeze Transforms on all items except where shown other wise!

**Part 1: Simple Reverse Foot Setup**

Start with a fresh (unrigged) Gecko model, model of your choice, or continue with the current work.

- Create a reverse foot setup that is useful for animators.
- See videos below.

> **notes**
> ### 1. foot IK handles
> - Create a **Rotate-Plane IK Handle** from the upper leg to the ankle. `leg_IK`.
> - Create a **Single-Chain IK Handle** from the ankle to the ball joint, and another from the ball joint to the toe.  `ball_IK` and `toe_IK`.
>
> ### 2. pivot locators
> Create three locators and use vertex snapping (`V` while moving) to snap to corresponding joints:
> - `heel_loc` at the heel pivot position.
> - `ball_loc` at the ball joint.
> - `toe_loc` at the toe joint.
> 
> ### 3.  hierarchy
> ```text
> foot_CTRL
> └── toe_loc (at toe joint; parents both pivots below)
>     ├── heel_loc (at the ankle/heel joint, rotatePivot at ball_loc) ── leg_IK
>     └── ball_loc (at ball joint) ── ball_IK, toe_IK
> ```
> Each pivot locator sits in an oriented group aligned to the foot (zeroed rotation), so its pitch/yaw axes follow the foot direction.
>
> ### 4. animator-facing attributes
> Add float `attributes` to `foot_CTRL` and connect them to the matching locator rotations using `Connection Editor`:
> 
> | Attribute | Driven pivot | Rotation | Purpose |
> |---|---|---|---|
> | `heelPeel` | `heel_loc` | X | Lift the heel while the toe/ball remains planted |
> | `toeTap` | `ball_loc` | X | Rotate the ball + toe IK handles at the ball to tap or raise the toe (ankle stays) |
> | `toeTwist` | `toe_loc` | Y | Twist around the toe pivot |
> | `toeTip` | `toe_loc` | X | Tip/pivot the foot onto the toe |
>

**Part 2: Node Editor IK FK Switch**

Delete the Set driven key connections from the previous assignment and build a new node based system.

- This could be done in several ways, but try deleting the IK FK attribute that was created last week and simply create a new one.
- Use Utility Nodes in the Node editor to create the IK FK switch.
- See videos below.

> **notes**
> - Add a float attribute (`ik2fk`, range `0–10`) to the switch control.
> - **Remap Value** node to convert `0–10` to `0–1`
> - connect output to the FK constraint weights
> - **Reverse** node connect remapped value to IK constraint weights.
> - `0`: IK weight `1` FK weight `0`;  `10`, IK `0` FK `1`

**Part 3: Stretchy Joints**

Start with a fresh (unrigged) Gecko model, model of your choice, or continue with the current work.

- Create a stretchy arm, leg, or other joint chain using Utility Nodes.
- The video shows a leg, but feel free to use a joint chain of your choice.
- See videos below.

> **notes**
> - Create IK thigh locators & ankle/foot control
> - Connect to a **Distance Between** node
> - Record original length (sum of segment lengths)
> - Use **Condition** node to output the original length until measured distance exceeds it; beyond that, output the measured distance.
> - Divide the selected length by the original length with a **Multiply Divide** node. 
> - Connect scale factor to the length axis (X) of each IK segment.
> - use a second **Multiply Divide** node to calculate `1 / stretchScale`; connect this inverse value to the perpendicular Y/Z scales of the IK segments.
> - Connect the IK segment's length-axis scale to the matching bind joints, then connect the inverse scale to their Y/Z axes.

**Part 4: Python Scripting**

- Choose **one** of the exercises completed above and automate with python.
- You will have a single script that will automate the particular rigging task on existing joints.
- I recommend keeping records of the history window output to help with the script.
- Challenge yourself, but you may script within the scope of your experience.

### 1 reverse-foot automation

```python
import maya.cmds as cmds

# prefix = "L_IK_"
prefix = "R_IK_"

leg = prefix + "leg"
ankle = prefix + "ankle"
foot = prefix + "foot"
toe = prefix + "toe"
foot_ctrl = prefix + "foot_CTRL"

foot_pos = cmds.xform(foot, q=True, ws=True, t=True)
toe_pos = cmds.xform(toe, q=True, ws=True, t=True)


def make_locator(name, position):
    locator = cmds.spaceLocator(name=prefix + name)[0]
    cmds.xform(locator, ws=True, t=position)
    return locator


heel_loc = make_locator("heel_locator", foot_pos)
foot_loc = make_locator("foot_locator", foot_pos)
toe_loc = make_locator("toe_locator", toe_pos)

# added a parent group here because the toe locator had an unexpected rotation that affected the rig 

toe_group = cmds.group(empty=True, name=prefix + "toe_pivot_GRP")
cmds.matchTransform(toe_group, toe_loc)
cmds.parent(toe_loc, toe_group)

def make_ik_handle(name, startJoint, endEffector, solver):
    return cmds.ikHandle(
        name=prefix + name,
        startJoint=startJoint,
        endEffector=endEffector,
        solver=solver
    )[0]


leg_ik = make_ik_handle("leg_ikHandle", leg, ankle, "ikRPsolver")
foot_ik = make_ik_handle("foot_ikHandle", ankle, foot, "ikSCsolver")
toe_ik = make_ik_handle("toe_ikHandle", foot, toe, "ikSCsolver")

cmds.parent(toe_group, foot_ctrl)
cmds.parent(heel_loc, toe_loc)
cmds.parent(foot_loc, toe_loc)
cmds.parent(leg_ik, heel_loc)
cmds.parent(foot_ik, foot_loc)
cmds.parent(toe_ik, foot_loc)

attributes = {
    "heelPeel": (heel_loc, "rotateX"),
    "toeTap": (foot_loc, "rotateX"),
    "toeTwist": (toe_loc, "rotateY"),
    "toeTip": (toe_loc, "rotateX"),
}

for attr, (locator, rotation) in attributes.items():
    cmds.addAttr(foot_ctrl, longName=attr, attributeType="double", keyable=True)
    cmds.connectAttr(
        "{}.{}".format(foot_ctrl, attr),
        "{}.{}".format(locator, rotation)
    )
```


### 2 automate the IK/FK constraint switch

This example creates a 0–10 control attribute, a Remap Value node and a Reverse node, then connects them to a list of bind-joint orient constraints. Fill in the exact constraint names from the scene.

```python
import maya.cmds as cmds

control = "L_collar_FK_ZERO"

constraints = [
    ("L_collar_orientConstraint1", "ik_L_collarW0", "fk_L_collarW1"),
    ("L_arm_orientConstraint1",    "ik_L_armW0",    "fk_L_armW1"),
    ("L_elbow_orientConstraint1",  "ik_L_elbowW0",  "fk_L_elbowW1"),
    ("L_wrist_orientConstraint1",  "ik_L_wristW0",  "fk_L_wristW1"),
]

if not cmds.attributeQuery("ik2fk", node=control, exists=True):
    cmds.addAttr(
        control,
        longName="ik2fk",
        attributeType="double",
        minValue=0,
        maxValue=10,
        defaultValue=0,
        keyable=True
    )

remap = cmds.createNode("remapValue", name="L_arm_ik2fk_remap_RV")
cmds.setAttr(remap + ".inputMin", 0)
cmds.setAttr(remap + ".inputMax", 10)
cmds.setAttr(remap + ".outputMin", 0)
cmds.setAttr(remap + ".outputMax", 1)

reverse = cmds.createNode("reverse", name="L_arm_ik2fk_reverse")

cmds.connectAttr(control + ".ik2fk", remap + ".inputValue")
cmds.connectAttr(remap + ".outValue", reverse + ".inputX")

for constraint, ik_weight, fk_weight in constraints:
    cmds.connectAttr(
        remap + ".outValue",
        constraint + "." + fk_weight
    )
    cmds.connectAttr(
        reverse + ".outputX",
        constraint + "." + ik_weight
    ))
```

**Steps:** inspect constraint names and target weight aliases → fill the list → run → set `ik2fk` to 0 and 10 and verify the bind chain.

**Challenges:** Maya generates constraint weight aliases from target names, so the example aliases must be replaced with the actual plugs. Every joint and side must map to the correct IK/FK target. Remove old Set Driven Key connections first; the script also needs extra checks before rerunning to avoid duplicate nodes or force-replacing unrelated connections.

### 3 automate stretchy IK nodes

This example builds the measurement and stretch-factor nodes for a two-joint IK limb. It assumes the two locators and IK joints already exist and that X is the limb's length axis.

```python
import maya.cmds as cmds

prefix = "L_"

upper_ik = prefix + "arm_IK_JNT"
elbow_ik = prefix + "elbow_IK_JNT"
wrist_ik = prefix + "wrist_IK_JNT"

upper_bind = prefix + "arm"
elbow_bind = prefix + "elbow"

hand_ctrl = prefix + "hand_IK_CTRL"

# Calculate the original arm length.
arm_pos = cmds.xform(upper_ik, q=True, ws=True, t=True)
elbow_pos = cmds.xform(elbow_ik, q=True, ws=True, t=True)
wrist_pos = cmds.xform(wrist_ik, q=True, ws=True, t=True)


def distance_between(a, b):
    return sum((a[i] - b[i]) ** 2 for i in range(3)) ** 0.5


rest_length = (
    distance_between(arm_pos, elbow_pos)
    + distance_between(elbow_pos, wrist_pos)
)

# Create measurement locators.
start_loc = cmds.spaceLocator(name=prefix + "arm_stretch_start_LOC")[0]
end_loc = cmds.spaceLocator(name=prefix + "arm_stretch_end_LOC")[0]

cmds.xform(start_loc, ws=True, t=arm_pos)
cmds.xform(end_loc, ws=True, t=wrist_pos)

cmds.pointConstraint(upper_ik, start_loc, maintainOffset=False)
cmds.pointConstraint(hand_ctrl, end_loc, maintainOffset=False)

# Measure the current distance.
distance = cmds.createNode(
    "distanceBetween",
    name=prefix + "arm_stretch_DB"
)
cmds.connectAttr(start_loc + ".worldPosition[0]", distance + ".point1", f=True)
cmds.connectAttr(end_loc + ".worldPosition[0]", distance + ".point2", f=True)

# Use the measured distance only when it exceeds the original length.
condition = cmds.createNode(
    "condition",
    name=prefix + "arm_stretch_C"
)
cmds.setAttr(condition + ".operation", 2)  # Greater Than
cmds.connectAttr(distance + ".distance", condition + ".firstTerm", f=True)
cmds.setAttr(condition + ".secondTerm", rest_length)
cmds.connectAttr(distance + ".distance", condition + ".colorIfTrueR", f=True)
cmds.setAttr(condition + ".colorIfFalseR", rest_length)

# Calculate stretchScale = selectedLength / restLength.
stretch = cmds.createNode(
    "multiplyDivide",
    name=prefix + "arm_stretch_MD"
)
cmds.setAttr(stretch + ".operation", 2)  # Divide
cmds.connectAttr(condition + ".outColorR", stretch + ".input1X", f=True)
cmds.setAttr(stretch + ".input2X", rest_length)

# Calculate inverseScale = 1 / stretchScale.
volume = cmds.createNode(
    "multiplyDivide",
    name=prefix + "arm_volume_MD"
)
cmds.setAttr(volume + ".operation", 2)  # Divide
cmds.setAttr(volume + ".input1X", 1)
cmds.connectAttr(stretch + ".outputX", volume + ".input2X", f=True)

# Apply length-axis and inverse volume scales to IK and bind joints.
for joint in (upper_ik, elbow_ik, upper_bind, elbow_bind):
    cmds.connectAttr(stretch + ".outputX", joint + ".scaleX", f=True)
    cmds.connectAttr(volume + ".outputX", joint + ".scaleY", f=True)
    cmds.connectAttr(volume + ".outputX", joint + ".scaleZ", f=True)
```

**Steps:** create/constrain the measurement locators → measure rest length and confirm the limb axis → update names and value → run → test within and beyond full reach.

**Challenges:** locator positions must measure the same chain represented by the rest length. Joint local axes may not be X. This starter script omits inverse Y/Z volume compensation and bind-chain connections, which should be added only after the basic stretch behaves correctly. Check for scale inheritance, existing connections, and zero/invalid rest lengths.




**Video References**

**_Simple Reverse foot control_**

[https://www.youtube.com/watch?v=aDLvsAVcxCs&list=PLs4qYstTqNyPHIYPOteJ1h4gd3qAI_YDD&index=21](https://www.youtube.com/watch?v=aDLvsAVcxCs&list=PLs4qYstTqNyPHIYPOteJ1h4gd3qAI_YDD&index=21)

**_Node Editor Utility Nodes IK FK Switch_**

[https://www.youtube.com/watch?v=CXecClZ8T7Q&list=PLs4qYstTqNyPHIYPOteJ1h4gd3qAI_YDD&index=28](https://www.youtube.com/watch?v=CXecClZ8T7Q&list=PLs4qYstTqNyPHIYPOteJ1h4gd3qAI_YDD&index=28)

**_Node Editor Stretchy Joints 01_**

[https://www.youtube.com/watch?v=h-iwDdINhGU&list=PLs4qYstTqNyPHIYPOteJ1h4gd3qAI_YDD&index=30](https://www.youtube.com/watch?v=h-iwDdINhGU&list=PLs4qYstTqNyPHIYPOteJ1h4gd3qAI_YDD&index=30)

**_Node Editor Stretchy Joints 02_**

[https://www.youtube.com/watch?v=4uHKUQdTjeM&list=PLs4qYstTqNyPHIYPOteJ1h4gd3qAI_YDD&index=30](https://www.youtube.com/watch?v=4uHKUQdTjeM&list=PLs4qYstTqNyPHIYPOteJ1h4gd3qAI_YDD&index=30)

**Supplemental:**

Given the time constraints, we won't finish an entire rig in this class, but the goal is to learn many of the main concepts and automation thereof. For more in depth rigging, the full playlist is below.

**Full playlist for rigging in this series**

[https://www.youtube.com/playlist?list=PLs4qYstTqNyPHIYPOteJ1h4gd3qAI_YDD](https://www.youtube.com/playlist?list=PLs4qYstTqNyPHIYPOteJ1h4gd3qAI_YDD)
