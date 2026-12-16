"""02 · Zabbix MCP 서버 — Zabbix 가 모은 정보를 에이전트가 쓸 수 있는 '도구'로 감싸요.

- Zabbix API(JSON-RPC)를 API 토큰으로 불러요. 토큰은 .env 의 ZABBIX_TOKEN 에만 있어요.
- 전부 읽기 전용이에요. 설정을 바꾸거나 문제를 닫는 도구는 일부러 안 만들었어요.
- 실행: python zabbix_mcp.py  (stdio MCP 서버)
"""
from __future__ import annotations

import datetime as dt
import os
import statistics

import httpx
from mcp.server.fastmcp import FastMCP

import logging
logging.getLogger("httpx").setLevel(logging.WARNING)

URL = os.environ.get("ZABBIX_URL", "http://web:8080/api_jsonrpc.php")
TOKEN = os.environ.get("ZABBIX_TOKEN", "")
HOST = os.environ.get("ZABBIX_HOST", "fde-server")
KST = dt.timezone(dt.timedelta(hours=9))
SEV = ["미분류", "정보", "경고", "보통", "높음", "심각"]

mcp = FastMCP("zabbix", log_level="WARNING")


def api(method: str, params: dict | list):
    r = httpx.post(URL, json={"jsonrpc": "2.0", "method": method, "params": params, "id": 1},
                   headers={"Authorization": f"Bearer {TOKEN}"}, timeout=20)
    r.raise_for_status()
    j = r.json()
    if "error" in j:
        raise RuntimeError(f"Zabbix API 오류: {j['error'].get('data') or j['error'].get('message')}")
    return j["result"]


def kst(ts) -> str:
    return dt.datetime.fromtimestamp(int(ts), KST).strftime("%m-%d %H:%M:%S")


def ago(minutes: int) -> int:
    return int(dt.datetime.now().timestamp()) - minutes * 60


def hostid() -> str:
    h = api("host.get", {"output": ["hostid"], "filter": {"host": [HOST]}})
    if not h:
        raise RuntimeError(f"Zabbix 에 '{HOST}' 호스트가 없어요")
    return h[0]["hostid"]


def find_item(key: str) -> dict:
    p = {"hostids": hostid(), "output": ["itemid", "name", "key_", "value_type", "units", "lastvalue", "lastclock"]}
    it = api("item.get", {**p, "filter": {"key_": key}}) or api("item.get", {**p, "search": {"key_": key}, "limit": 1})
    if not it:
        raise RuntimeError(f"'{key}' 항목을 못 찾았어요. zabbix_search_items 로 먼저 찾아 보세요")
    return it[0]


@mcp.tool()
def zabbix_problems() -> list[dict]:
    """지금 해결 안 된 문제(장애) 목록. 심각도 높은 순. 서버가 괜찮은지 볼 때 제일 먼저 불러요."""
    ps = api("problem.get", {"output": ["eventid", "name", "severity", "clock", "acknowledged", "opdata"],
                             "sortfield": ["eventid"], "sortorder": "DESC", "limit": 50})
    ps.sort(key=lambda p: -int(p["severity"]))
    return [{"문제": p["name"], "심각도": SEV[int(p["severity"])], "시작": kst(p["clock"]),
             "확인함": p["acknowledged"] == "1", "eventid": p["eventid"]} for p in ps]


@mcp.tool()
def zabbix_events(minutes: int = 60) -> list[dict]:
    """최근 N분 동안 생기거나 풀린 문제 이벤트(시간순). '아까 무슨 일 있었어?' 같은 질문에 써요."""
    ev = api("event.get", {"source": 0, "object": 0, "time_from": ago(minutes),
                           "output": ["eventid", "name", "severity", "clock", "value"],
                           "sortfield": ["clock"], "sortorder": "ASC", "limit": 200})
    return [{"시각": kst(e["clock"]), "상태": "발생" if e["value"] == "1" else "해결",
             "문제": e["name"], "심각도": SEV[int(e["severity"])]} for e in ev]


