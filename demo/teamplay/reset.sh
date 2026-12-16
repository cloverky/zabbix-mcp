#!/usr/bin/env bash
# 리허설 다시 하기: web.py 를 데모 전 모양(demo-base)으로 돌리는 커밋을 올리고, fix 브랜치와 기록을 지워요
set -euo pipefail
. "$(dirname "$0")/common.sh"
sync_main
git -C "$W" checkout -q demo-base -- teamplay/web.py
if git -C "$W" diff --cached --quiet; then echo "이미 데모 전 모양이에요"; else
  git -C "$W" commit -qm "데모 리허설 초기화"; push_main; wait_deploy; fi
git -C "$W" branch --list 'fix/*' | xargs -r git -C "$W" branch -q -D
rm -rf "$(dirname "$0")/../../ops-team/runs/INC-"*
echo "↺ 초기화 완료"
