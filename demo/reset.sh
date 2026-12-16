#!/usr/bin/env bash
# 리허설 다시 하기: 데모 가게를 v1 로 돌리고, 고침 브랜치와 기록을 지워요
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd)
cd "$HOME/demo-app"
git checkout -q main && git reset -q --hard v1
git branch --list 'fix/*' | xargs -r git branch -q -D
git tag -f prev-deploy >/dev/null
docker compose up -d --build --quiet-pull 2>&1 | grep -E "Started|Error" || true
rm -f "$D/../ops-team/runs/"*.md
echo "↺ v1 로 초기화 완료"
