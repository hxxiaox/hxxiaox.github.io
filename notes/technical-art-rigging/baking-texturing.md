---
tags:
  - maya
  - substance-painter
  - baking
  - texturing
  - uv
layout: "default"
title: "Baking and Texturing in Substance Painter"
category: "Technical Art & Rigging"
permalink: "/notes/technical-art-rigging/baking-texturing/"
---

This tutorial documents a Maya-to-Substance Painter workflow for baking and texturing a Companion Cube. It covers mesh preparation, bake settings, common UV and projection issues, mesh organization, and layered material design.

本文记录了从 Maya 到 Substance Painter 的 Companion Cube 烘焙与贴图流程，涵盖模型准备、烘焙设置、常见 UV 与投射问题、网格组织，以及分层材质设计。

## 1. Prepare and Export the Models｜准备并导出模型

Prepare the low-poly and high-poly meshes separately, then export both for baking in Substance Painter. 分别准备低模和高模，并导出到 Substance Painter 进行烘焙。

- Export the low-poly cube and high-poly model as separate files.  
  将低模方块和高模分别导出为独立文件。
- 
- Create a 4K project in Substance Painter. Use the OpenGL renderer and default project settings.  
  在 Substance Painter 中创建 4K 项目，选择 OpenGL 渲染器并保留默认项目设置。
- Set the display environment to **Camera** and tone mapping to **ACES** for clearer contrast.  
  将显示环境设为 **Camera**，色调映射设为 **ACES**，以获得更清晰的明暗对比。
- Set anisotropic filtering to its highest quality. Hide stencils while painting to reduce visual clutter.  
  将各向异性过滤设为最高质量；绘制时隐藏 Stencils，减少界面干扰。
- Switch to the **Ultra** shader to inspect roughness details more clearly.  
  将 Shader 切换为 **Ultra**，以便更清楚地观察粗糙度细节。

## 2. Set Up and Troubleshoot the Bake｜设置烘焙并排查问题

Baking projects details from the high-poly mesh onto the low-poly mesh, producing maps such as normal and ambient occlusion (AO).

烘焙会将高模细节投射到低模上，并生成法线、环境光遮蔽（AO）等贴图。

- Set the output size to **4K** and anti-aliasing to **8×8**.  
  将输出尺寸设为 **4K**，抗锯齿设为 **8×8**。
- Load the high-poly mesh as the bake reference. The bake cage is an expanded shell around the low-poly mesh; it must fully enclose the high-poly mesh.  
  将高模加载为烘焙参考。Bake Cage 是包围低模的外扩壳体，必须完整包住高模。
- Keep **Max Frontal Distance** as small as possible to limit distortion. Start with the default **Max Rear Distance**, then increase it only if details are missed.  
  尽量减小 **Max Frontal Distance** 以控制失真。先使用默认的 **Max Rear Distance**；如果有细节漏烘焙，再逐步增加。
- Enable **Skew Correction** to reduce projection skew on flat surfaces.  
  开启 **Skew Correction**，减少平面区域上的投射歪斜。

**Common bake issues｜常见烘焙问题**

- **Missing details:** The rear distance may be too low. Try increasing **Max Rear Distance**; the tutorial uses 1 as a troubleshooting value.  
  **细节漏烘焙：** 可能是后向距离过小。尝试增加 **Max Rear Distance**；教程中使用 1 作为排查值。
- **Skewed corners or edge artifacts:** Check whether the high- and low-poly silhouettes align.  
  **角落歪斜或边缘伪影：** 检查高低模的轮廓是否匹配。
- **Dark lines along edges:** Inspect the low-poly mesh geometry and UV layout.  
  **边缘出现黑线：** 检查低模几何和 UV 布局。

## 3. Set Hard and Soft Edges｜设置硬边与软边

Correct edge classification helps produce clean normal bakes and avoids unwanted shading transitions.

正确设置硬边和软边，有助于获得干净的法线烘焙结果，并避免不需要的明暗过渡。

- Any edge can be set to soft.  
  所有边都可以设为软边。
- As a working rule, set an edge to hard when the angle between its adjacent faces is **90° or greater**, preventing unwanted normal averaging.  
  可将相邻面夹角**达到或超过 90°** 的边设为硬边，避免法线被不必要地平均。
