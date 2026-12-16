"""데모 가게 API — 발표용으로 일부러 망가뜨려도 되는 작은 앱 (파이썬 기본 라이브러리만 씀)

  GET /           메뉴 화면
  GET /api/menu   메뉴와 가격 (JSON)
  GET /health     살아 있는지
"""
import json
import logging
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from menu import COUPON, MENU

logging.basicConfig(stream=sys.stdout, level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("demo-shop")


def menu_with_price() -> list[dict]:
    # 쿠폰 할인 적용 (할인가, 원래 가격 같이 보여 주기)
    rate = COUPON["rate"]
    return [{"name": m["name"], "price": int(m["price"] * (1 - rate)), "was": m["price"]} for m in MENU]


PAGE = """<!doctype html><meta charset=utf-8><title>데모 가게</title>
<style>body{font-family:sans-serif;max-width:420px;margin:40px auto;background:#fff8e4}li{padding:8px 0}</style>
<h1>☕ 데모 가게</h1><ul id=m>불러오는 중…</ul>
<script>fetch('/api/menu').then(r=>{if(!r.ok)throw r.status;return r.json()})
.then(d=>m.innerHTML=d.map(x=>`<li>${x.name} — <b>${x.price.toLocaleString()}원</b>${x.was?` <s>${x.was}</s>`:''}</li>`).join(''))
.catch(e=>m.innerHTML='<li style=color:red>메뉴를 못 불러왔어요 (오류 '+e+')</li>')</script>"""

ROUTES = {"/api/menu": menu_with_price, "/health": lambda: {"ok": True}}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            return self._send(200, PAGE, "text/html; charset=utf-8")
        fn = ROUTES.get(self.path)
        if not fn:
            return self._send(404, {"error": "not found"})
        try:
            self._send(200, fn())
        except Exception:
            log.exception("요청 처리 실패: %s", self.path)
            self._send(500, {"error": "internal server error"})

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body.encode() if isinstance(body, str) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt, *args):
        log.info("%s %s", self.client_address[0], fmt % args)


if __name__ == "__main__":
    log.info("데모 가게 시작 :8080")
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
