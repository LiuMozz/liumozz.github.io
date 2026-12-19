# 猛男妙妙屋 · White Studio

这是 Liu Mozz 的个人博客源码。Node.js 在构建时读取 Markdown、静态 HTML 和 JSON，输出 GitHub Pages 可以直接托管的静态站点。两个首页共享同一份人物 GLB，文章、搜索和其他内容页不加载 3D 引擎。

作者名和首页简介由 `content/site.json` 的 `author`、`bio` 统一配置。文章内单独保存的署名和摘要随内容维护。常规首页支持轻点挥手、拖动旋转和切换全身视角。开启系统的减少动态效果选项时，保留手动交互并关闭自动动画。

## 本地运行

本机在项目根目录打开 PowerShell，运行 `.\studio.ps1 dev` 启动开发，或 `.\studio.ps1 build` 重新生成可直接打开的离线首页和站点。脚本自动使用 WSL、nvm 和 Node.js 24。本机已经安装依赖。新电脑需要先在 WSL 安装 Node.js 24 和依赖。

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
| `tests/` | 自动测试。额外的浏览器测试可在装有 Chrome 和 Playwright 的环境下运行 `node tests/site.cjs`、`node tests/classic-motion.cjs` 和 `node orbit/animation-test.cjs` |
| `AGENTS.md` | 后续接收文件时的项目操作约定 |

## 推送与部署

只在明确要求发布时推送。唯一源码仓库是 [LiuMozz/liumozz.github.io](https://github.com/LiuMozz/liumozz.github.io)。两个平台使用同一个 main 提交，分别构建 [GitHub Pages](https://liumozz.github.io/) 和 [Cloudflare Workers](https://liuzs.liurushwhite.workers.dev/)。常规首页在根路径，展示首页在 /orbit.html。

构建、凭据与验收见 [发布手册](docs/RELEASE.md)。只有在 Workers 的部署步骤确实成功或已用本机 Wrangler 完成发布后，才算双站更新。
