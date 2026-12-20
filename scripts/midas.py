"""Shared MIDAS MAPI helper (reads key from .mcp.json)."""
import json, urllib.request, urllib.error
from pathlib import Path
_cfg=json.loads(Path(r"C:\Users\alber\Desktop\midas-mcp-apec\.mcp.json").read_text())
_env=_cfg["mcpServers"]["apec-mcp-verify"]["env"]
BASE=_env["MIDAS_BASE_URL"].rstrip("/"); KEY=_env["MIDAS_MAPI_KEY"]
def api(method,path,body=None,timeout=90):
    data=json.dumps(body).encode() if body is not None else None
    r=urllib.request.Request(BASE+path,data=data,method=method,
        headers={"MAPI-Key":KEY,"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(r,timeout=timeout) as resp:
            txt=resp.read().decode("utf-8","replace")
            try: return resp.status, json.loads(txt)
            except ValueError: return resp.status, txt
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8","replace")
    except Exception as e:
        return None, f"{type(e).__name__}: {e}"
def count(coll):
    s,d=api("GET","/db/"+coll)
    if isinstance(d,dict) and coll in d and isinstance(d[coll],dict): return len(d[coll])
    return 0
