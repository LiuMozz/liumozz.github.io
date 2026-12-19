# White Studio 发布记录

## 2026-12-20 · 单仓双部署（北京时间）

[源码提交 8d26ac9](https://github.com/LiuMozz/liumozz.github.io/commit/8d26ac9b719a597372ca8fa99963285f31a25d91) 使用同一主仓发布 [Pages](https://github.com/LiuMozz/liumozz.github.io/actions/runs/50514799687) 和 [Cloudflare](https://github.com/LiuMozz/liumozz.github.io/actions/runs/50514799645)。上个主仓版本为 `d6ea3d7`。两个首页使用 Liu Mozz 署名，常规首页增加人物动画，条目默认全页打开，预览单独触发，音乐屋保留空歌单。

旧仓已退出发布。首次双部署后检查发现，Cloudflare 的 Git 自动构建重复触发，覆盖了站点域名。关闭该开关并从同一提交重跑 Workers，生成版本 `27c1d586-240f-4896-bd56-00408d2f3ae9`。后续发布由主仓的两条 Actions 工作流负责，操作步骤见 [发布手册](RELEASE.md)。

## 2026-12-20 · 双首页首版（北京时间）

| 目标 | 发布前 main | 新提交 | 自动化 |
| --- | --- | --- | --- |
| [GitHub Pages](https://liumozz.github.io/) | `ce4db7a134796a453120e79b8b58557239d62e70` | [d6ea3d7](https://github.com/LiuMozz/liumozz.github.io/commit/d6ea3d799e2484a978c63dcdfc6d69168ab3177b) | [Pages 构建与发布](https://github.com/LiuMozz/liumozz.github.io/actions/runs/50508463362) |
| [Cloudflare Worker](https://liuzs.liurushwhite.workers.dev/) | 旧版独立源码 | `45ddad0` | 本机 Wrangler |

Cloudflare 由本地 Wrangler 发布，Worker 为 `liuzs`，版本 `aef54cd3-a8ca-4177-b519-9dc86f273f6d`。本次未向 GitHub 上传 Cloudflare 凭据。

两个站点均已对照各自的生产构建检查以下线上内容。部分请求使用版本参数避开缓存。

- 常规首页、展示首页、文章列表和实验室列表。
- Java 刷题总结、银河星空详情页和 Canvas 实际作品。
- `assets/ui.js` 和 `assets/avatar-ccf100d0d719.glb`。模型共 3,777,520 字节，SHA-256 为 `ccf100d0d719fdaf04b4a6ed34acf6fc08b64e757edea25be65f38ecbf8d500f`。

该历史版本点击条目时默认弹窗。开发版新增的全页阅读、整页体验、独立预览按钮、测试和发布手册未随首版上传。后续须获得新的发布指令。

