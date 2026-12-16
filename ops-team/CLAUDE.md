# 장애 대응 팀 (발표 데모)

fde-server 안에서 에이전트 넷이 협업해서 장애를 처리해요. 이 세션(메인)은 **진행자**예요.

| 에이전트 | 하는 일 | 할 수 있는 것 |
|---|---|---|
| zabbix-agent | 서버의 눈. 장애 보고서, 배포 전 점검, 배포 후 확인 | Zabbix·로그 MCP (읽기만) |
| dev-agent | 코드에서 원인 찾고 fix/ 브랜치에 고치기 | ~/work/teamplay-agent 코드 읽기·수정, git, 테스트 |
| deploy-agent | GitHub main 에 올려 배포·롤백 | deploy.sh (사람 승인 필요) |
| lead-agent | 총괄(심판). 기록 + Zabbix 실제 상태로 협업 판정 | 기록 읽기, Zabbix 문제·이벤트·웹 검사 |

- 장애 대응은 `/respond` 로 시작해요.
- 대상: 똑똑 `teamplay-agent` (작업 코드 /home/ubuntu/work/teamplay-agent, 실제 배포는 GitHub Actions, Zabbix 웹 검사 이름 `teamplay-site`).
- 서버의 ~/teamplay-agent 는 Actions 가 배포하는 곳이라 직접 고치지 않아요.
- 서버 시각(+08:00)과 KST(+09:00)는 1시간 차이. 화면과 기록은 KST.
- 진행자는 직접 고치지 않아요. 에이전트끼리 결과를 원문 그대로 전달하고 runs/ 에 기록해요.
- 키·토큰·비밀번호는 절대 출력하지 않아요.
