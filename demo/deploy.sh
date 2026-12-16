#!/usr/bin/env bash
# 배포 스크립트 (배포 Agent 가 써요. Claude Code 설정에서 '사람 승인'을 받아야만 실행돼요)
#   deploy.sh               지금 main 그대로 다시 배포
#   deploy.sh fix/브랜치     그 브랜치를 main 에 합쳐서 배포 (합치기 전 상태를 prev-deploy 로 기억)
#   deploy.sh rollback      prev-deploy 로 되돌리기
set -euo pipefail
cd "$HOME/demo-app"
git checkout -q main
case "${1:-}" in
  "") ;;
  rollback) git reset -q --hard prev-deploy ;;
  *) git rev-parse -q --verify "refs/heads/$1" >/dev/null || { echo "브랜치 $1 이 없어요"; exit 1; }
     git tag -f prev-deploy >/dev/null
     git merge -q --no-ff --no-edit "$1" ;;
esac
docker compose up -d --build --quiet-pull 2>&1 | grep -E "Started|Running|Error" || true
echo "배포 완료: $(git log -1 --format='%h %s') @ $(TZ=Asia/Seoul date '+%m-%d %H:%M:%S') KST"
