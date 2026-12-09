"""Windows text typer: send text to the currently focused application as key events."""

from __future__ import annotations

import ctypes
import os
import sys
import tkinter as tk
from ctypes import wintypes
from tkinter import messagebox, ttk


if os.name != "nt":
    raise SystemExit("这个工具仅支持 Windows。")


INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
VK_RETURN = 0x0D
VK_F8 = 0x77
PTR_INT = ctypes.c_uint64 if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_uint32


class KEYBDINPUT(ctypes.Structure):
    _fields_ = (
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", PTR_INT),
    )


class MOUSEINPUT(ctypes.Structure):
    _fields_ = (
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", PTR_INT),
    )


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = (("uMsg", wintypes.DWORD), ("wParamL", wintypes.WORD), ("wParamH", wintypes.WORD))


class INPUTUNION(ctypes.Union):
    _fields_ = (("ki", KEYBDINPUT), ("mi", MOUSEINPUT), ("hi", HARDWAREINPUT))


class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = (("type", wintypes.DWORD), ("u", INPUTUNION))


user32 = ctypes.WinDLL("user32", use_last_error=True)
user32.SendInput.argtypes = (wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int)
user32.SendInput.restype = wintypes.UINT
user32.GetForegroundWindow.restype = wintypes.HWND
user32.GetWindowThreadProcessId.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.DWORD))
user32.GetWindowThreadProcessId.restype = wintypes.DWORD
user32.GetAsyncKeyState.argtypes = (ctypes.c_int,)
user32.GetAsyncKeyState.restype = wintypes.SHORT
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.GetCurrentProcessId.restype = wintypes.DWORD


def send_pair(vk: int = 0, scan: int = 0, unicode_char: bool = False) -> None:
    flag = KEYEVENTF_UNICODE if unicode_char else 0
    events = (INPUT * 2)(
        INPUT(type=INPUT_KEYBOARD, ki=KEYBDINPUT(vk, scan, flag, 0, 0)),
        INPUT(type=INPUT_KEYBOARD, ki=KEYBDINPUT(vk, scan, flag | KEYEVENTF_KEYUP, 0, 0)),
    )
    ctypes.set_last_error(0)
    sent = user32.SendInput(2, events, ctypes.sizeof(INPUT))
    if sent != 2:
        code = ctypes.get_last_error()
        raise OSError(code, "Windows 无法将按键发送到当前窗口。目标窗口若以管理员身份运行，请用同样权限启动本工具。")


def type_character(char: str) -> None:
    if char == "\n":
        send_pair(vk=VK_RETURN)
        return
    # KEYEVENTF_UNICODE uses UTF-16 code units. This also supports emoji.
    encoded = char.encode("utf-16-le")
    for offset in range(0, len(encoded), 2):
        send_pair(scan=int.from_bytes(encoded[offset : offset + 2], "little"), unicode_char=True)


