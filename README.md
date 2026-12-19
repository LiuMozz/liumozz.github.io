# 猛男妙妙屋 · White Studio

这是 LiuWhite 的个人博客源码。Node.js 在构建时读取 Markdown、静态 HTML 和 JSON，输出 GitHub Pages 可以直接托管的静态站点。两个首页共享同一份人物 GLB，文章、搜索和其他内容页不加载 3D 引擎。

## 本地运行

使用 Node.js 24 与 npm，在仓库根目录运行以下命令。

```sh
npm ci
npm run dev
```

打开 http://127.0.0.1:4321/ 。保存内容或样式会触发重新构建，刷新浏览器查看。可通过环境变量 PORT 更换端口。Windows 和 WSL 应各自在运行构建的一侧安装依赖，esbuild 的二进制与平台相关。

| 命令 | 用途 |
| --- | --- |
| `npm run add -- "路径"` | 复制并登记一篇文章或一个作品，详见 [投稿指南](docs/CONTENT.md) |
| `npm test` | 测试元数据、导入、草稿、重名与 Markdown 过滤 |
| `npm run build` | 生成线上目录 `dist/` 和离线预览的 `index.html`、`orbit.html`、`site/` |
| `npm run build -- --web-only` | 只生成线上目录 |
| `npm run check` | 核对构建后的内部资源、链接和文件名大小写 |
| `npm run preview` | 在本机预览当前 dist |

离线版请将根目录的两个 HTML 文件与 `site/` 一起保留。第三方音乐、视频及部分外部图片需要网络。模块脚本、fetch 和其他依赖浏览器安全上下文的 HTML 作品请用 HTTP 检查。普通文章按原文展示，技术笔记里 4 处未随原文提供的本地图按文件名标记。

## 代码地图

| 目录 | 维护职责 |
| --- | --- |
| `content/site.json` | 站名、域名、简介、栏目标题与图标 |
| `content/posts/`、`content/labs/`、`content/games/` | 文章、实验和小游戏。每个条目可为文件或独立目录 |
| `content/data/` | 歌单、时间线、旅行和游戏视频 |
| `assets/` | 网页模型、图标、封面与机构标识 |
| `src/` | 常规首页、站点导航、阅读器、交互逻辑与共享样式 |
| `orbit/` | 展示首页与模型控制。见 [3D 页面说明](orbit/README.md) |
| `tools/lib/content.cjs` | 读取元数据、生成目录、清理 Markdown、剔除草稿 |
| `tools/lib/layout.cjs`、`library.cjs`、`life.cjs` | 公共页面骨架、文章与归档、生活板块 |
| `tools/build.cjs` | 生成相对路径、打包引擎、导出站点和全文索引 |
| `tests/` | 自动测试。额外的浏览器测试可在装有 Chrome 和 Playwright 的环境下运行 `node tests/site.cjs` |
| `AGENTS.md` | 后续接收文件时的项目操作约定 |

## 推送与部署

默认入口是常规首页 `/`，展示页是 `/orbit.html`。`content/site.json` 的 origin 默认指向 https://liumozz.github.io/ ，本地生成的 RSS、站点地图和 404 页使用该值。项目子路径需包含在 origin 中且以斜线结尾。GitHub Actions 会使用 Pages 返回的站点地址。

1. 发布前确认域名、个人资料、外部媒体及内容可公开。检查 `git status`，源码仓不提交预览、dist、Blender 工程和 node_modules。
2. 在 GitHub 仓库 Settings → Pages 选择 GitHub Actions。使用本项目内的 `.github/workflows/deploy.yml`，若旧仓已有发布工作流，请先合并到一份，避免同时部署。
3. 推送到 main 或手动运行工作流。工作流安装锁定依赖、测试、构建并核对链接，仅上传 dist。若采用分支直接发布，使用静态包解压后的内容作为发布根目录。

源码自带所有构建输入。
