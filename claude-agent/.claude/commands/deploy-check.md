---
description: 배포 후 정상 확인 → 배포 Agent 에게 답할 결과
argument-hint: <repo, 예: teamplay-agent>
---
배포 Agent 가 '$ARGUMENTS' 를 방금 배포했어 (비어 있으면 teamplay-agent). 배포가 정상인지 MCP 도구로 확인해서 아래 형식 그대로 답해.
비교 기준: 마지막 컨테이너 시작 시각(=배포 시각) 이전 30분 vs 이후.

## 배포 확인 결과 (Zabbix Agent → 배포 Agent)
- 판정: 정상 / 주의 / 롤백 권장
- 배포: (deploy_history 의 커밋, 메시지, 컨테이너 시작 시각)
- 컨테이너: (실행 중인지, 재시작 횟수)
- 웹 검사: (zabbix_web_check 결과)
- 배포 뒤 새 문제: (zabbix_events 중 배포 이후 '발생', 없으면 없음)
- 배포 뒤 에러 로그: (container_logs grep='error|exception|traceback| 5\d\d ' 결과 요약)
- 자원: (CPU·메모리 배포 전후 비교, zabbix_history)
- 근거가 부족한 부분: (확인 못 한 것)

판정 기준 — 롤백 권장: 재시작 반복, 웹 검사 실패, 배포 뒤 '높음' 이상 문제 / 주의: 응답시간 2배 이상, 에러 로그 증가 / 그 외 정상.
