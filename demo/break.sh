#!/usr/bin/env bash
# 발표용 장애 일으키기: '쿠폰 할인 기능' 커밋을 배포해요 (버그가 들어 있음)
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd)
cd "$HOME/demo-app"
git tag -f prev-deploy >/dev/null
cp "$D/buggy/app.py" app.py
git commit -qam "쿠폰 10% 할인 기능 추가"
docker compose up -d --build --quiet-pull 2>&1 | grep -E "Started|Error" || true
echo "💥 버그 있는 버전 배포됨: $(git log -1 --format='%h %s')  → 1~2분 뒤 Zabbix 에 경보가 떠요"
