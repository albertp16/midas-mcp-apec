"""Analyse the model open in MIDAS without hanging on a dialog: posts /doc/ANAL in a thread and watches the GenNX process
for a dialog window (class #32770). Prints DIALOG <title> and exits 3 when one opens (answer it, then run 'anal.py wait'),
else the analysis message; 'save' as a second argument saves afterwards.  Usage: py rework/anal.py [wait] [save]"""
import sys, threading, time, ctypes, json
from ctypes import wintypes
from midas import api
u=ctypes.windll.user32
def dialogs():
    out=[]
    def cb(h,l):
        if not u.IsWindowVisible(h): return True
        c=ctypes.create_unicode_buffer(100); u.GetClassNameW(h,c,100)
        if c.value!="#32770": return True
        pid=wintypes.DWORD(); u.GetWindowThreadProcessId(h,ctypes.byref(pid))
        t=ctypes.create_unicode_buffer(300); u.GetWindowTextW(h,t,300)
        n=ctypes.create_unicode_buffer(300); hp=ctypes.windll.kernel32.OpenProcess(0x1000,False,pid.value)
        if hp:
            sz=wintypes.DWORD(300); ctypes.windll.kernel32.QueryFullProcessImageNameW(hp,0,n,ctypes.byref(sz)); ctypes.windll.kernel32.CloseHandle(hp)
        if n.value.lower().endswith("gennx.exe"): out.append(t.value)
        return True
    u.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool,wintypes.HWND,wintypes.LPARAM)(cb),0); return out
def alive(to=20):
    s,d=api("GET","/db/UNIT",timeout=to); return s==200
res={}
if "wait" not in sys.argv:
    def run(): res["r"]=api("POST","/doc/ANAL",{},timeout=3000)
    th=threading.Thread(target=run,daemon=True); th.start()
t0=time.time()
while True:
    time.sleep(3); d=[x for x in dialogs() if x.strip() and x not in ("Stop Steel Checking",)]      # an untitled dialog is the solver's own progress window
    if d:
        time.sleep(6)
        if [x for x in dialogs() if x in d] and "r" not in res: print("DIALOG",d,round(time.time()-t0),"s"); sys.exit(3)
    if "wait" in sys.argv:
        if alive(): break
    elif "r" in res: break
    if time.time()-t0>2400: print("TIMEOUT"); sys.exit(4)
print("ANAL",json.dumps(res.get("r","(waited)"))[:200],round(time.time()-t0),"s")
if "save" in sys.argv: print("SAVE",api("POST","/doc/SAVE",{},timeout=600)[1])
