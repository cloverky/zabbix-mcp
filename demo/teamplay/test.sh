#!/usr/bin/env bash
# 개발 Agent 용 테스트: 고친 코드로 /api/state 를 실제로 불러 봐요 (똑똑 이미지 안에서, 임시 DB)
set -euo pipefail
W=$HOME/work/teamplay-agent
docker run --rm -e DB_PATH=/tmp/t.db -v "$W":/src:ro -w /src teamplay-agent-web python -c '
from teamplay import db, web
db.init()
s = web.state()
print("통과: /api/state 정상 —", len(s["tasks"]), "개 할 일, 진행률", s.get("progress", "(없음)"))
'
