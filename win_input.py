"""Normal Windows keyboard API. No hooks, clipboard access or privileges."""
from __future__ import annotations

import ctypes as C
import os
from ctypes import wintypes as W

PTR_INT = C.c_uint64 if C.sizeof(C.c_void_p) == 8 else C.c_uint32


class KEYBDINPUT(C.Structure):
    _fields_ = (("wVk", W.WORD), ("wScan", W.WORD), ("dwFlags", W.DWORD),
                ("time", W.DWORD), ("dwExtraInfo", PTR_INT))


class MOUSEINPUT(C.Structure):
    _fields_ = (("dx", W.LONG), ("dy", W.LONG), ("mouseData", W.DWORD),
                ("dwFlags", W.DWORD), ("time", W.DWORD), ("dwExtraInfo", PTR_INT))


class HARDWAREINPUT(C.Structure):
    _fields_ = (("uMsg", W.DWORD), ("wParamL", W.WORD), ("wParamH", W.WORD))


class INPUTUNION(C.Union):
    _fields_ = (("ki", KEYBDINPUT), ("mi", MOUSEINPUT), ("hi", HARDWAREINPUT))


class INPUT(C.Structure):
    _anonymous_ = ("u",)
    _fields_ = (("type", W.DWORD), ("u", INPUTUNION))


class WindowsKeyboard:
    def __init__(self) -> None:
        if os.name != "nt":
            raise OSError("Windows only")
        self.api = C.WinDLL("user32", use_last_error=True)
        self.api.SendInput.argtypes = W.UINT, C.POINTER(INPUT), C.c_int
        self.api.SendInput.restype = W.UINT
        self.api.GetForegroundWindow.argtypes = ()
        self.api.GetForegroundWindow.restype = W.HWND
        self.api.GetWindowThreadProcessId.argtypes = W.HWND, C.POINTER(W.DWORD)
        self.api.GetWindowThreadProcessId.restype = W.DWORD
        self.api.GetAsyncKeyState.argtypes = (C.c_int,)
        self.api.GetAsyncKeyState.restype = W.SHORT

    def window(self) -> int:
        return self.api.GetForegroundWindow() or 0

    def is_own(self, target: int) -> bool:
        pid = W.DWORD()
        return not self.api.GetWindowThreadProcessId(target, C.byref(pid)) or pid.value == os.getpid()

    def cancelled(self) -> bool:
        return bool(self.api.GetAsyncKeyState(0x77) & 0x8000)

    def send(self, char: str) -> None:
        if char == "\n":
            units = [(0x0D, 0, 0)]
        else:
            encoded = char.encode("utf-16-le")
            units = [(0, int.from_bytes(encoded[i:i + 2], "little"), 0x0004)
                     for i in range(0, len(encoded), 2)]
        # A single SendInput sequence per character keeps a surrogate pair together.
        events = (INPUT * (2 * len(units)))(*(
            INPUT(type=1, ki=KEYBDINPUT(vk, scan, flags | up, 0, 0))
            for vk, scan, flags in units for up in (0, 0x0002)
        ))
        C.set_last_error(0)
        if self.api.SendInput(len(events), events, C.sizeof(INPUT)) != len(events):
            raise OSError(C.get_last_error(), "Windows did not accept the input")
