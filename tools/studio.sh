#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")/.."
if [[ -s "$HOME/.nvm/nvm.sh" ]]; then
  source "$HOME/.nvm/nvm.sh"
  nvm use --silent 24
fi
case "${1:-build}" in
  dev|preview) exec npm run "$1" ;;
  build|verify|publish) ;;
  *) echo "Usage: bash tools/studio.sh dev|preview|build|verify|publish" >&2; exit 2 ;;
esac

npm test
npm run build
npm run check
case "${1:-build}" in
  verify|publish)
    # Only Git receives the credential. No auth header is persisted or passed as a CLI argument.
    repo=https://github.com/LiuMozz/liumozz.github.io.git
    [[ "$(git remote get-url --push origin)" == "$repo" ]] || { echo 'Unexpected push target' >&2; exit 1; }
    [[ "$(git branch --show-current)" == main ]] || { echo 'Switch to main first' >&2; exit 1; }
    git check-ignore -q .env.local || { echo 'Local credentials must stay untracked' >&2; exit 1; }
    args=(--dry-run)
    if [[ "$1" == publish ]]; then
      [[ -z "$(git status --porcelain)" ]] || { echo 'Review and commit local edits before publishing.' >&2; exit 1; }
      args=()
    fi
    auth=$(node -e '
      const {GITHUB_USERNAME:user,GITHUB_PAT:token}=require("node:util").parseEnv(require("node:fs").readFileSync(".env.local","utf8"))
      if(!user||!token)throw Error("Missing GitHub credentials")
      process.stdout.write("Authorization: Basic "+Buffer.from(user+":"+token).toString("base64"))
    ')
    GIT_TERMINAL_PROMPT=0 STUDIO_HEADER="$auth" git -c credential.helper= -c http.followRedirects=false \
      --config-env="http.$repo.extraheader=STUDIO_HEADER" push "${args[@]}" origin HEAD:refs/heads/main
    ;;
esac
