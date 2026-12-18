# Zabbix + MCP · Agent

서버에 Zabbix 를 깔고, Zabbix 정보와 서버 로그를 MCP 로 감싸서, 서버 안 Agent 가 확인하게 만든 숙제예요.
설계와 '고민해 보기' 답은 [DESIGN.md](DESIGN.md) 에 있어요.

감시 대상은 제 개인 프로젝트 **똑똑**([cloverky/teamplay-agent](https://github.com/cloverky/teamplay-agent))이고, 실제 장애 1건을 Agent 4명이 처리한 기록은 [ops-team/runs/INC-1216-1129](ops-team/runs/INC-1216-1129)에 있어요.

## 서버에 올리기 (처음 한 번)
```bash
# PC 에서
tar czf - docker-compose.yml ops scripts .gitignore | ssh fde-server 'mkdir -p ~/zabbix-mcp && tar xzf - -C ~/zabbix-mcp'
# 서버에서
cd ~/zabbix-mcp
bash scripts/init-env.sh        # .env (DB 비밀번호 무작위, LLM 설정 복사)
bash scripts/install-agent.sh   # 서버 본체에 zabbix-agent2
docker compose up -d --build
```

## Zabbix 화면 보기 + API 토큰 만들기
```bash
ssh -N -L 8081:127.0.0.1:8081 fde-server     # 켜 둔 채로 http://localhost:8081
```
1. Admin / zabbix 로 로그인 → **비밀번호부터 바꾸기** (User settings → Profile)
2. User settings → API tokens → Create API token → 만들어진 토큰 복사
3. `ssh -t fde-server bash ~/zabbix-mcp/scripts/set-token.sh` 에 붙여넣기
4. `ssh fde-server "cd ~/zabbix-mcp && docker compose exec -T ops python zbx_setup.py"`

## 쓰기
```bash
docker compose exec ops python agent.py "지금 서버 괜찮아?"
docker compose exec ops python agent.py --incident
docker compose exec ops python agent.py --deploy-check teamplay-agent
```

### PC 의 Claude Code 에서 MCP 로 바로 쓰기
```bash
claude mcp add zabbix -- ssh fde-server docker exec -i zabbix-ops-1 python zabbix_mcp.py
claude mcp add server-logs -- ssh fde-server docker exec -i zabbix-ops-1 python logs_mcp.py
```
