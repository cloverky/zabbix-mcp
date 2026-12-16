# [2026-12-16 11:31 KST] dev-agent → 진행자 (수정 결과)

## 개발 Agent 결과 (개발 Agent → 진행자)

- **원인**: `/home/ubuntu/work/teamplay-agent/teamplay/web.py:59` 에서 `t["state"] == "완료"` 로 읽는데, `core.list_tasks()` 가 돌려주는 할 일 딕셔너리에는 `state` 키가 없고 `status` 키만 있습니다. 근거는 `core.py:63` 의 SELECT 에 `t.status` 가 있다는 점입니다. 그래서 `KeyError: 'state'` 가 납니다. 이 코드는 커밋 `ca01c99` "대시보드에 팀 진행률(%) 추가"에서 들어왔습니다. 이 커밋은 `web.py` 만 바꿨습니다.
- **보고서 근거와 맞는가**: 맞습니다.
  - `KeyError: 'state'` 가 이 줄과 일치합니다.
  - `GET /api/state` 만 500 이 나는 것도 이 핸들러에 `ca01c99` 코드가 있기 때문입니다.
  - 시작 시각(11:26:31 KST)이 커밋(11:25:53)과 컨테이너 재시작(11:26:13) 직후인 것과도 맞습니다.
  - 자원은 정상이고 `main-site` 와 `landing` 은 200 이므로, 다른 원인은 보이지 않습니다.
  - 로그에는 앱 프레임이 없었지만, diff 에서 `["state"]` 로 접근하는 곳은 이 한 군데뿐입니다.
- **수정**
  - 브랜치: `fix/progress-status-key`, 커밋 `b9027dc`.
  - `web.py:59` 의 `t["state"]` 를 `t["status"]` 로 바꾼 1줄입니다.
  - 진행률 계산(`progress`)은 그대로 두었습니다.
- **테스트**: `test.sh` 통과. 출력은 "/api/state 정상 — 3 개 할 일, 진행률 33" 입니다.
- **참고**: 지금 `main` 의 `web.py:59` 에는 예전 `t["state"]` 가 그대로 있습니다. 수정은 `fix/progress-status-key` 브랜치에만 있어서 정상입니다. 수정을 `main` 에 합치는 건 배포 Agent 가 합니다. push 는 하지 않았습니다.
- **Zabbix Agent 에게 질문**: 없음
- **배포 Agent 에게**
  - 배포할 브랜치는 `fix/progress-status-key`(커밋 `b9027dc`)이고, `main` 에 반영해야 Actions 가 배포합니다.
  - 배포 후 `teamplay-site` 웹 검사의 3번 단계 `api-state` 가 200 으로 돌아왔는지 확인해 주세요.
  - 컨테이너 로그에 `KeyError: 'state'` 가 더 안 찍히는지도 봐 주세요.
  - 롤백(`ca01c99`)은 진행률 기능이 같이 빠지므로, 수정 배포가 실패할 때만 쓰는 게 좋습니다.
  - SSH 로그인 실패 급증은 이번 건과 무관해 보여 손대지 않았습니다.
