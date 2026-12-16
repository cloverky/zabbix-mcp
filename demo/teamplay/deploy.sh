#!/usr/bin/env bash
# 배포 스크립트 (배포 Agent 가 써요. Claude Code 설정에서 '사람 승인'을 받아야만 실행돼요)
#   deploy.sh fix/브랜치   그 브랜치를 main 에 합쳐 GitHub 에 올림 → GitHub Actions 가 서버에 배포
#   deploy.sh rollback    마지막 합치기를 되돌리는 커밋을 올림
set -euo pipefail
. "$(dirname "$0")/common.sh"
B=${1:?"브랜치 이름 또는 rollback 이 필요해요"}
if [ "$B" = rollback ]; then
  sync_main
  git -C "$W" revert -m 1 --no-edit HEAD >/dev/null
else
  git -C "$W" rev-parse -q --verify "refs/heads/$B" >/dev/null || { echo "브랜치 $B 이 없어요"; exit 1; }
  sync_main
  git -C "$W" merge -q --no-ff --no-edit "$B"
fi
push_main
wait_deploy