- Hard edges should correspond to UV borders (unstitched edges) to prevent normal-map seams and blending artifacts.  
  硬边应对应 UV 边界（未缝合的边），以减少法线贴图接缝和混合伪影。

Adjust edge softness to control smoothing, similar to smoothing groups in other 3D applications. After classifying edges, use automatic UV mapping to place seams along hard edges. Rotate and straighten shells against the grid where useful for packing and painting.

通过调整边的软硬控制平滑效果，这与其他三维软件中的 smoothing groups 类似。完成边线分类后，可使用自动 UV 映射沿硬边生成缝。排布和绘制前，可根据需要旋转、拉直 UV 壳并对齐网格。

## 4. Unwrap and Pack the UVs｜展开并排布 UV

A clean UV layout is essential for predictable baking and efficient texturing.

清晰的 UV 布局是稳定烘焙和高效绘制的基础。

- Generate UVs based on the hard-edge layout.  
  根据硬边布局生成 UV。
- Cut or reset UV seams along hard edges.  
  沿硬边切开或重设 UV 缝。
- Rotate and align shells to the axes to reduce angular distortion.  
  旋转并沿坐标轴对齐 UV 壳，以减少角度失真。
- Straighten curved shell edges where practical.  
  在可行的情况下拉直弯曲的 UV 壳边缘。
- Pack iteratively (for example, with 10 iterations) using a 1K texel-density target.  
  以 1K texel density 为目标进行多轮排布，例如设置 10 次迭代。
- Check for overlaps. Allow 90-degree rotations when they improve the fit.  
  检查 UV 是否重叠；如果有助于提高利用率，可允许旋转 90°。
- Export the UV layout for reference in Substance Painter.  
  导出 UV 布局，供 Substance Painter 中参考。

## 5. Match the Cage to the Meshes｜匹配 Cage 与模型

- Ensure the cage fully encloses the high-poly mesh.  
  确认 Cage 完整包住高模。
- If the cage intersects or misses parts of the high-poly mesh, adjust the cage or repair the low-poly geometry. Substance Painter may highlight affected areas in red.  
  如果 Cage 与高模相交，或未覆盖高模的某些部分，应调整 Cage 或修复低模几何。Substance Painter 可能会用红色高亮显示受影响区域。
- Separate nearby mesh parts when they project onto one another, especially when baking several parts as a single mesh.  
  如果相邻部件互相投射，尤其是在多个部件作为一个整体烘焙时，应将这些部件分开处理。

## 6. Organize Meshes with Names and Groups｜使用命名和分组整理网格

Separate and consistently name low- and high-poly parts to reduce projection errors between overlapping or nearby pieces.

将高低模按部件拆分并统一命名，可以减少重叠或相邻部件之间的投射错误。


- Keep parts separate when they need independent bake control.  
  需要独立控制烘焙的部件应分开处理。
- Use consistent names so Substance Painter can match corresponding low- and high-poly meshes.  
  使用一致的命名，让 Substance Painter 能匹配对应的高低模。
- Before export, zero pivots, delete construction history, and freeze transforms if appropriate.  
  导出前归零枢轴、删除历史；视情况冻结变换。
- Triangulate the meshes before export.  
  导出前对网格进行三角化。
- Import the high-poly group and enable **By Mesh Name** for normal, AO, and ID baking.  
  导入高模组，并在法线、AO 和 ID 烘焙中启用 **By Mesh Name**。

## 7. Bake by Mesh Name and Fine-Tune｜按网格名称烘焙并微调

- Use **Bake by Mesh Name** to isolate projection between separate parts.  
  使用 **Bake by Mesh Name** 隔离不同部件之间的投射。
- Set the maximum cage distance to **1** as a starting point, then adjust based on the result.  
  可先将 Cage 最大距离设为 **1**，再根据烘焙结果调整。
- Use **Mesh ID Random** when baking the ID map.  
  烘焙 ID 贴图时使用 **Mesh ID Random**。
- Check for inter-mesh projection (“burning”) and stretched details; these usually indicate a mismatch between the high- and low-poly meshes.  
  检查是否有网格互相“烧入”或细节拉伸；这通常说明高低模不匹配。
