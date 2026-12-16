#!/usr/bin/env bash
# 데모 가게 처음 설치: ~/demo-app 에 git 저장소를 만들고 v1 을 배포해요. (한 번만)
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd); APP=$HOME/demo-app
[ -d "$APP/.git" ] && { echo "이미 있음: $APP"; exit 0; }
mkdir -p "$APP" && cp -r "$D/app/." "$APP/"
cd "$APP" && git init -q -b main && git config user.name "demo-team" && git config user.email "demo@localhost"
git add -A && git commit -qm "데모 가게 v1: 메뉴 API" && git tag v1
bash "$D/deploy.sh"
