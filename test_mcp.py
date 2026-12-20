"""Check the MCP server defined in .mcp.json: start it, list its tools, ping MIDAS.
Run:  py test_mcp.py
"""
import json, os, queue, subprocess, sys, threading, urllib.request, urllib.error
from pathlib import Path

cfg = json.loads((Path(__file__).parent / ".mcp.json").read_text())["mcpServers"]
name, srv = next(iter(cfg.items()))
env = {**os.environ, **srv.get("env", {})}

print(f"[1] Starting server '{name}' ...")
p = subprocess.Popen([srv["command"], *srv.get("args", [])], env=env,
                     stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                     stderr=subprocess.PIPE, text=True, encoding="utf-8", bufsize=1)
q = queue.Queue()
threading.Thread(target=lambda: [q.put(l) for l in p.stdout], daemon=True).start()
err = []
threading.Thread(target=lambda: [err.append(l) for l in p.stderr], daemon=True).start()

def send(msg):
    p.stdin.write(json.dumps(msg) + "\n"); p.stdin.flush()

def wait(msg_id, timeout=30):
    while True:
        try:
            line = q.get(timeout=timeout)
        except queue.Empty:
            return None
        try:
            m = json.loads(line)
        except ValueError:
            continue
        if m.get("id") == msg_id:
            return m

ok = False
try:
    send({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
        "protocolVersion": "2024-11-05", "capabilities": {},
        "clientInfo": {"name": "apec-test", "version": "0"}}})
    r = wait(1)
    if not r or "result" not in r:
        print("    FAIL: no initialize response.", r or "")
    else:
        info = r["result"].get("serverInfo", {})
        print(f"    OK: {info.get('name')} {info.get('version', '')}")
        send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        send({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        r = wait(2)
        tools = (r or {}).get("result", {}).get("tools", [])
        print(f"[2] Tools exposed: {len(tools)}")
        for t in tools:
            print("    -", t["name"])
        ok = bool(tools)
finally:
    p.kill()
    if not ok and err:
        print("    Server stderr (last lines):")
        print("    " + "    ".join(err[-15:]))

base, key = srv["env"].get("MIDAS_BASE_URL", "").rstrip("/"), srv["env"].get("MIDAS_MAPI_KEY", "")
print("[3] MIDAS API (GET /db/UNIT) ...")
try:
    req = urllib.request.Request(base + "/db/UNIT", headers={"MAPI-Key": key, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        print(f"    OK: HTTP {resp.status}  {resp.read()[:200].decode('utf-8', 'replace')}")
except urllib.error.HTTPError as e:
    print(f"    FAIL: HTTP {e.code}  {e.read()[:300].decode('utf-8', 'replace')}")
except Exception as e:
    print(f"    FAIL: {type(e).__name__}: {e}")

print("\nRESULT:", "server starts and lists tools" if ok else "server did NOT start correctly")
