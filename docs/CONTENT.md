# 收到新文档或实验后怎么做

## 选入口

| 文件 | 建议路径 | 页面行为 |
| --- | --- | --- |
| 技术笔记、随笔 | `content/posts/<slug>.md` | 博客列表、最近更新、归档、标签、全文检索。打开完整阅读器 |
| HTML 实验 | `content/labs/<slug>.html` | 在实验室、博客和归档出现。用沙箱 iframe 直接交互 |
| 带附件的文章或站点 | `content/<栏目>/<slug>/index.md` 或 `index.html` | 保持目录内相对引用，整组复制 |
| 可玩作品 | `content/games/<slug>.html` 或独立目录 | 游戏空间、标签和搜索 |
| 音乐、履历、旅行视频、游戏视频 | `content/data/` 的相应 JSON | 按数组排列，详见下文 |

栏目与格式可独立指定。例如把一篇实验报告放进 labs，它仍用 Markdown 阅读器展示。Markdown 详情在 `posts/<slug>/index.html`，HTML 详情在 `html/<slug>/index.html`。点击卡片、归档行、标签列表中的条目或搜索结果直接进入独立页面。Markdown 展示完整正文，HTML 默认铺满视口，点“查看详情”返回作品介绍。只有点“预览”按钮才在当前页打开弹窗。按 Ctrl 或 Command 点击链接可在新标签页打开。

## 一次投送

保留原文件，在项目根目录按需要运行其中一条。命令只复制到源码目录，完成后重新构建。

```sh
npm run add -- "/incoming/缓存笔记.md" --slug cache-notes --tags "Java,缓存"
npm run add -- "/incoming/粒子.html" --slug particles --title "粒子实验"
npm run add -- "/incoming/racing-dist" --section games --slug racing
npm run add -- "/incoming/未完成.md" --slug work-in-progress --draft
```

- 选项还包括 `--section posts|labs|games`、`--description` 和 `--date YYYY-MM-DD`。导入命令遇到同名内容会停止，不覆盖已有文件。尽量使用小写英文与连字符，中文也可以。所有栏目共用唯一 slug。
- 缺少标题时取首个 Markdown 一级标题、HTML title 或文件名。导入命令遇到无日期的文件会把北京时间的导入日固定在配套 JSON，作为本次上架日。历史资料请传真实发布日期。手工直接复制且没有日期的条目不显示更新角标。
- 更新已有内容时编辑原文件和 `updated`，不要改 slug。删除时移除原文件和同名 JSON，或把整个作品目录移出 content，再重新构建。`draft: true` 只阻止生成公开页面，公开源码仓里的草稿仍可被人读到。
- 封面优先匹配 `assets/covers/<slug>.webp`，也支持 svg、png、jpg、jpeg。没有封面时使用站内图标。指定 `cover` 时使用相对于 assets 的路径。

## Markdown

```md
---
title: 一次缓存排查
date: 2026-06-01
updated: 2026-06-04
category: 技术
tags: [Java, 缓存]
description: 从一次超时开始记录排查过程。
draft: false
---

## 问题
这里写正文。可以使用表格、代码块、列表和相对图片。
```

支持 YAML、GFM 表格、任务列表、代码、外链、长文目录。正文会过滤脚本和危险属性。多文件文章将 `index.md` 和 `images/` 放在同一个条目目录内，正文用 `![图片说明](./images/figure.png)`。不可引用电脑绝对路径。

## HTML 与小项目

可直接使用原始 HTML，也可以在 head 中加入以下字段。

```html
<title>我的交互作品</title>
<meta name="description" content="拖动鼠标改变参数">
<meta name="blog-date" content="2026-06-01">
<meta name="blog-updated" content="2026-06-04">
<meta name="blog-category" content="可视化">
<meta name="blog-tags" content="Canvas,交互">
```

单文件的同名 `<slug>.json`、项目目录内的 `index.json` 可以覆盖元数据。示例为 `{"title":"轨迹","date":"2026-06-01","tags":["画布"],"draft":false}`。不要把作品数据文件也命名为 index.json。

多文件作品提交一个包含唯一 index.html 的静态目录。入口依赖使用 `./assets/...` 或其他目录内相对路径。Vite 类项目先按相对 base 导出静态成品。不要连同 node_modules、密钥、隐藏目录、后端服务或符号链接一起导入。构建器只复制允许的静态资源。

作品使用 `sandbox="allow-scripts"`，允许脚本运行。依赖同源存储、弹出窗口、跨域请求或模块加载的作品需要单独验证。弹窗关闭会卸载 iframe，停止声音与动画。公开托管前检查作品源代码，沙箱只在嵌入时生效。GitHub Pages 不提供服务端 API。

## 四份生活数据

- `music.json` 每首包含 id、title、artist、album、neteaseId、neteaseUrl、youtubeUrl。试听由第三方播放器提供，外链作为备用。
- `experience.json` 每项包含 org、dept、role、period、location、tags、highlights，可设置 logo。机构图标放在 assets/logos。
- `travel.json` 和 `gaming.json` 使用 title、subtitle、platform、tag、date、externalUrl，可选 embedUrl。只写支持嵌入的 HTTPS 播放器地址。旅行缺少封面时使用本地公路插画。
- 更新时间使用 YYYY-MM-DD。角标按北京时间今天与前六天统计，一个条目只计一次。文章与时间归档共用列表。只有年份、缺失日期和未来日期都不计入。

## 验收清单

执行 `npm test && npm run build && npm run check`。再用 `npm run preview` 检查新页面。核对卡片顺序、两种主题、移动宽度、中文标题、图片、代码、标签、搜索、弹窗关闭和独立链接。新实验至少完成一次真实交互。需要刷新内容时重新构建。默认仅在本地构建。得到明确发布指令后按 [发布手册](RELEASE.md) 操作，线上仅使用 dist。

