#!/usr/bin/env bash
# .env 처음 만들기: DB 비밀번호는 서버에서 무작위로 만들고, LLM 설정은 teamplay-agent 것을 복사해요.
# (값이 화면에 찍히지 않게 해요. ZABBIX_TOKEN 은 set-token.sh 로 따로 넣어요.)
set -euo pipefail
cd "$(dirname "$0")/.."
[ -f .env ] && { echo ".env 이미 있음"; exit 0; }
umask 077
{
  echo "DB_PASSWORD=$(openssl rand -hex 16)"
  echo "ZABBIX_TOKEN="
  grep -hE '^LLM_(BASE_URL|MODEL|NO_THINK|API_KEY)=' ~/teamplay-agent/config.env ~/teamplay-agent/.env 2>/dev/null || true
} > .env
echo ".env 만듦: $(cut -d= -f1 .env | tr '\n' ' ')"