@mcp.tool()
def zabbix_host_overview() -> dict:
    """서버 한눈에 보기: CPU·메모리·디스크·부하·업타임·에이전트 연결 상태의 최신값."""
    keys = ["system.cpu.util", "system.cpu.load[all,avg1]", "vm.memory.utilization",
            "vm.memory.size[available]", "vfs.fs.dependent.size[/,pused]", "system.swap.size[,pfree]",
            "system.uptime", "agent.ping", "zabbix[host,active_agent,available]"]
    items = api("item.get", {"hostids": hostid(), "filter": {"key_": keys},
                             "output": ["name", "key_", "lastvalue", "units", "lastclock"]})
    out = {}
    for it in items:
        v, u = it["lastvalue"], it["units"]
        if u == "B":
            v, u = f"{int(float(v)) / 2**20:.0f}", "MB"
        elif u == "uptime":
            v, u = f"{int(float(v)) / 86400:.1f}", "일"
        elif u == "%":
            v = f"{float(v):.1f}"
        out[it["name"]] = f"{v}{u}" + ("" if it["lastclock"] != "0" else " (아직 값 없음)")
    return {"호스트": HOST, "최신값": out}


@mcp.tool()
def zabbix_search_items(keyword: str) -> list[dict]:
    """이름이나 키에 keyword 가 들어간 항목과 최신값을 찾아요. 예: 'docker', 'memory', 'web'."""
    p = {"hostids": hostid(), "output": ["name", "key_", "lastvalue", "units", "lastclock"], "limit": 40,
         "searchByAny": True, "webitems": True}
    items = api("item.get", {**p, "search": {"name": keyword, "key_": keyword}})
    return [{"이름": i["name"], "키": i["key_"], "최신값": f"{i['lastvalue'][:200]}{i['units']}",
             "수집": kst(i["lastclock"]) if i["lastclock"] != "0" else "-"} for i in items]


@mcp.tool()
def zabbix_history(key: str, minutes: int = 60) -> dict:
    """항목 하나의 최근 N분 값. 숫자면 최소·최대·평균과 시간별 값, 로그면 최근 줄을 돌려줘요.
    key 예: 'system.cpu.util', 'vm.memory.utilization' (모르면 zabbix_search_items 로 찾기)"""
    it = find_item(key)
    rows = api("history.get", {"history": int(it["value_type"]), "itemids": it["itemid"],
                               "time_from": ago(minutes), "sortfield": "clock", "sortorder": "ASC",
                               "output": "extend", "limit": 2000})
    res = {"항목": it["name"], "키": it["key_"], "단위": it["units"], "개수": len(rows)}
    if it["value_type"] in ("0", "3") and rows:
        vals = [float(r["value"]) for r in rows]
        step = max(1, len(rows) // 20)
        res |= {"최소": min(vals), "최대": max(vals), "평균": round(statistics.mean(vals), 2),
                "값들": [(kst(r["clock"]), round(float(r["value"]), 2)) for r in rows[::step]]}
    else:
        res["값들"] = [(kst(r["clock"]), r["value"][:300]) for r in rows[-40:]]
    return res


@mcp.tool()
def zabbix_logs(which: str = "syslog", minutes: int = 60) -> list:
    """Zabbix 가 모은 로그 줄. which: 'syslog'(시스템 오류·OOM 등) 또는 'auth'(SSH 로그인 실패 등)."""
    path = {"syslog": "/var/log/syslog", "auth": "/var/log/auth.log"}.get(which, which)
    items = api("item.get", {"hostids": hostid(), "search": {"key_": f"log[{path}"},
                             "output": ["itemid", "name", "key_"]})
    if not items:
        return [f"'{which}' 로그 항목이 Zabbix 에 없어요"]
    rows = api("history.get", {"history": 2, "itemids": items[0]["itemid"], "time_from": ago(minutes),
                               "sortfield": "clock", "sortorder": "DESC", "output": "extend", "limit": 60})
    return [f"{kst(r['clock'])}  {r['value'][:300]}" for r in reversed(rows)] or ["해당 시간에 잡힌 줄이 없어요"]


@mcp.tool()
def zabbix_web_check() -> list[dict]:
    """Zabbix 가 1분마다 하는 웹사이트 접속 검사 결과(응답 코드·응답 시간·실패 단계)."""
    items = api("item.get", {"hostids": hostid(), "search": {"key_": "web.test"}, "webitems": True,
                             "output": ["name", "key_", "lastvalue", "units", "lastclock"]})
    return [{"이름": i["name"], "최신값": f"{i['lastvalue']}{i['units']}",
             "수집": kst(i["lastclock"]) if i["lastclock"] != "0" else "-"} for i in items]


if __name__ == "__main__":
    mcp.run()