- Accurate alignment between the meshes is key to reducing bake errors.  
  高低模准确对齐是减少烘焙错误的关键。

## 8. Build Materials and Organize Layers｜构建材质并整理图层

After baking, prioritize clear and appealing material separation over perfect realism.

烘焙完成后，应优先保证材质区分清晰、视觉效果吸引人，不必一味追求完全写实。

- Create layer folders for the mesh areas, such as `inner`, `circles`, `edges`, and `corners`.  
  按网格区域创建图层文件夹，例如 `inner`、`circles`、`edges` 和 `corners`。
- Use black masks with **Mesh Fill** to confine effects to specific parts.  
  使用黑色蒙版和 **Mesh Fill**，将效果限制在指定部件上。
- Vary base color, roughness, and metallic values between sections to create contrast.  
  分区域调整基础色、粗糙度和金属度，形成材质对比。

**Starting points for material values｜材质参数起点**

Use controlled variation to improve surface readability and contrast.

通过适度变化提升表面可读性和明暗对比。

## 9. Add Gradients for Visual Depth｜用渐变增加视觉层次

Gradients add subtle directional variation, guide the eye, and keep surfaces from looking flat.

渐变可以增加细微的方向变化、引导视线，并避免表面显得单调。

- Apply gradient textures (such as Roll Space gradients) to base-color, roughness, and metallic channels.  
  将渐变纹理（例如 Roll Space Gradient）应用于基础色、粗糙度和金属度通道。
- Use HSL filters to reduce saturation for a subtler result.  
  使用 HSL 滤镜降低饱和度，让渐变更含蓄。
- Adjust Histogram Levels to control gradient intensity.  
  调整 Histogram Levels 控制渐变强度。
- Use blend modes such as Multiply on the metallic channel to reduce metalness locally.  
  在金属度通道使用 Multiply 等混合模式，局部降低金属感。
- Multiply AO masks over base color and roughness to add shading depth.  
  将 AO 蒙版以 Multiply 方式叠加到基础色和粗糙度上，增加阴影层次。
- Use curvature maps for subtle edge highlights or roughness variation.  
  使用 Curvature 贴图轻微提亮边缘，或改变边缘粗糙度。

## 10. Add Graphic Details and Decals｜添加图形细节与贴花

- Import graphic assets (for example, a heart symbol) as alpha masks.  
  将图形素材（例如爱心符号）作为 Alpha 蒙版导入。
- Paint decals selectively on mesh parts using mask layers.  
  使用蒙版图层，在指定网格部件上绘制贴花。
- Keep decal layers organized inside their corresponding mesh folders.  
  将贴花图层整理到对应的网格部件文件夹中。
- Vary roughness and metallic values in decal layers to distinguish their surface finish.  
  调整贴花图层的粗糙度和金属度，区分表面质感。

## Keypoints｜要点

- A well-fitted cage and thoughtful hard/soft edge setup are essential for clean bakes.  
  Cage 与模型匹配、硬软边设置合理，是获得干净烘焙结果的基础。
- Aligning hard edges with UV borders helps prevent normal-map artifacts and edge blending.  
  让硬边对应 UV 边界，有助于减少法线贴图伪影和边缘混合。
- Separating and consistently naming mesh parts improves bake control and prevents projection between unrelated pieces.  
  拆分网格部件并统一命名，可以提升烘焙控制能力，避免无关部件互相投射。
- Organizing layers and masks by mesh area makes material adjustments easier.  
  按网格区域整理图层和蒙版，可以更方便地调整材质。
- Gradients across color, roughness, and metallic channels add visual depth.  
  在基础色、粗糙度和金属度通道加入渐变，可以增加视觉层次。
- Mask-based decals are easy to control and can add a distinct graphic touch.  
  使用蒙版绘制贴花便于控制，也能为模型增添鲜明的图形细节。

This workflow combines careful baking setup, clean UV organization, and layered material work to create a readable, polished game asset.

这套流程将严谨的烘焙设置、清晰的 UV 组织和分层材质制作结合起来，帮助完成视觉清楚、细节完整的游戏资产。
