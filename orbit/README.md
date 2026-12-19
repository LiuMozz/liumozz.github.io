# 展示首页

`orbit/home.html`、`style.css`、`orbit.js` 管理横向环绕、图标排序与手势。`actor.js` 负责 Three.js 场景、动画和本地 GLB 试载，两个首页共用 `orbit/face.js` 驱动眼睑、头颈与视线，共用 `src/motion.js` 选择待机动作并叠加挥手。常规首页的镜头和挥手间隔在 `src/scene.js` 中调整。两个首页都由根目录 `npm run build` 生成，链接和角标日期从内容索引生成。

- `config.json` 的 model 指向当前模型，nativeRig 决定是否启用当前角色专属的朝向、材质与叠加挥手逻辑。替换普通模型时先用页面右上角立方体试载，设 nativeRig 为 false 并校准 frontDegrees。勿忘把新 GLB 纳入源码版本管理。
- 右上角可切换静止、自然呼吸和挥手片段。加载后自动挥手一次，点击人物或按 Enter 再次挥手。双击、双触人物或 Home 回正。空格控制环绕。系统要求减少动态时默认静止。
- 当前 GLB 含 Idle 与 Wave。Eyes 网格的 BlinkHalf、Blink、LookLeft、LookRight、LookUp、LookDown 配合 Head、Neck 骨骼，实现实时眨眼和视线跟随。桌面版跟随鼠标，触屏可拖动人物。
- 页面使用 npm 的 Three.js、GLTFLoader 和 MeshoptDecoder，模型文件按内容命名。模型预览只在本设备当前标签生效。Blender 工作文件留在本机，不影响网页构建。