class TyperApp:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("逐字输入工具")
        self.root.geometry("700x560")
        self.root.minsize(560, 420)
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        self.text_to_type = ""
        self.index = 0
        self.target_hwnd = 0
        self.state = "idle"
        self.countdown_remaining = 0

        frame = ttk.Frame(self.root, padding=16)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(1, weight=1)
        ttk.Label(frame, text="① 输入要发送的文字").grid(row=0, column=0, sticky="w")
        self.editor = tk.Text(frame, wrap="word", undo=True, height=10, font=("Microsoft YaHei UI", 11))
        self.editor.grid(row=1, column=0, sticky="nsew", pady=(6, 12))

        settings = ttk.Frame(frame)
        settings.grid(row=2, column=0, sticky="w")
        ttk.Label(settings, text="准备时间（秒）").grid(row=0, column=0, sticky="w")
        self.delay = tk.StringVar(value="5")
        ttk.Spinbox(settings, from_=2, to=30, width=6, textvariable=self.delay).grid(row=0, column=1, padx=(8, 24))
        ttk.Label(settings, text="每字间隔（毫秒）").grid(row=0, column=2, sticky="w")
        self.interval = tk.StringVar(value="80")
        ttk.Spinbox(settings, from_=20, to=1000, increment=10, width=7, textvariable=self.interval).grid(row=0, column=3, padx=(8, 0))

        self.start_button = ttk.Button(frame, text="② 开始输入 → ③ 点网页输入框", command=self.start)
        self.start_button.grid(row=3, column=0, sticky="w", pady=(14, 8))
        self.status = tk.StringVar(value="点“开始输入”后，工具会最小化；在准备时间内点网页输入框。按 F8 停止。")
        ttk.Label(frame, textvariable=self.status, wraplength=640, foreground="#225588").grid(row=4, column=0, sticky="w")
        ttk.Label(
            frame,
            text="换行会发送 Enter；制表符会转成 4 个空格。网页可能用 Enter 提交表单。",
            wraplength=640,
            foreground="#666666",
        ).grid(row=5, column=0, sticky="w", pady=(8, 0))

    def run(self) -> None:
        self.root.mainloop()

    def start(self) -> None:
        if self.state != "idle":
            return
        text = self.editor.get("1.0", "end-1c").replace("\r\n", "\n").replace("\r", "\n").expandtabs(4)
        if not text:
            messagebox.showinfo("没有文字", "请先输入要发送的文字。")
            return
        try:
            delay = int(self.delay.get())
            interval = int(self.interval.get())
            if not (2 <= delay <= 30 and 20 <= interval <= 1000):
                raise ValueError
        except ValueError:
            messagebox.showerror("设置无效", "准备时间须为 2–30 秒；每字间隔须为 20–1000 毫秒。")
            return
        self.text_to_type = text
        self.interval_ms = interval
        self.index = 0
        self.countdown_remaining = delay
        self.state = "countdown"
        self.start_button.configure(state="disabled")
        self.root.iconify()
        self.root.after(1000, self.countdown_tick)

    def stopped(self) -> bool:
        return bool(user32.GetAsyncKeyState(VK_F8) & 0x8000)

    def countdown_tick(self) -> None:
        if self.state != "countdown":
            return
        if self.stopped():
            self.finish("已取消。")
            return
        self.countdown_remaining -= 1
        if self.countdown_remaining > 0:
            self.root.after(1000, self.countdown_tick)
            return
        self.target_hwnd = user32.GetForegroundWindow()
        target_pid = wintypes.DWORD()
        if self.target_hwnd:
            user32.GetWindowThreadProcessId(self.target_hwnd, ctypes.byref(target_pid))
        if not self.target_hwnd or target_pid.value == kernel32.GetCurrentProcessId():
            self.finish("没有选中目标窗口。请重新开始，并在倒计时内点网页输入框。")
            return
        self.state = "typing"
        self.root.after(0, self.type_next)

    def type_next(self) -> None:
        if self.state != "typing":
            return
        if self.stopped():
            self.finish(f"已停止；发送了 {self.index} / {len(self.text_to_type)} 个字符。")
            return
        if user32.GetForegroundWindow() != self.target_hwnd:
            self.finish(f"目标窗口失去焦点，已停止；发送了 {self.index} / {len(self.text_to_type)} 个字符。")
            return
        if self.index >= len(self.text_to_type):
            # Give the target time to process the final queued key event before
            # restoring this window, which would otherwise take focus back.
            self.root.after(1000, lambda: self.finish(f"完成：发送了 {self.index} 个字符。"))
            return
        try:
            type_character(self.text_to_type[self.index])
        except (OSError, UnicodeEncodeError) as exc:
            self.finish(f"发送中断：{exc}")
            return
        self.index += 1
        self.root.after(self.interval_ms, self.type_next)

    def finish(self, text: str) -> None:
        self.state = "idle"
        self.status.set(text)
        self.start_button.configure(state="normal")
        self.root.deiconify()
        self.root.lift()

    def close(self) -> None:
        self.state = "idle"
        self.root.destroy()


if __name__ == "__main__":
    TyperApp().run()
