# White Studio 发布手册

## 授权边界

默认只在本地开发和验证。只有用户明确要求发布、上线或推送时才更新远端。推送到主分支会触发部署。一次授权仅覆盖当次确定的版本。不要把发布命令加入开发、预览或普通构建脚本。

## 一个仓库，两个站点

唯一发布源为 [LiuMozz/liumozz.github.io](https://github.com/LiuMozz/liumozz.github.io) 的 `main` 分支。旧备份仓不参与同步。两个站点使用同一个提交，独立构建，根路径是常规首页，`/orbit.html` 是展示首页。

| 平台 | 站点 | 工作流 | 构建 |
| --- | --- | --- | --- |
| GitHub Pages | [liumozz.github.io](https://liumozz.github.io/) | `.github/workflows/deploy.yml` | `npm run build -- --web-only` |
| Cloudflare Workers | [liuzs.liurushwhite.workers.dev](https://liuzs.liurushwhite.workers.dev/) | `.github/workflows/deploy-cloudflare.yml` | `npm run build:worker` |

Pages 工作流使用 Pages 返回的地址。Worker 构建使用自己的站点地址生成 RSS、站点地图和 404 页。两种构建都输出 `dist/`，每次都会重新生成目录，上传前要确认渠道。Worker 名为 `liuzs`，配置在 `wrangler.jsonc`。

**只保留 GitHub Actions 自动发布。** 主仓已配置两项 Cloudflare Actions Secrets。Cloudflare 控制台中 `liuzs` 的 Workers Builds 自动构建开关应保持关闭（`auto_build_enabled=false`）。开启后，同一次推送会再触发一份部署，可能覆盖 Worker 专用的 RSS、站点地图与 404 页面。不要停用 Worker 本身。

## 本机快捷入口

在 white-studio 根目录直接打开 PowerShell。所有入口以脚本所在目录为准，无需其他博客项目或临时发布目录。Windows 入口调用本机 WSL，直接用 WSL 时改为 `bash tools/studio.sh 命令名`。

| PowerShell 命令 | 操作 |
| --- | --- |
| `.\studio.ps1 dev` | 启动本地开发服务，监听源码和内容 |
| `.\studio.ps1 build` | 本地测试、生成线上和离线文件、检查链接 |
| `.\studio.ps1 preview` | 本机预览已构建的 dist |
| `.\studio.ps1 verify` | 构建并使用 Git 的 dry-run 验证连接，不修改远端 |
| `.\studio.ps1 publish` | 仅在明确授权后运行。构建并推送已提交的 main，自动触发双站部署 |

发布前用 Git 检查改动，选择要提交的文件并创建本地提交。发布命令不会自动暂存、提交或强推。初次接入采用浅克隆，完整历史保存在远端。

本机 `.env.local` 不进入 Git。Git 身份和认证使用 GITHUB_USERNAME、GITHUB_EMAIL 和 GITHUB_PAT。Git 推送凭据只在当前子进程内使用。Cloudflare 日常发布使用主仓 Actions Secrets。本机 CLOUDFLARE_ACCOUNT_ID 和 CLOUDFLARE_API_TOKEN 可用于核验或获得授权后的应急部署。不要把整个开发目录当发布包上传，静态托管只使用 dist。

## 发布步骤

1. 记录当前远端 main 提交和 Worker 版本。以最新本地源码为准，在干净的主仓工作区准备快照，先合并远端新增内容。保留历史 `assets-3d/`、`.agent/` 和两份工作流。禁止使用旧压缩包或旧发布脚本覆盖。不要提交本机路径、密钥、`.env*`、`node_modules/`、`.prototype/`、`site/`、`dist/`、离线 HTML、原始模型或音频。
2. Node.js 24 下运行 `npm ci`、`npm test`、`npm run build` 和 `npm run check`。有 Chrome 与 Playwright 时运行 `node tests/site.cjs`。涉及模型时加跑 `node tests/classic-motion.cjs` 和 `node orbit/animation-test.cjs`。检查暂存差异。
3. 普通提交后运行一次 `.\studio.ps1 publish`，由它推送 main。禁止强推。网络超时先核对远端提交。使用 GitHub API 时同样要核对父提交和 Git 数据树，非强制更新 main。
4. 等待 [Actions](https://github.com/LiuMozz/liumozz.github.io/actions) 中 Pages 的 build、deploy 成功。单独检查 Workers 的 `Deploy static assets` 步骤。它成功则无需本地重复部署。若跳过，仅代表完成构建检查，按下节从同一提交发布。
5. 两端分别验证首页、展示页、文章、实验、音乐页、JS、人物 GLB、RSS 和站点地图。跟随重定向，核对内容与本次构建一致。记录提交、工作流链接、Worker 版本与未发布事项。单边失败只重试失败的一侧。核对 Workers 工作日志中的 Current Version ID 与 Cloudflare 正在接收流量的版本。若不符，排查重复发布后再单独重跑 Workers 工作流。

## Cloudflare 凭据和本机发布

只有主仓配置 `CLOUDFLARE_API_TOKEN` 和 `CLOUDFLARE_ACCOUNT_ID` 两项 Actions Secrets 时才自动部署。未经用户明确授权不要向平台写入本机密钥。不得把密钥写入代码、日志、Git URL 或命令参数。

如使用本机凭据，在核对与 main 同一提交的干净工作区里使用已认证的 Wrangler 或仅给 Wrangler 子进程提供环境变量。先执行 `npm ci`。以下命令分别用于试部署和正式发布，正式发布需要当次发布授权。

```sh
npm run build:worker && npm run check
npx wrangler@4.176.0 deploy --config wrangler.jsonc --dry-run
npm run deploy:worker
```

安装过同版本 Wrangler 时可以直接在通过检查的 Worker 构建目录执行 `wrangler deploy --config wrangler.jsonc`。本地工作区的普通预览可用 `npm run build` 恢复。

## 回退

获得回退授权后，从同一仓库的上个可用版本创建反向提交并验证。若临时回退了 Worker，要对照主仓源码，防止下一次发布再次引入故障。历史版本见 [发布记录](RELEASES.md)。
