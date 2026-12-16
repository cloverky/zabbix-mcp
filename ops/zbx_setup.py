"""01 · Zabbix 수집 설정을 API 로 한 번에 해요. (여러 번 돌려도 같은 결과)

  docker compose exec ops python zbx_setup.py

만드는 것
  - 호스트 fde-server (서버에 깐 zabbix-agent2)
      템플릿: Linux by Zabbix agent active (CPU·메모리·디스크·네트워크)
              Docker by Zabbix agent 2      (컨테이너 상태·재시작·자원)
  - 로그 수집: /var/log/syslog (오류·OOM), /var/log/auth.log (SSH 로그인 실패)
  - 트리거: OOM 발생, SSH 로그인 실패 급증, 웹사이트 접속 실패, 응답 느림
  - 웹 검사: 1분마다 hisoyeon04.cloud, 똑똑 랜딩, 똑똑 API 접속 / 30초마다 데모 가게(발표용)
"""
from zabbix_mcp import HOST, api

LINUX, DOCKER = "Linux by Zabbix agent active", "Docker by Zabbix agent 2"
SYSLOG_KEY = 'log[/var/log/syslog,"(?i)(error|fail|oom|killed process|panic|segfault)",,,skip]'
AUTH_KEY = 'log[/var/log/auth.log,"(?i)(failed password|invalid user|authentication failure)",,,skip]'
WEB = "teamplay-site"
DEMO = "demo-shop"


def tid(name: str) -> str:
    t = api("template.get", {"output": ["templateid"], "filter": {"host": [name]}})
    if not t:
        raise SystemExit(f"템플릿 '{name}' 이 없어요")
    return t[0]["templateid"]


def main() -> None:
    gid = api("hostgroup.get", {"output": ["groupid"], "filter": {"name": ["Linux servers"]}})[0]["groupid"]
    templates = [{"templateid": tid(LINUX)}, {"templateid": tid(DOCKER)}]
    iface = {"type": 1, "main": 1, "useip": 0, "ip": "", "dns": "host.docker.internal", "port": "10050"}

    h = api("host.get", {"output": ["hostid"], "filter": {"host": [HOST]}})
    if h:
        hid = h[0]["hostid"]
        api("host.update", {"hostid": hid, "templates": templates})
        print(f"호스트 {HOST} 있음 → 템플릿만 맞춤")
    else:
        hid = api("host.create", {"host": HOST, "name": f"{HOST} (Tencent)", "groups": [{"groupid": gid}],
                                  "interfaces": [iface], "templates": templates})["hostids"][0]
        print(f"호스트 {HOST} 만듦")

    # 기본 'Zabbix server' 호스트는 컨테이너 안 127.0.0.1 에이전트를 찾다가 '연결 안 됨' 경보를 내요.
    # Zabbix 자체 상태 템플릿만 남기고 Linux 템플릿은 떼요(서버 본체는 fde-server 가 봐요).
    zs = api("host.get", {"output": ["hostid"], "filter": {"host": ["Zabbix server"]},
                          "selectParentTemplates": ["templateid", "host"]})
    if zs and any(t["host"] == "Linux by Zabbix agent" for t in zs[0]["parentTemplates"]):
        api("host.update", {"hostid": zs[0]["hostid"], "templates_clear": [{"templateid": tid("Linux by Zabbix agent")}]})
        print("Zabbix server 호스트: Linux 템플릿 뗌")

    for name, key in [("시스템 로그: 오류·OOM", SYSLOG_KEY), ("인증 로그: SSH 로그인 실패", AUTH_KEY)]:
        if not api("item.get", {"hostids": hid, "filter": {"key_": key}, "output": ["itemid"]}):
            api("item.create", {"hostid": hid, "name": name, "key_": key, "type": 7, "value_type": 2,
                                "delay": "30s", "history": "7d", "tags": [{"tag": "component", "value": "log"}]})
            print(f"로그 항목 만듦: {name}")

    if not api("httptest.get", {"hostids": hid, "filter": {"name": [WEB]}, "output": ["httptestid"]}):
        steps = [("main-site", "https://hisoyeon04.cloud/"), ("landing", "https://teamplay.hisoyeon04.cloud/"),
                 ("api-state", "https://teamplay.hisoyeon04.cloud/api/state")]
        api("httptest.create", {"hostid": hid, "name": WEB, "delay": "1m", "retries": 2,
                                "steps": [{"no": i + 1, "name": n, "url": u, "status_codes": "200", "timeout": "15s"}
                                          for i, (n, u) in enumerate(steps)]})
        print("웹 검사 만듦")

    # 발표 데모용 '데모 가게' (Zabbix 와 같은 도커 네트워크라 http://demo-app:8080 으로 검사)
    if not api("httptest.get", {"hostids": hid, "filter": {"name": [DEMO]}, "output": ["httptestid"]}):
        api("httptest.create", {"hostid": hid, "name": DEMO, "delay": "30s", "retries": 1,
                                "steps": [{"no": 1, "name": "health", "url": "http://demo-app:8080/health",
                                           "status_codes": "200", "timeout": "10s"},
                                          {"no": 2, "name": "api-menu", "url": "http://demo-app:8080/api/menu",
                                           "status_codes": "200", "timeout": "10s"}]})
        print("웹 검사 만듦: 데모 가게")

    triggers = [
        ("메모리 부족으로 프로세스가 강제 종료됨 (OOM)", 4,
         f'find(/{HOST}/{SYSLOG_KEY},5m,"iregexp","out of memory|oom-kill|killed process")=1'),
        ("SSH 로그인 실패 급증 (10분에 30번 넘게)", 2, f"count(/{HOST}/{AUTH_KEY},10m)>30"),
        ("웹사이트 접속 실패 (실패 단계 {ITEM.LASTVALUE})", 4, f"last(/{HOST}/web.test.fail[{WEB}])<>0"),
        ("데모 가게 API 오류 (실패 단계 {ITEM.LASTVALUE})", 4, f"last(/{HOST}/web.test.fail[{DEMO}])<>0"),
        ("똑똑 랜딩 응답 느림 (5분 평균 3초 넘음)", 2, f"avg(/{HOST}/web.test.time[{WEB},landing,resp],5m)>3"),
    ]
    for desc, sev, expr in triggers:
        if not api("trigger.get", {"hostids": hid, "filter": {"description": [desc]}, "output": ["triggerid"]}):
            api("trigger.create", {"description": desc, "expression": expr, "priority": sev,
                                   "manual_close": 1, "tags": [{"tag": "made-by", "value": "zbx_setup"}]})
            print(f"트리거 만듦: {desc}")
    print("끝 ✓  (에이전트 값이 들어오기까지 1~2분 걸려요)")


if __name__ == "__main__":
    main()
