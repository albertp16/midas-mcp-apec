"""MIDAS steel code check with a watch on the Gen NX windows: runs midas_scc.py <tag> and, every 5 s, lists any dialog of a
GenNX process; gives up after <limit> s (default 240) and says what is on screen. Usage: py rework/scc_watch.py <tag> [limit]"""
import sys, subprocess, time, os, ctypes
from ctypes import wintypes
u=ctypes.windll.user32; k32=ctypes.windll.kernel32
def wins():
    out=[]
    def cb(h,l):
        if not u.IsWindowVisible(h): return True
        pid=wintypes.DWORD(); u.GetWindowThreadProcessId(h,ctypes.byref(pid)); n=ctypes.create_unicode_buffer(300); hp=k32.OpenProcess(0x1000,False,pid.value)
        if hp:
            sz=wintypes.DWORD(300); k32.QueryFullProcessImageNameW(hp,0,n,ctypes.byref(sz)); k32.CloseHandle(hp)
        if not n.value.lower().endswith("gennx.exe"): return True
        c=ctypes.create_unicode_buffer(100); u.GetClassNameW(h,c,100); t=ctypes.create_unicode_buffer(300); u.GetWindowTextW(h,t,300)
        if "MIDAS GEN NX 2026" not in t.value: out.append((pid.value,c.value,t.value))
        return True
    u.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool,wintypes.HWND,wintypes.LPARAM)(cb),0); return out
tag=sys.argv[1]; lim=float(sys.argv[2]) if len(sys.argv)>2 else 240
p=subprocess.Popen([sys.executable,os.path.join(os.path.dirname(os.path.abspath(__file__)),"midas_scc.py"),tag],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
t0=time.time(); seen=set()
while p.poll() is None:
    time.sleep(5); w=wins()
    for x in w:
        if x not in seen: seen.add(x); print(f"   [{round(time.time()-t0)} s] window:",x,flush=True)
    if time.time()-t0>lim: print("GAVE UP after",lim,"s; windows now:",w); p.kill(); sys.exit(3)
print(p.stdout.read())
