# [2026-12-16 11:30 KST] zabbix-agent → 진행자/dev-agent (장애 보고서)

## 장애 보고서 (Zabbix Agent → 개발 Agent)

- **상태: 장애**

- **증상** (zabbix_problems)
  - 웹사이트 접속 실패 (실패 단계 3), 심각도 높음, 시작 12-16 11:26:31 KST, 미확인 (eventid 114)
  - 별건: SSH 로그인 실패 급증 (10분에 30번 넘게), 경고, 시작 12-16 09:26:22 KST. 이번 장애와 관련 있다는 근거는 없고, 이번엔 auth 로그를 보지 않았음.

- **영향 범위** (zabbix_web_check, 12-16 11:30:01 KST)
  - 실패 단계는 3번 `api-state`입니다. 응답 코드가 500입니다.
  - 마지막 오류 메시지: `response code "500" did not match any of the required status codes "200"`
  - `main-site`는 200(0.043s), `landing`은 200(0.040s)으로 정상입니다.
  - 사용자 영향은 `GET /api/state`를 쓰는 기능에서 나타납니다. 앱 상태를 불러오는 부분일 가능성이 큽니다. 화면에 어떻게 보이는지는 확인 못 함.

- **근거** (container_logs teamplay-agent)
  ```
  12-16 11:27:01 [stderr] KeyError: 'state'
  12-16 11:27:31 [stdout] INFO:     172.19.0.1:46456 - "GET /api/state HTTP/1.1" 500 Internal Server Error
  12-16 11:27:31 [stderr] ERROR:    Exception in ASGI application
  12-16 11:30:01 [stdout] INFO:     172.19.0.1:39280 - "GET /api/state HTTP/1.1" 500 Internal Server Error
  12-16 11:30:01 [stderr] KeyError: 'state'
  ```
  - 30초마다 같은 오류가 반복됩니다. 11:27~11:30 로그 전체에서 같은 패턴입니다.
  - 로그에는 starlette 내부 프레임만 보이고 앱 코드의 파일·함수 이름은 없습니다.

- **배포와의 관계** (deploy_history, list_containers)
  - 마지막 커밋은 `ca01c99` "대시보드에 팀 진행률(%) 추가"입니다. 작성자는 ops-team이고 시각은 12-16 11:25:53 KST입니다.
  - 컨테이너 `teamplay-agent`는 12-16 11:26:13 KST에 다시 떴습니다. 재시작 횟수는 0이고, OOM은 아니며 실행 중입니다.
  - 장애는 11:26:31 KST에 시작했고, 컨테이너 재시작 18초 뒤입니다. 배포 직후에 시작했습니다.
  - 그 전 커밋은 12-12입니다.

- **서버 자원** (zabbix_host_overview)
  - CPU 3.8%, 가용 메모리 906MB, 디스크 24.5%, 부하 0.41, 에이전트 연결 정상입니다. 자원 문제는 아닙니다.

- **의심 원인: 확실도 높음**
  - `ca01c99`(팀 진행률 추가)가 `/api/state` 응답을 만드는 코드에서 `'state'` 키를 읽는데, 그 키가 없는 것으로 보입니다.
  - 근거는 배포 직후 시작했다는 시점, `KeyError: 'state'`, 그리고 이 엔드포인트만 실패한다는 점입니다.
  - 커밋 diff는 내가 확인하지 못했습니다.

- **개발 Agent 에게 부탁**
  - `ca01c99`의 diff에서 `/api/state` 핸들러와 `["state"]`로 딕셔너리에 접근하는 코드를 찾아 주세요. 진행률(%) 계산이 추가된 부분이 우선입니다.
  - 키가 없을 때의 처리(`.get`이나 기본값)와, 저장된 데이터 구조가 이번 변경과 맞는지 확인해 주세요.
  - 수정 후 `/api/state`가 200을 반환하는지 테스트해 주세요.
  - 급하면 배포 Agent가 `ca01c99` 롤백을 검토할 수 있습니다. 롤백은 내가 판단할 일이 아니라 참고 의견입니다.
