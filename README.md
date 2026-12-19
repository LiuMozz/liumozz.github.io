# 猛男妙妙屋 v2 (`vibe-blog-3d`)

基于 **Astro + Three.js + GSAP + Cloudflare Workers Static Assets** 重构的温暖潮玩工作室风 3D 个人博客。

## 核心能力
- **温暖潮玩工作室风（Warm Tactile 3D Studio）**：日间奶油纸张色 `#FAF6F0` + 卫衣酒红 `#8E2434` / 墨镜玫瑰粉 `#D96B82` / 西湖青绿 `#226D68` + 深夜 Lo-fi 暗色模式，配备透明背景皮克斯 WebP 抠图与 GSAP 入场动效。
- **双模皮克斯 3D 角色舞台（`src/components/HeroCharacterStage.astro`）**：
  - 未放置 `.glb` 时，零 404 报错展示透明皮克斯 3D 造型（支持「工作室版 / 音乐极客版」切换与鼠标 3D 视差）。
  - 放入 `public/models/avatar.glb` 后，构建/开发期自动识别并升级为 **Three.js WebGL 实时 3D 舞台**（Draco 压缩、主题联动三点灯光、OrbitControls 拖拽旋转与 `Idle` 动画）。
- **核心 Blog + 静态 HTML 一键投送**：
  - 一键新建 Markdown 博客：`npm run new:post "文章标题" [slug]`
  - 一键新建独立 HTML 交互页：`npm run new:html "交互页标题" [slug]`（或直接把任意 `.html` 丢进 `public/html-posts/`）
  - 完整配备：全站即时搜索、文章/HTML 分类与标签聚合页（`/tags/<tag>`）、年份归档（`/archives`）、RSS 订阅（`/rss.xml`）、阅读进度条、代码块一键复制、HTML 桌面/手机双视图切换。
- **零 138 MB 音频负担**：音乐屋（`/music`）、旅行（`/travel`）、游戏（`/gaming`）全面采用外链串流与跳转卡片，`public/` 总大小仅 **~200 KB**。
- **内置 9 个开源 Agent Skills（`.agent/skills/`）**：在本地 Antigravity IDE 打开即可直接调用 `frontend-design`、`threejs-*`、`blender-web-3d`、`astro-best-practices`、`content-collection`。

---

## 本机 Antigravity IDE + WSL Ubuntu + Blender 接力指南

### 1. WSL Ubuntu 本地启动
```bash
git clone https://github.com/LiuMozz/vibe-blog-3d.git
cd vibe-blog-3d
npm install
npm run dev
```
在 Windows 浏览器访问 `http://localhost:4321` 享本机 GPU 60fps 实时调试。

### 2. 用本机 Blender 一键生成规范化 `avatar.glb`
1. 使用仓库内置的皮克斯三视图 `assets-3d/reference/pixar-turnaround.jpg` 在 `vibe blog` 书签库中的 3D 工具（Tripo3D / Meshy / 混元 3D 等）生成原始网格，或通过 Blender MCP (`ahujasid/mcp-for-blender`) 精修。
2. 运行内置自动化脚本规范化高度、居中并开启 Draco + WebP 压缩导出：
   ```bash
   blender --background --python assets-3d/scripts/blender_prepare_glb.py -- \
     --input assets-3d/raw-avatar.glb \
     --output public/models/avatar.glb \
     --height 1.80 \
     --decimate 0.65
   ```
3. 刷新 `http://localhost:4321`，首页自动激活真 3D WebGL 交互角色！

### 3. 部署至 Cloudflare Workers (`https://liuzs.liurushwhite.workers.dev/`)
- **方式 A（本机 WSL 一键部署）**：
  ```bash
  npx wrangler login
  npm run cf:deploy
  ```
- **方式 B（GitHub Actions 自动发布）**：
  已预置 `.github/workflows/deploy-cloudflare.yml`。在 GitHub 仓库 Settings → Secrets 中配置 `CLOUDFLARE_API_TOKEN` 与 `CLOUDFLARE_ACCOUNT_ID`，每次推送 `main` 即自动编译发布。
