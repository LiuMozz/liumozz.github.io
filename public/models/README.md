# 3D 模型目录 (`public/models/`)

将你在本机 **Blender** 中精修并导出的 3D 皮克斯卡通角色模型放置于此目录：

- **默认加载路径**：`public/models/avatar.glb`
- **导出建议**：
  - 格式：`glTF Binary (.glb)`
  - 几何体：开启 **Draco 压缩**（或使用 `npx @gltf-transform/cli optimize input.glb public/models/avatar.glb --compress draco --texture-compress webp`）
  - 面数控制：`15,000 ~ 30,000 tris`，文件大小建议 `≤ 3 MB`
  - 坐标朝向：角色正面朝 `+Z`，脚底踩在 `Y = 0` 平面
  - 动画（可选）：建议包含名为 `Idle`（默认循环呼吸）或 `Wave`（点击挥手）的 AnimationClip

> **自动切换逻辑**：
> 当 `public/models/avatar.glb` 尚未放入时，首页 3D 舞台会自动展示已生成的皮克斯定妆概念图并附带 3D 视差卡片与灯光效果；一旦放入 `avatar.glb`，首页 Three.js 舞台将**自动无缝切换**为可拖拽旋转、鼠标视线跟随、点击触发动画的真 3D 交互模型！
