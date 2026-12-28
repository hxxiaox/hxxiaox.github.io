---
tags:
  - Maya
  - Rigging
  - TechArt
  - Assignment
aliases:
  - Assignment 1 — Advanced Rigging + Automation
layout: "default"
title: "Advanced Rigging + Automation"
category: "Technical Art & Rigging"
permalink: "/notes/technical-art-rigging/advanced-rigging-automation/"
---

The learning outcomes for this assignment include the ability to do advanced rigging techniques in deformation and beginning scripting.

### Part 1 — Skeletons: Twist Joints

Start with a fresh (unrigged) Gecko model, or model of your choice.

- Add the following joints: Hip, Spine 0, 1, 2, 3, L_Collar, L_Arm, L_Arm_Twist, L_Elbow, L_Elbow_Twist, and L_wrist.
- Twist joints will be the children of the Arm and Elbow, respectively.
- Bind joints to the model.
- Setup the Multiply Divide Nodes for the twist joints.
- Bind the skin and adjust the weights.

<img src="/notes/assets/technical-art-rigging/screenshot-2026-11-30-at-2-13-05-pm.png" alt="Screenshot 2026-11-30 at 2.13.05 PM" style="max-width:100%;height:auto">
### Part 2 — Set up an IK-FK Control Rig

Use the joint system from Part 1.

- Duplicate Arm joint chains for IK, and FK and rename them appropriately.
- The Twist Joints will not be necessary for the duplicate chains.
- Orient Constrain the Arm and Elbow joints from part 1 to their IK and FK counterparts.
- Create the FK and IK controls for the arms.
- Add an IK-FK attribute and use it to control the weighting of the Main Arm Chain constraints from IK to FK.
- For each step in this process, **Clear the History for each step and add it to a .doc for future use in a script.**

> [!note] My Notes — Part 2
>
> **1. Setup joint chains**
> - Duplicate arm
> - Rename IK/FK
> - Orient Constraint for each joints of IK/FK and original skeleton
>
> **2. FK control**
> - Create NURBS circle; point constraint and orient constraint to joint position
> - Create null group; point constraint and orient constraint to joint position
> - Include NURBS into null group
> - Build hierarchy (parent-child the FK group chain)
>
> **3. IK controls**
> - Add IK handles
> - EP Curve: make a triangle
> - Polygon tool: V-snap to joint center triangle
> - Cut tool from point to 50% edge
> - EP Curve snap to point
> - Center pivot
> - Scale up curve
> - Snap triangle to curve
> - Pole Vector IK handle & triangle
> - Add NURBS circle
> - PC and OC to wrist joint position
> - Null group
> - Parent constraint with IK handle
>
> **4. IK-FK switch**
> - On the clavicle controller,  **Edit > Add Attribute**  float  `fk to ik` (min 0 max 10)
> - Open **Animation > Set Driven Key > Set**
> - Load  `fk to ik` attribute as the driver attribute
> - Load the bind-skeleton orient constraints as the driven objects
> - At driver value `0` (FK), set each bind constraint's FK weight to `1` and IK weight to `0`, then key the driven attributes
> - At driver value `10` (IK), set each bind constraint's FK weight to `0` and IK weight to `1`, then key the driven attributes
> - Repeat for each relevant bind-skeleton constraint in the arm chain
> - Load the FK controls as driven objects and use their `visibility` attribute
> - At driver value `0`, set FK control visibility to `1` and key it; at `10`, set it to `0` and key it
> - Load the IK controls as driven objects and use their `visibility` attribute
> - At driver value `0`, set IK control visibility to `0` and key it; at `10`, set it to `1` and key it
> - In IK mode, add an Orient Constraint from the appropriate FK controller to the corresponding IK joint if that joint must remain manually rotatable in IK mode
> - Rename the IK handle and organize joint chains and controls into groups
> - Lock and hide unused control channels: FK controls are rotation-only; the IK handle control uses translation and rotation; the Pole Vector control uses translation only

