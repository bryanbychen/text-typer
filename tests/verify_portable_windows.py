"""Verify the frozen EXE on a desktop that is never made active."""
import ctypes as c, ctypes.wintypes as w, os, pathlib, sys, time, uuid, tempfile, hashlib
exe=pathlib.Path(sys.argv[1]).resolve(strict=True)
isolated=tempfile.TemporaryDirectory(prefix="text-typer-frozen-check-")
root=pathlib.Path(isolated.name)
temp=root/'Temp'; temp.mkdir(parents=True)
local=root/'LocalAppData'; local.mkdir()
env=dict(os.environ)
env.update(TMP=str(temp),TEMP=str(temp),LOCALAPPDATA=str(local),PATH=str(pathlib.Path(env['SYSTEMROOT'])/'System32'),PYTHONHOME=str(root/'absent'),PYTHONPATH=str(root/'absent'))
u=c.WinDLL('user32',use_last_error=True)
u.CreateDesktopW.argtypes=[w.LPCWSTR,w.LPCWSTR,w.LPVOID,w.DWORD,w.DWORD,w.LPVOID]
u.CreateDesktopW.restype=w.HANDLE
u.CloseDesktop.argtypes=[w.HANDLE]
u.GetWindowTextW.argtypes=[w.HWND,w.LPWSTR,c.c_int]
u.IsWindowVisible.argtypes=[w.HWND]
u.PostMessageW.argtypes=[w.HWND,w.UINT,w.WPARAM,w.LPARAM]
u.GetWindowThreadProcessId.argtypes=[w.HWND,c.POINTER(w.DWORD)]
callback=c.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
u.EnumDesktopWindows.argtypes=[w.HANDLE,callback,w.LPARAM]
name='TextTyperQA_'+uuid.uuid4().hex
desktop=u.CreateDesktopW(name,None,None,0,0x1ff,None)
if not desktop: raise c.WinError(c.get_last_error())
try:
    class Startup(c.Structure):
        _fields_=[('cb',w.DWORD),('reserved',w.LPWSTR),('desktop',w.LPWSTR),('title',w.LPWSTR)]+[(n,w.DWORD) for n in ('x','y','sx','sy','cx','cy','fill','flags')]+[('show',w.WORD),('extra',w.WORD),('ptr',w.LPVOID)]+[(n,w.HANDLE) for n in ('stdin','stdout','stderr')]
    class Proc(c.Structure):
        _fields_=[('process',w.HANDLE),('thread',w.HANDLE),('pid',w.DWORD),('tid',w.DWORD)]
    k=c.WinDLL('kernel32',use_last_error=True)
    k.CreateProcessW.argtypes=[w.LPCWSTR,w.LPWSTR,w.LPVOID,w.LPVOID,w.BOOL,w.DWORD,w.LPVOID,w.LPCWSTR,c.POINTER(Startup),c.POINTER(Proc)]
    k.WaitForSingleObject.argtypes=[w.HANDLE,w.DWORD]
    k.GetExitCodeProcess.argtypes=[w.HANDLE,c.POINTER(w.DWORD)]
    k.TerminateProcess.argtypes=[w.HANDLE,w.UINT]
    k.CloseHandle.argtypes=[w.HANDLE]
    si=Startup(); si.cb=c.sizeof(si); si.desktop=name
    p=Proc()
    block=c.create_unicode_buffer('\0'.join(f'{a}={b}' for a,b in sorted(env.items()))+'\0\0')
    if not k.CreateProcessW(str(exe),c.create_unicode_buffer(f'"{exe}"'+(' --self-test' if len(sys.argv)==3 and sys.argv[2]=='--self-test' else '')),None,None,False,0x400,block,str(exe.parent),c.byref(si),c.byref(p)):
        raise c.WinError(c.get_last_error())
    try:
        if len(sys.argv)==3 and sys.argv[2]=='--self-test':
            assert k.WaitForSingleObject(p.process,30000)==0,'Self-test timed out'
            code=w.DWORD(); assert k.GetExitCodeProcess(p.process,c.byref(code)) and code.value==0,f'Self-test exited with {code.value}'
            print('PASS: frozen EXE self-test exited zero on private desktop; SHA256',hashlib.file_digest(exe.open('rb'),'sha256').hexdigest())
            sys.exit(0)
        found=[]
        @callback
        def visit(hwnd,_):
            title=c.create_unicode_buffer(200)
            u.GetWindowTextW(hwnd,title,len(title))
            if title.value=='Text Typer' and u.IsWindowVisible(hwnd):
                pid=w.DWORD()
                u.GetWindowThreadProcessId(hwnd,c.byref(pid))
                found.append((hwnd,pid.value))
            return True
        try:
            for _ in range(150):
                if k.WaitForSingleObject(p.process,0)==0: break
                u.EnumDesktopWindows(desktop,visit,0)
                if found: break
                time.sleep(.1)
            assert len(found)==1,'No unique English window on the private desktop'
            staging=[d for d in temp.glob('_MEI*') if (d/'python314.dll').is_file() and (d/'_tkinter.pyd').is_file()]
            assert len(staging)==1,'Missing unique bundled Python/Tk extraction'
            hwnd,pid=found[0]
            assert u.PostMessageW(hwnd,0x0010,0,0),'WM_CLOSE failed'
            assert k.WaitForSingleObject(p.process,12000)==0,'Launcher did not close'
            code=w.DWORD(); assert k.GetExitCodeProcess(p.process,c.byref(code)) and code.value==0,'Non-zero normal exit'
            assert not (local/'TextTyper'/'settings.json').exists(),'Plain launch saved settings'
            print('PASS: ordinary English private HWND, bundled Python and Tk staged under isolated Temp, exact EXE SHA256',hashlib.file_digest(exe.open('rb'),'sha256').hexdigest())
        finally:
            pass
    finally:
        if k.WaitForSingleObject(p.process,0)!=0: k.TerminateProcess(p.process,2)
        k.CloseHandle(p.thread); k.CloseHandle(p.process)
finally:
    u.CloseDesktop(desktop)

