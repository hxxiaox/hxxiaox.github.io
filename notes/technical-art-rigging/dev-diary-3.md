---
description: Rapid 3 Mowgli Rigging & Animation
tags:
  - Maya
  - Rigging
  - TechArt
layout: "default"
title: "Dev Diary 3"
category: "Technical Art & Rigging"
permalink: "/notes/technical-art-rigging/dev-diary-3/"
---

Xiaoxuan Han
### Timeline 

During Sprint 1 (Oct 19–Nov 8), our art team put together a moodboard to explore visual styles, built rough assets and test levels, and paper-playtested the puzzle concept. We changed the design as we learned more about what the voxon machine is capable of. During Sprint 2 (Nov 9–29), our engineers established the cameras and scene transitions, designers blocked out the levels, and technical art began rigging models. I was assigned the character rigging and animation work early, and began incorporating the characters into the game once the models were ready. In Sprint 3 (Nov 30–Dec 7), the team concentrated on playtesting, bug fixes, and responding to feedback. Player-character animations were added during this phase.

One thing that went well was building a clear path from the character models to a working Unity Animator: preparing the joints and skinning, exporting the characters as FBX files, and connecting animation states to player input. A challenge was making the jump animation read clearly while matching the character's actual airborne and landing states. I worked with the engineers to combine Animator Controller transitions with script-driven parameters and timing adjustments to achieve smooth, accurate animations.
## Contributions

My main contribution was preparing the rigs for Mowgli and Baloo and integrating their animations into the game. Starting from unrigged models, I created and oriented the joints, set up the skinning, created FK/IK chains and controls, and keyframed all the animations. Then,  I also prepared each characters animation for export as FBX files. I imported them into Unity, attached to the player prefabs, configured the animator state machines and transitions, set  loop and has exit-time options as needed, and connected animation parameters and conditions to the player control scripts. 

I made sure that Crouching is unique to Mowgli, and pushing is specific to Baloo, following our game design. I also worked with the engineers on the jump state and its timing controls to better match the player's movement. One lesson from this process was that animation isn't just about setting keyframes in Maya; getting it to play correctly in a game environment requires a lot of setup of engineering and logics. Testing rigging and animation clips in actual player settings is also crucial for identifying and fixing problems.
## Communication

Although I was the only one working on the rigging and animation, I received support and coordinated with the rest of the team. I was assigned the task early in the process, although I needed to wait for 3d artists to finish  the characters models before I could start my work. I communicated with the teammate responsible for modeling, who did a great job with the UVs and topology, already gave me a solid foundation to work from. I also checked with our designers to understand the gameplay requirements and specifics about players' abilities and movements. When I was implementing the animations in Unity, I spoke with our engineers to understand the player control scripts, character physics, and relevant variables. 

Taking responsibility for both rigging and animation gave me direct control over the full process and reduced handoff time in between, but the workload added together was quite a lot. On a future project, I would seek more feedback from teammates throughout the process and communicate more with our team about naming conventions and file organization. I would also test the rig and clips in the actual player prefab sooner and include animation review to be part of regular playtesting.



### Working Notes:

✓ `Read & Write` in model import settings for voxon populi shader to work

<img src="/notes/assets/technical-art-rigging/screenshot-2026-12-11-at-12-00-42-pm.png" alt="Screenshot 2026-12-11 at 12.00.42 PM" width="300" style="max-width:100%;height:auto">  <img src="/notes/assets/technical-art-rigging/screenshot-2026-12-11-at-12-03-29-pm.png" alt="Screenshot 2026-12-11 at 12.03.29 PM" width="280" style="max-width:100%;height:auto">

| Mowgli                                                                                                                                                                                        | Baloo                                                                                         |
| :-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :-------------------------------------------------------------------------------------------- |
| - Idling <br>- Walking (`isWalking`✓)<br>- Jump (`jump`Trigger)<br>- *Crouching* (`isCrouching`✓)<br>- *Crouch-Walking* (`isWalking`✓`isCrouching`✓)<br>- *Crouch to Stand* (`isCrouching`✗ ) | - Idling <br>- Walking (`isWalking`✓)<br>- Jump (`jump`Trigger)<br>- *Pushing* (`isPushing`✓) |
<img src="/notes/assets/technical-art-rigging/screenshot-2026-11-16-at-10-39-24-am.png" alt="Screenshot 2026-11-16 at 10.39.24 AM" width="280" style="max-width:100%;height:auto">  <img src="/notes/assets/technical-art-rigging/screenshot-2026-12-10-at-6-46-38-pm.png" alt="Screenshot 2026-12-10 at 6.46.38 PM" width="350" style="max-width:100%;height:auto">  

  - `isWalking` — **Bool**
  - `isCrouching` — **Bool**
  - `isPushing` — **Bool**
  - `jump` — **Trigger**
  
- Add an **Animator** component to the player character.
- Configure the state machine and set `transition conditions`.
- Set the animation clip `loop` except for `Jump` transition out
- Set `has exit time` for `Jump` and `crouched to stand` transition out
- Update the player control script to set the Animator parameters.
- Adjust Jump Animation Delay
