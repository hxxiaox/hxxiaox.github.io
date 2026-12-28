---
layout: "default"
title: "Water Shader / 水面着色器"
category: "shader & vfx"
permalink: "/notes/Shader & vfx/2d-water-shader/"
---

水面效果可以把不同尺度的噪声组合起来：较大的形状提供波纹起伏，较细的细节补充表面变化。
Early Prototype
<video class="video-player" controls preload="metadata" src="/notes/assets/shader-and-vfx/recording-2026-09-03-174509.mp4"></video>
Without Shaders
<img src="/notes/assets/shader-and-vfx/20260901-150453.jpg" alt="20260901_150453" style="max-width:100%;height:auto">
With Shader
<img src="/notes/assets/shader-and-vfx/img-6287.jpg" alt="IMG_6287" style="max-width:100%;height:auto">
With Shader and Tilemap
<img src="/notes/assets/shader-and-vfx/petey-and-police.png" alt="Petey &amp; Police" style="max-width:100%;height:auto">
Dev
## 水波纹理

- 将 **Voronoi Noise** 与 **Gradient Noise** 叠加，做有层次的水波纹理。
- Gradient Noise 左右方向相反的两层，叠加生成sparkles（闪光）


## 屏幕空间变化

- 使用 **Screen Position** 作为渐变输入，制作随屏幕位置变化的遮罩或颜色渐变。

https://www.cyanilux.com/tutorials/2d-water-shader-breakdown/

## 漩涡

- 复制一份水的shadergraph 加入 swirl
## 原始版本

> [!example]- 展开查看修改前的原文
>
> Voronoi noise与gradient noise 叠加 做 水波纹理
> 
> gradient noise 左右反向 做sparkles
> 
> screenposition gradient
<img src="/notes/assets/shader-and-vfx/screenshot-2026-10-28-at-9-54-16-pm.png" alt="Screenshot 2026-10-28 at 9.54.16 PM" style="max-width:100%;height:auto">
