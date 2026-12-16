#!/usr/bin/env bash
# 발표용 장애 일으키기: 똑똑에 '팀 진행률' 기능 커밋을 올려요 (버그: 없는 칸 이름 'state' 를 읽음 → /api/state 500)
set -euo pipefail
. "$(dirname "$0")/common.sh"
sync_main
python3 - "$W/teamplay/web.py" <<'PY'
import sys, pathlib
p = pathlib.Path(sys.argv[1]); s = p.read_text(encoding="utf-8")
old = '''def state():
    return {
        "today": core.today().isoformat(),
        "members": core.list_members(),
        "tasks": core.list_tasks(),'''
new = '''def state():
    tasks = core.list_tasks()
    done = sum(1 for t in tasks if t["state"] == "완료")  # 팀 진행률
    return {
        "today": core.today().isoformat(),
        "members": core.list_members(),
        "tasks": tasks,
        "progress": round(done * 100 / len(tasks)) if tasks else 0,'''
assert old in s, "web.py 의 state() 모양이 예상과 달라요. reset.sh 를 먼저 돌려 주세요"
p.write_text(s.replace(old, new), encoding="utf-8")
PY
git -C "$W" commit -qam "대시보드에 팀 진행률(%) 추가"
push_main
wait_deploy
echo "💥 버그 있는 버전이 배포됐어요 → 30초~1분 뒤 Zabbix 에 '웹사이트 접속 실패' 경보가 떠요"
