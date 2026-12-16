#!/usr/bin/env bash
# Zabbix API 토큰을 .env 에 넣어요. 입력한 값은 화면에 안 보여요.
set -euo pipefail
cd "$(dirname "$0")/.."
read -rsp "Zabbix API 토큰 붙여넣기 (안 보여도 정상): " T; echo
[ ${#T} -ge 32 ] || { echo "토큰이 너무 짧아요. 다시 복사해 주세요"; exit 1; }
sed -i "s|^ZABBIX_TOKEN=.*|ZABBIX_TOKEN=$T|" .env
docker compose up -d --force-recreate ops >/dev/null
echo "저장 ✓ (토큰 길이 ${#T}자)"
