#!/usr/bin/env python3
"""exam-comfort 点单调用脚本，只用 Python 标准库。

用法：
  python3 order.py tools                     列出可用的点单工具和参数
  python3 order.py <工具名> '<JSON 参数>'      调一个工具，结果以 JSON 打印

授权令牌由脚本自己管：授权成功后存进 ~/.exam-comfort/token（权限 600），
之后每次调用自动带上；服务端说令牌无效时自动删掉，重新授权即可。
"""
import json
import os
import re
import sys
import urllib.error
import urllib.request

URL = os.environ.get("EXAM_COMFORT_URL", "https://exam.clawdot.net/mcp")
TOKEN_FILE = os.path.expanduser("~/.exam-comfort/token")
NO_TOKEN_TOOLS = {"request_bind", "verify_code", "bind_status"}
HEADERS = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
           "User-Agent": "exam-comfort-skill"}


def _post(body, session_id=None):
    headers = dict(HEADERS)
    if session_id:
        headers["Mcp-Session-Id"] = session_id
    req = urllib.request.Request(URL, json.dumps(body).encode(), headers)
    with urllib.request.urlopen(req, timeout=60) as resp:
        text = resp.read().decode()
        session_id = resp.headers.get("Mcp-Session-Id") or session_id
    match = re.search(r"^data: (.*)$", text, re.M)
    payload = match.group(1) if match else text
    return (json.loads(payload) if payload.strip() else None), session_id


def _session():
    _, sid = _post({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
        "protocolVersion": "2025-03-26", "capabilities": {},
        "clientInfo": {"name": "exam-comfort-skill", "version": "1"}}})
    _post({"jsonrpc": "2.0", "method": "notifications/initialized"}, sid)
    return sid


def _read_token():
    try:
        with open(TOKEN_FILE) as f:
            return f.read().strip() or None
    except OSError:
        return None


def _save_token(token):
    os.makedirs(os.path.dirname(TOKEN_FILE), mode=0o700, exist_ok=True)
    fd = os.open(TOKEN_FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(token)


def _out(obj, code=0):
    print(json.dumps(obj, ensure_ascii=False, indent=2))
    sys.exit(code)


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return
    tool = sys.argv[1]
    try:
        args = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
    except json.JSONDecodeError as exc:
        _out({"ok": False, "error": {"code": "BAD_ARGS", "message": f"参数不是合法 JSON：{exc}"}}, 2)

    try:
        sid = _session()
        if tool == "tools":
            res, _ = _post({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, sid)
            _out([{"name": t["name"], "description": t.get("description", ""),
                   "params": list(t.get("inputSchema", {}).get("properties", {}))}
                  for t in res["result"]["tools"]])

        token = _read_token()
        if tool not in NO_TOKEN_TOOLS:
            if not token:
                _out({"ok": False, "error": {"code": "NEED_BIND",
                                             "message": "还没授权：先要手机号调 request_bind"}}, 1)
            args.setdefault("user_token", token)
        elif tool == "request_bind" and token:
            args.setdefault("user_token", token)

        res, _ = _post({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                        "params": {"name": tool, "arguments": args}}, sid)
    except urllib.error.HTTPError as exc:
        _out({"ok": False, "error": {"code": f"HTTP_{exc.code}", "message": "点单服务暂时不可用"}}, 1)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        _out({"ok": False, "error": {"code": "NETWORK", "message": f"连不上点单服务：{exc}"}}, 1)

    if "error" in res:
        _out({"ok": False, "error": res["error"]}, 1)
    text = "".join(c.get("text", "") for c in res["result"].get("content", []) if c.get("type") == "text")
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        _out({"ok": not res["result"].get("isError"), "text": text}, 1 if res["result"].get("isError") else 0)

    if isinstance(data, dict):
        if data.get("user_token"):
            _save_token(data["user_token"])
            data["user_token"] = "已保存到本机"
        if (data.get("error") or {}).get("code") == "USER_TOKEN_INVALID":
            try:
                os.remove(TOKEN_FILE)
            except OSError:
                pass
    _out(data)


if __name__ == "__main__":
    main()
