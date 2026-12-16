"""04 · 장애 진단용 로그 MCP 서버 — Zabbix 에 없는 로그도 에이전트가 볼 수 있게 해요.

Zabbix 는 '숫자와 경보'에 강하고, 원인은 보통 로그에 있어요. 그래서 이것들을 따로 열어 줘요.
  - 도커 컨테이너 목록·상태·재시작 횟수, 컨테이너 로그 (teamplay-agent, agora-agent, zabbix 등)
  - 시스템 로그(syslog), 인증 로그(auth.log)
  - 배포 기록 (서버에 받은 git 커밋 + 컨테이너가 다시 뜬 시각)

안전장치
  - 서버 폴더는 전부 읽기 전용(:ro)으로 붙였어요. 쓰기·재시작 도구는 없어요.
  - 키·토큰·비밀번호처럼 보이는 값은 *** 로 가려서 돌려줘요.
  - 한 번에 돌려주는 줄 수를 제한해요(에이전트 컨텍스트 보호).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
from pathlib import Path

from mcp.server.fastmcp import FastMCP

LOG = Path(os.environ.get("HOST_LOG", "/host/log"))
CONT = Path(os.environ.get("HOST_CONTAINERS", "/host/containers"))
REPOS = Path(os.environ.get("HOST_REPOS", "/host/repos"))
KST = dt.timezone(dt.timedelta(hours=9))
TAIL_BYTES = 3 * 2**20

MASK = re.compile(r"(?i)((?:api[_-]?key|token|secret|passw(?:or)?d|authorization)[\"']?\s*[=:]\s*[\"']?(?:bearer\s+)?|bearer\s+)[^\s\"',]+")

mcp = FastMCP("logs", log_level="WARNING")


def mask(s: str) -> str:
    return MASK.sub(lambda m: m.group(1) + "***", s)


def tail_lines(p: Path) -> list[str]:
    with p.open("rb") as f:
        f.seek(0, 2)
        size = f.tell()
        f.seek(max(0, size - TAIL_BYTES))
        data = f.read().decode("utf-8", "replace")
    lines = data.splitlines()
    return lines[1:] if size > TAIL_BYTES else lines


def since(minutes: int) -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=minutes)


def kst(t: dt.datetime) -> str:
    return t.astimezone(KST).strftime("%m-%d %H:%M:%S")


def parse_iso(s: str) -> dt.datetime | None:
    try:  # 도커는 나노초(9자리)라 6자리로 잘라요
        s = re.sub(r"(\.\d{6})\d+", r"\1", s.replace("Z", "+00:00"))
        return dt.datetime.fromisoformat(s)
    except ValueError:
        return None


def containers() -> list[dict]:
    out = []
    for d in CONT.iterdir():
        try:
            c = json.loads((d / "config.v2.json").read_text())
        except (OSError, ValueError):
            continue
        st = c.get("State", {})
        out.append({"name": c["Name"].lstrip("/"), "image": c["Config"]["Image"],
                    "running": st.get("Running", False), "restarting": st.get("Restarting", False),
                    "started": parse_iso(st.get("StartedAt", "")), "finished": parse_iso(st.get("FinishedAt", "")),
                    "exit": st.get("ExitCode"), "restarts": c.get("RestartCount", 0),
                    "oom": st.get("OOMKilled", False), "log": d / f"{d.name}-json.log"})
    return sorted(out, key=lambda c: c["name"])


@mcp.tool()
def list_containers() -> list[dict]:
    """서버의 도커 컨테이너 목록: 실행 여부, 시작 시각, 재시작 횟수, 종료 코드, OOM 여부."""
    return [{"이름": c["name"], "이미지": c["image"],
             "상태": "실행 중" if c["running"] else ("재시작 반복 중" if c["restarting"] else f"멈춤(종료코드 {c['exit']})"),
             "시작": kst(c["started"]) if c["started"] else "-", "재시작횟수": c["restarts"],
             "메모리부족종료": c["oom"]} for c in containers()]


@mcp.tool()
def container_logs(name: str, minutes: int = 30, grep: str = "", limit: int = 80) -> list[str]:
    """컨테이너 로그의 최근 N분. grep 에 정규식을 주면 그 줄만(대소문자 무시). 예: grep='error|exception|500'"""
    cs = [c for c in containers() if name in c["name"]]
    if not cs:
        return [f"'{name}' 컨테이너가 없어요. list_containers 로 이름을 확인하세요"]
    c, t0 = cs[0], since(minutes)
    pat = re.compile(grep, re.I) if grep else None
    out = []
    for line in tail_lines(c["log"]):
        try:
            j = json.loads(line)
        except ValueError:
            continue
        t = parse_iso(j.get("time", ""))
        msg = j.get("log", "").rstrip()
        if t and t >= t0 and (not pat or pat.search(msg)):
            out.append(f"{kst(t)} [{j.get('stream', '')}] {mask(msg)[:400]}")
    return out[-limit:] or [f"{c['name']}: 최근 {minutes}분 동안 해당 줄이 없어요"]


def _syslog_like(fname: str, minutes: int, grep: str, limit: int) -> list[str]:
    p = LOG / fname
    if not p.exists():
        return [f"{fname} 이 없어요"]
    t0, pat, out = since(minutes), re.compile(grep, re.I) if grep else None, []
    for line in tail_lines(p):
        t = parse_iso(line.split(" ", 1)[0])
        if t and t >= t0 and (not pat or pat.search(line)):
            out.append(f"{kst(t)} {mask(line.split(' ', 1)[1])[:400]}")
    return out[-limit:] or [f"{fname}: 최근 {minutes}분 동안 해당 줄이 없어요"]


@mcp.tool()
def syslog(minutes: int = 30, grep: str = "error|fail|oom|killed|panic|segfault", limit: int = 80) -> list[str]:
    """시스템 로그(/var/log/syslog) 최근 N분. 기본은 오류·OOM 같은 줄만 골라요. 전부 보려면 grep=''."""
    return _syslog_like("syslog", minutes, grep, limit)


@mcp.tool()
def auth_log(minutes: int = 60, grep: str = "failed|invalid|accepted|sudo", limit: int = 60) -> list[str]:
    """인증 로그(/var/log/auth.log): SSH 로그인 성공·실패, sudo 사용. 침입 시도·접속 문제 볼 때."""
    return _syslog_like("auth.log", minutes, grep, limit)


@mcp.tool()
def deploy_history(repo: str = "teamplay-agent", n: int = 8) -> dict:
    """배포 기록: 서버에 받은 최근 git 커밋과, 그 앱 컨테이너가 마지막으로 다시 뜬 시각.
    repo: 'teamplay-agent', 'agora-agent', 'demo-app'. 장애가 배포 직후 시작됐는지 볼 때 꼭 같이 봐요."""
    d = REPOS / repo
    if not d.exists():
        return {"오류": f"repo 는 {[p.name for p in REPOS.iterdir()]} 중 하나예요"}
    log = subprocess.run(["git", "-C", str(d), "log", f"-{n}", "--format=%h|%cI|%an|%s"],
                         capture_output=True, text=True, timeout=10).stdout.strip().splitlines()
    commits = []
    for ln in log:
        h, t, a, s = ln.split("|", 3)
        commits.append({"커밋": h, "시각": kst(dt.datetime.fromisoformat(t)), "작성자": a, "메시지": s})
    cs = [c for c in containers() if c["name"] == repo or c["name"].startswith(repo)]
    return {"repo": repo, "서버에 있는 커밋": commits,
            "컨테이너": [{"이름": c["name"], "마지막 시작": kst(c["started"]) if c["started"] else "-",
                       "실행 중": c["running"]} for c in cs]}


if __name__ == "__main__":
    mcp.run()
