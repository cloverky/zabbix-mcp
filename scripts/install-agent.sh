#!/usr/bin/env bash
# 01 · 서버 본체에 zabbix-agent2 설치 (공식 Zabbix 저장소, 7.0 LTS)
# 서버 본체에 깔아야 진짜 서버의 CPU·메모리·디스크·로그·도커를 볼 수 있어요.
set -euo pipefail
if ! dpkg -s zabbix-agent2 >/dev/null 2>&1; then
  cd /tmp
  wget -q https://repo.zabbix.com/zabbix/7.0/ubuntu/pool/main/z/zabbix-release/zabbix-release_latest_7.0+ubuntu24.04_all.deb
  sudo dpkg -i zabbix-release_latest_7.0+ubuntu24.04_all.deb
  sudo apt-get update -q
  sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -q zabbix-agent2
fi
C=/etc/zabbix/zabbix_agent2.conf
# Server: 도커 안 Zabbix 서버(172.16.0.0/12)만 물어볼 수 있게. ServerActive: 에이전트가 보낼 곳.
sudo sed -i -E 's|^Server=.*|Server=127.0.0.1,172.16.0.0/12|; s|^ServerActive=.*|ServerActive=127.0.0.1:10051|; s|^Hostname=.*|Hostname=fde-server|' "$C"
# adm: syslog·auth.log 읽기 / docker: 컨테이너 상태 읽기 (Docker 템플릿 공식 요구사항)
sudo usermod -aG adm,docker zabbix
sudo systemctl enable --now zabbix-agent2
sudo systemctl restart zabbix-agent2
sudo grep -E '^(Server|ServerActive|Hostname)=' "$C"
systemctl is-active zabbix-agent2
