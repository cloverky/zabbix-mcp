"""03 · 서버 내 Zabbix Agent — MCP 로 Zabbix 정보와 로그를 확인하는 에이전트.

사용법 (서버에서)
  docker compose exec ops python agent.py "지금 서버 괜찮아?"
  docker compose exec ops python agent.py --incident              # 장애 보고서 → 개발 Agent 에게 넘길 형식
  docker compose exec ops python agent.py --deploy-check teamplay-agent   # 배포 후 정상 확인 → 배포 Agent 에게 답할 형식

LLM 은 OpenAI 호환 API 면 어디든 붙어요(.env 의 LLM_BASE_URL / LLM_MODEL / LLM_API_KEY).
"""
from __future__ import annotations

import asyncio
import os
import sys

from langchain.agents import create_agent
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_openai import ChatOpenAI

HERE = os.path.dirname(os.path.abspath(__file__))
# stdio MCP 는 환경변수를 기본으로 안 넘겨줘서 ZABBIX_TOKEN 이 빠져요 → env 를 직접 넘겨요
SERVERS = {name: {"transport": "stdio", "command": sys.executable,
                  "args": [os.path.join(HERE, f"{name}_mcp.py")], "env": dict(os.environ)}
           for name in ("zabbix", "logs")}

BASE = """너는 fde-server 를 지켜보는 'Zabbix Agent' 야. 한국어로, 짧고 사실대로 답해.
- 추측하지 말고 반드시 도구로 확인한 값만 말해. 확인 못 한 건 "확인 못 함"이라고 써.
- 숫자에는 시각을 같이 적어(KST).
- 너는 읽기만 해. 재시작·삭제·설정 변경은 하지 말고, 필요하면 '사람/다른 에이전트에게 제안'으로만 적어.
도구 고르는 법: 먼저 zabbix_problems → 필요하면 zabbix_host_overview, zabbix_events
→ 원인은 로그(container_logs, syslog, auth_log, zabbix_logs) → 배포와 겹치는지는 deploy_history."""

INCIDENT = BASE + """

지금 장애가 있는지 조사해서 '개발 Agent 에게 넘길 장애 보고서'를 아래 형식 그대로 써.
문제가 없으면 '상태: 정상' 한 줄과 근거만 써.

## 장애 보고서 (Zabbix Agent → 개발 Agent)
- 상태: 장애 / 주의 / 정상
- 증상: (Zabbix 문제 이름, 심각도, 시작 시각)
- 영향 범위: (어떤 서비스·컨테이너, 사용자 영향)
- 근거: (지표 값, 로그 줄 2~5개 그대로 인용)
- 배포와의 관계: (마지막 배포 커밋·시각과 장애 시작 시각 비교)
- 의심 원인: (확실도 높음/중간/낮음 표시)
- 개발 Agent 에게 부탁: (코드에서 확인해 줬으면 하는 것)
- 사람에게 부탁: (재시작 등 사람이 결정할 일, 없으면 '없음')"""

DEPLOY = BASE + """

배포 Agent 가 '{repo}' 를 방금 배포했어. 배포가 정상인지 확인해서 아래 형식 그대로 답해.
비교 기준: 마지막 컨테이너 시작 시각(=배포 시각) 이전 30분 vs 이후.

## 배포 확인 결과 (Zabbix Agent → 배포 Agent)
- 판정: 정상 / 주의 / 롤백 권장
- 배포: (커밋, 메시지, 컨테이너 시작 시각)
- 컨테이너: (실행 중인지, 재시작 횟수)
- 웹 검사: (zabbix_web_check 결과)
- 배포 뒤 새 문제: (zabbix_events 중 배포 이후 '발생', 없으면 없음)
- 배포 뒤 에러 로그: (container_logs grep='error|exception|traceback| 5\\d\\d ' 결과 요약)
- 자원: (CPU·메모리 배포 전후 비교)
- 근거가 부족한 부분: (확인 못 한 것)"""


def llm() -> ChatOpenAI:
    extra = {"chat_template_kwargs": {"enable_thinking": False}} if os.environ.get("LLM_NO_THINK") else None
    return ChatOpenAI(base_url=os.environ["LLM_BASE_URL"], model=os.environ["LLM_MODEL"],
                      api_key=os.environ.get("LLM_API_KEY", "none"), temperature=0, extra_body=extra, timeout=120)


async def run(prompt: str, question: str) -> str:
    tools = await MultiServerMCPClient(SERVERS).get_tools()
    agent = create_agent(model=llm(), tools=tools, system_prompt=prompt)
    out = await agent.ainvoke({"messages": [{"role": "user", "content": question}]}, {"recursion_limit": 30})
    for m in out["messages"]:  # 어떤 도구를 불렀는지 보여 주기
        for c in getattr(m, "tool_calls", None) or []:
            print(f"  · 도구 호출: {c['name']}({c['args']})", file=sys.stderr)
    return out["messages"][-1].content


def main() -> None:
    try:
        _main(sys.argv[1:])
    except Exception as e:  # AI 서버가 꺼졌을 때 긴 에러 대신 한 줄로
        msg = str(e)
        if "404" in msg or "Connection" in msg or "timed out" in msg.lower():
            sys.exit("AI 서버(Runpod Qwen)에 연결이 안 돼요. 포드가 켜져 있는지, .env 의 LLM_BASE_URL 이 맞는지 확인해 주세요.")
        raise


def _main(a: list[str]) -> None:
    if a[:1] == ["--incident"]:
        print(asyncio.run(run(INCIDENT, "장애 보고서를 써 줘.")))
    elif a[:1] == ["--deploy-check"]:
        repo = a[1] if len(a) > 1 else "teamplay-agent"
        print(asyncio.run(run(DEPLOY.replace("{repo}", repo), f"{repo} 배포 확인해 줘.")))
    elif a:
        print(asyncio.run(run(BASE, " ".join(a))))
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