> [!tip] Additional 
> - IK & FK copied chain 不用带 Twist Joints
> - Constraint可以加 Maintain Offset

### Part 3 — Python Scripting

Clear the History for each step and add it to a .doc for future use in a script. Please study what happens in the history window and try using the commands in a Mel tab in the script editor, and convert to Python in a Python Tab.

#### Automate Part 2

- Keep records of the History Window output for each manual step of Part 2.
- Script the steps, attempting to use streamlined Python code within the scope of your experience.
- The script should assume that the finished scene from Part 1 available and loaded in Maya.
- It will automate the steps from Part 2.

> [!warning] My notes
> - Open the completed Part 1 scene in Maya and save a copy. 
> - By default, bind skeleton requires the following joints:
> 

```text
L_collar
└── L_arm
    └── L_elbow
        └── L_wrist

R_collar
└── R_arm
    └── R_elbow
        └── R_wrist
```

> [!note] notes
> 
>- The duplicated IK/FK chains do not include arm/elbow twist joints. 
> - The script reads the source joint names from `SOURCE_NAMES`. Modify this dictionary if the naming differs.
> - Steps should be same as Part 2
>> [!example] steps
>>1. **Duplicate and Rename IK FK Joint Chains**
>>2. **FK Controls and Hierarchy**
>>3. **IK Handle and IK Controls**
>>4. **IK-FK Switch**


### Videos 

**Twist Joints Creation**
[https://www.youtube.com/watch?v=GUNBotHwh8w&list=PLs4qYstTqNyPHIYPOteJ1h4gd3qAI_YDD&index=8&t=538s](https://www.youtube.com/watch?v=GUNBotHwh8w&list=PLs4qYstTqNyPHIYPOteJ1h4gd3qAI_YDD&index=8&t=538s)

**Multiply Divide Node**
[https://www.youtube.com/watch?v=L5OgBJAeTAo&list=PLs4qYstTqNyPHIYPOteJ1h4gd3qAI_YDD&index=13&t=198s](https://www.youtube.com/watch?v=L5OgBJAeTAo&list=PLs4qYstTqNyPHIYPOteJ1h4gd3qAI_YDD&index=13&t=198s)

**IK FK Arm Intro**
[https://www.youtube.com/watch?v=O1N8aNn_IkU&list=PLs4qYstTqNyPHIYPOteJ1h4gd3qAI_YDD&index=15](https://www.youtube.com/watch?v=O1N8aNn_IkU&list=PLs4qYstTqNyPHIYPOteJ1h4gd3qAI_YDD&index=15)
**IK FK Joint Chains**
[https://www.youtube.com/watch?v=m0NWf8zaSXU&list=PLs4qYstTqNyPHIYPOteJ1h4gd3qAI_YDD&index=16](https://www.youtube.com/watch?v=m0NWf8zaSXU&list=PLs4qYstTqNyPHIYPOteJ1h4gd3qAI_YDD&index=16)

**FK Controls + Groups for controller alignment**
[https://www.youtube.com/watch?v=Cm9OKHpZD4g&list=PLs4qYstTqNyPHIYPOteJ1h4gd3qAI_YDD&index=17](https://www.youtube.com/watch?v=Cm9OKHpZD4g&list=PLs4qYstTqNyPHIYPOteJ1h4gd3qAI_YDD&index=17)

 **IK Controls**
[https://www.youtube.com/watch?v=m0Qc7hWwd-8&list=PLs4qYstTqNyPHIYPOteJ1h4gd3qAI_YDD&index=18](https://www.youtube.com/watch?v=m0Qc7hWwd-8&list=PLs4qYstTqNyPHIYPOteJ1h4gd3qAI_YDD&index=18)

 **IK FK Switch**
[https://www.youtube.com/watch?v=VcygWCWq9ag&list=PLs4qYstTqNyPHIYPOteJ1h4gd3qAI_YDD&index=19](https://www.youtube.com/watch?v=VcygWCWq9ag&list=PLs4qYstTqNyPHIYPOteJ1h4gd3qAI_YDD&index=19)
