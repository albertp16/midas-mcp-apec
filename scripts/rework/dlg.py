"""Dialogs of the running Gen NX, through Win32 only (no accessibility read): lists every visible dialog (class #32770) with its
controls; 'click "<dialog title>" "<button text>"' posts BM_CLICK to that button.  Usage: py rework/dlg.py [click <title> <button>]"""
import sys, ctypes
from ctypes import wintypes
u=ctypes.windll.user32; k=ctypes.windll.kernel32; ps=ctypes.windll.psapi
EnumProc=ctypes.WINFUNCTYPE(ctypes.c_bool,wintypes.HWND,wintypes.LPARAM)
def text(h):
    n=u.SendMessageTimeoutW; buf=ctypes.create_unicode_buffer(512); res=ctypes.c_size_t()
    n(h,0x000D,512,buf,0x0002,500,ctypes.byref(res)); return buf.value
def cls(h):
    c=ctypes.create_unicode_buffer(100); u.GetClassNameW(h,c,100); return c.value
def image(h):
    pid=wintypes.DWORD(); u.GetWindowThreadProcessId(h,ctypes.byref(pid)); hp=k.OpenProcess(0x1000,False,pid.value)
    if not hp: return ""
    b=ctypes.create_unicode_buffer(520); n=wintypes.DWORD(520); k.QueryFullProcessImageNameW(hp,0,b,ctypes.byref(n)); k.CloseHandle(hp); return b.value
def dialogs():
    out=[]
    def cb(h,l):
        if u.IsWindowVisible(h) and cls(h)=="#32770" and image(h).lower().endswith("gennx.exe"): out.append(h)
        return True
    u.EnumWindows(EnumProc(cb),0); return out
def children(h):
    out=[]
    def cb(c,l):
        out.append(c); return True
    u.EnumChildWindows(h,EnumProc(cb),0); return out
if __name__=="__main__":
    ds=dialogs()
    if len(sys.argv)>=4 and sys.argv[1]=="click":
        for d in ds:
            if text(d)==sys.argv[2]:
                for c in children(d):
                    if cls(c)=="Button" and text(c).replace("&","")==sys.argv[3] and u.IsWindowVisible(c) and u.IsWindowEnabled(c):
                        u.PostMessageW(c,0x00F5,0,0); print("clicked",repr(sys.argv[3]),"in",repr(sys.argv[2])); sys.exit(0)
        print("not found:",sys.argv[2:],"| dialogs:",[text(d) for d in ds]); sys.exit(2)
    for d in ds:
        print("DIALOG",repr(text(d)),"enabled",bool(u.IsWindowEnabled(d)))
        for c in children(d):
            t=text(c)
            if u.IsWindowVisible(c) and (t or cls(c) not in ("Static",)): print("    ",cls(c)[:28].ljust(28),"id",u.GetDlgCtrlID(c),"en",int(bool(u.IsWindowEnabled(c))),repr(t[:110]))
    if not ds: print("no dialog")
