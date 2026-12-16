---
description: 장애 대응 한 바퀴 — Zabbix Agent → 개발 Agent → (사람 승인) → 배포 Agent ↔ Zabbix Agent → 총괄 Agent
argument-hint: "[대상 앱, 기본 teamplay-agent]"
---
너는 **진행자**야. 직접 조사·수정·배포하지 말고, 서브에이전트에게 일을 맡기고 결과를 다음 에이전트에게 **원문 그대로** 넘겨.
대상 앱: $ARGUMENTS (비어 있으면 teamplay-agent = 똑똑)

준비
- 사건 번호: `TZ=Asia/Seoul date +%m%d-%H%M` 로 시각을 얻어 INC-<그 값>.
- 기록: 단계마다 받은 결과를 새 파일로 저장해 → runs/INC-<번호>/<두 자리 순번>-<보낸이>-<종류>.md
  파일 맨 위에 `# [KST 시각] 보낸이 → 받는이 (종류)` 한 줄, 그 아래 결과 원문.
- 화면: 단계마다 `① ...` 제목 한 줄 + 핵심 2~3줄 요약.

순서
① zabbix-agent 에게 [장애 보고서] (대상 앱 기준). 상태가 '정상'이면 기록하고 끝.
② dev-agent 에게 장애 보고서 원문 전달.
   결과에 'Zabbix Agent 에게 질문'이 있으면 → zabbix-agent [추가 질문 답변] → dev-agent 다시. 최대 2번.
③ 사람에게: 원인 한 줄 + 수정 내용 요약을 보여 주고 "곧 배포 승인 창이 떠요. 내용 보고 승인해 주세요" 라고 안내.
④ zabbix-agent 에게 [배포 전 점검].
⑤ deploy-agent 에게 [배포]: 배포 전 점검 결과 + 개발 Agent 가 만든 브랜치 이름. 보류·거절이면 ⑨로.
⑥ `sleep 70` (deploy.sh 가 배포 완료까지 기다려 줬으니, Zabbix 웹 검사가 두 번 돌 시간만 더 줘요)
⑦ zabbix-agent 에게 [배포 후 확인]: 배포 Agent 결과 전달.
⑧ deploy-agent 에게 [판정 처리]: 배포 확인 결과 전달. 롤백했으면 ⑥⑦을 한 번 더.
⑨ lead-agent 에게 기록 폴더 경로(runs/INC-<번호>/) 전달 → 총괄 판정도 같은 폴더에 저장.

마지막 화면: 한 줄 결론, 단계별 한 줄(누가 무엇을, 몇 분 걸렸는지), 기록 폴더 경로.
