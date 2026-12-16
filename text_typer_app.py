"""Bilingual Windows UI for Text Typer."""
from __future__ import annotations

import os
import time
import tkinter as tk
from tkinter import font, ttk

from typer_core import Keyboard, Language, Session, normalize, timing

TEXT = {
    "en": {
        "title": "Text Typer", "tag": "OFFLINE  /  WINDOWS",
        "subtitle": "Prepare text, choose a window, and send one character at a time.",
        "language": "Interface language", "draft": "Your text",
        "draft_note": "Add text in any language. The draft is not saved.",
        "preview": "What will be sent", "preview_empty": "Type something above to see a preview.",
        "preview_more": "  …", "chars": "{count} characters",
        "delay": "Countdown (s)", "interval": "Per character (ms)",
        "settings": "Timing", "ranges": "2–30 seconds  •  20–1,000 ms per character",
        "lines": "Allow Enter for line breaks", "hint": "Enter may submit a form. Tabs expand to 4-column stops.",
        "help": "Help", "close": "Close", "start": "Start typing", "stop": "Stop (F8)",
        "ready": "Ready. Open a permitted text editor before you start.",
        "empty": "Add text before starting.",
        "newline": "This draft contains line breaks. Review it and allow Enter if you want to continue.",
        "settings_error": "Set the countdown to 2–30 seconds and the interval to 20–1,000 ms.",
        "countdown": "Choose the target text box now. {remaining} s left. Hold F8 to stop.",
        "typing": "Typing… {sent}/{total}. Hold F8 to stop.",
        "stopped": "Stopped after {sent}/{total} characters.",
        "focus_lost": "The target window changed. Stopped after {sent}/{total} characters.",
        "no_target": "No target window selected. Start again with a text editor open.",
        "send_failed": "Windows didn't accept the input. Stopped after {sent}/{total} characters.",
        "done": "Finished. Sent {sent} characters.",
        "language_error": "Language changed for this session, but could not be saved.",
        "source_hint": "Nothing is sent until you press Start typing.",
        "help_intro": "Use only a window you control and where automated typing is allowed. "
                      "Start with a blank local text editor and a harmless example.",
        "help_steps": "1. Review the draft and select Start typing.\n"
                      "2. When this window minimizes, select the destination text box before the countdown ends.\n"
                      "3. Hold F8 until typing stops. Changing the foreground window also stops the run.",
        "help_limits": "The tool cannot verify the input field. Switching fields within one window may not stop it. "
                       "Enter can trigger a form submission. Do not use it for passwords or private data; "
                       "some applications reject simulated keystrokes.",
        "help_privacy": "No network requests. Sending does not use the clipboard. Only the interface language is saved.",
    },
    "zh": {
        "title": "逐字输入工具", "tag": "离线工具  /  WINDOWS",
        "subtitle": "先备好文字，再选定窗口，按设定的速度逐字发送。",
        "language": "界面语言", "draft": "准备文字",
        "draft_note": "可以输入任意语言的文字，草稿不会保存。",
        "preview": "发送前预览", "preview_empty": "在上方输入文字后，这里会显示预览。",
        "preview_more": "  …", "chars": "{count} 个字符",
        "delay": "准备时间（秒）", "interval": "每字间隔（毫秒）",
        "settings": "输入速度", "ranges": "准备 2–30 秒  •  每字符间隔 20–1,000 毫秒",
        "lines": "允许换行发送 Enter", "hint": "Enter 可能提交表单；Tab 按每 4 列的制表位展开。",
        "help": "帮助", "close": "关闭", "start": "开始逐字输入", "stop": "停止（F8）",
        "ready": "就绪。开始前请先打开允许自动输入的编辑器。",
        "empty": "请先输入文字。",
        "newline": "草稿有换行。确认内容后，勾选允许发送 Enter 即可继续。",
        "settings_error": "准备时间须为 2–30 秒；每字间隔须为 20–1,000 毫秒。",
        "countdown": "请选定目标输入框，还剩 {remaining} 秒。长按 F8 停止。",
        "typing": "正在逐字输入：{sent}/{total}。长按 F8 停止。",
        "stopped": "已停止，已发送 {sent}/{total} 个字符。",
        "focus_lost": "目标窗口已切换，已停止，已发送 {sent}/{total} 个字符。",
        "no_target": "未选定目标窗口。打开编辑器后再试一次。",
        "send_failed": "Windows 未接受模拟输入。已停止，已发送 {sent}/{total} 个字符。",
        "done": "已完成，共发送 {sent} 个字符。",
        "language_error": "本次语言已切换，但无法保存设置。",
        "source_hint": "点击「开始逐字输入」前，不会发送任何按键。",
        "help_intro": "只用于你能操作且允许自动输入的窗口。建议先用本机空白编辑器和一条无敏感信息的示例。",
        "help_steps": "1. 确认草稿后点「开始逐字输入」。\n"
                      "2. 工具最小化后，在倒计时结束前选中目标输入框。\n"
                      "3. 长按 F8，直到输入停止。切换到别的窗口也会停止。",
        "help_limits": "工具无法识别具体输入框。同一个窗口里换输入框，工具可能不会停止。"
                       "Enter 可能提交表单。不要输入密码或其他私密内容，部分应用会拒绝模拟按键。",
        "help_privacy": "不联网，发送不使用剪贴板，只保存界面语言。",
    },
}

OPTIONS = ("English", "简体中文")
BRAND, PANEL, INK = "#f5f1ec", "#ffffff", "#252022"
QUIET, LINE, ACCENT, HOT, MILD = "#635451", "#ddcfc6", "#813b28", "#672e1f", "#f7ece6"


class TyperApp:
    def __init__(self, root: tk.Tk, keyboard: Keyboard, preferences: Language) -> None:
        self.root, self.keyboard, self.preferences = root, keyboard, preferences
        self.language = preferences.load()
        self.session = Session()
        self.status_key = "ready"
        self.pending = None
        self.generation = 0
        self.labels = []
        self.help_window: tk.Toplevel | None = None

        root.geometry("790x685")
        root.minsize(580, 595)
        root.configure(background=BRAND)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.bind("<Escape>", lambda _event: self.stop())
        self.initialize_style()

        outer = ttk.Frame(root, padding=(24, 19, 24, 18))
        outer.pack(fill="both", expand=True)
        outer.columnconfigure(0, weight=1)
        outer.rowconfigure(1, weight=1)
        head = ttk.Frame(outer)
        head.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        head.columnconfigure(0, weight=1)
        self.label(head, "tag", "Tag.TLabel").grid(row=0, column=0, sticky="w")
        self.label(head, "title", "Hero.TLabel").grid(row=1, column=0, sticky="w", pady=(4, 2))
        self.subtitle = self.label(head, "subtitle", "Muted.TLabel", wraplength=420)
        self.subtitle.grid(row=2, column=0, sticky="w")
        head.bind("<Configure>", lambda e: self.subtitle.configure(wraplength=max(180, e.width - 140)))
        choice = ttk.Frame(head)
        choice.grid(row=0, column=1, rowspan=2, sticky="ne", padx=(12, 0))
        self.label(choice, "language", "Muted.TLabel").grid(row=0, column=0, sticky="w")
        self.language_picker = ttk.Combobox(choice, values=OPTIONS, state="readonly", width=13)
        self.language_picker.current(OPTIONS.index("English") if self.language == "en" else 1)
        self.language_picker.grid(row=1, column=0, sticky="e", pady=(3, 0))
        self.language_picker.bind("<<ComboboxSelected>>", self.change_language)

        main = ttk.Frame(outer, style="Card.TFrame", padding=(16, 12, 16, 11))
        main.grid(row=1, column=0, sticky="nsew", pady=(0, 12))
        main.columnconfigure(0, weight=1)
        main.rowconfigure(2, weight=1)
        self.label(main, "draft", "CardHeading.TLabel").grid(row=0, column=0, sticky="w")
        self.label(main, "draft_note", "CardMuted.TLabel").grid(row=1, column=0, sticky="w", pady=(3, 8))
        edit_shell = ttk.Frame(main, style="Card.TFrame")
        edit_shell.grid(row=2, column=0, sticky="nsew")
        edit_shell.columnconfigure(0, weight=1)
        edit_shell.rowconfigure(0, weight=1)
        self.editor = tk.Text(edit_shell, wrap="word", undo=True, height=7, takefocus=True,
                              font=self.fonts["Body"], background="#fffcf9", fg=INK, insertbackground=INK,
                              selectbackground="#eed2c6", selectforeground=INK, relief="flat",
                              padx=12, pady=9, highlightthickness=2, highlightbackground=LINE,
                              highlightcolor=ACCENT)
        self.editor.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(edit_shell, orient="vertical", command=self.editor.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.editor.configure(yscrollcommand=scrollbar.set)
        self.editor.bind("<<Modified>>", self.update_preview)
        self.count = ttk.Label(main, text="", style="CardMuted.TLabel")
        self.count.grid(row=3, column=0, sticky="e", pady=(5, 0))

        preview = ttk.Frame(outer, style="Preview.TFrame", padding=(12, 8, 12, 8))
        preview.grid(row=2, column=0, sticky="ew", pady=(0, 12))
        preview.columnconfigure(0, weight=1)
        self.label(preview, "preview", "PreviewHead.TLabel", anchor="w").grid(row=0, column=0, sticky="ew")
        self.preview = ttk.Label(preview, style="Preview.TLabel", anchor="w", justify="left")
        self.preview.grid(row=1, column=0, sticky="ew", pady=(3, 0))
        preview.bind("<Configure>", lambda e: self.preview.configure(wraplength=max(120, e.width - 24)))

        settings = ttk.Frame(outer)
        settings.grid(row=3, column=0, sticky="ew")
        settings.columnconfigure(0, weight=1)
        settings.columnconfigure(1, weight=1)
        self.label(settings, "settings", "Heading.TLabel").grid(row=0, column=0, sticky="w")
        self.label(settings, "ranges", "Muted.TLabel", justify="right").grid(row=0, column=1, sticky="e")
        self.delay = tk.StringVar(root, value="5")
        self.interval = tk.StringVar(root, value="80")
        self.spinners = []
        for col, key, variable, lo, hi in (
            (0, "delay", self.delay, 2, 30), (1, "interval", self.interval, 20, 1000)
        ):
            field = ttk.Frame(settings)
            field.grid(row=1, column=col, sticky="w", pady=(6, 0))
            self.label(field, key).pack(side="left", padx=(0, 7))
            spin = ttk.Spinbox(field, from_=lo, to=hi, textvariable=variable, width=7)
            spin.pack(side="left")
            self.spinners.append(spin)
        self.enter = tk.BooleanVar(root)
        self.line_check = ttk.Checkbutton(settings, variable=self.enter, takefocus=True)
        self.labels.append((self.line_check, "lines"))
        self.line_check.grid(row=2, column=0, sticky="w", pady=(9, 0))
        self.hint = self.label(settings, "hint", "Muted.TLabel", justify="left", wraplength=650)
        self.hint.grid(row=3, column=0, columnspan=2, sticky="w", pady=(1, 9))

        ttk.Separator(outer).grid(row=4, column=0, sticky="ew", pady=(3, 8))
        foot = ttk.Frame(outer)
        foot.grid(row=5, column=0, sticky="ew")
        foot.columnconfigure(0, weight=1)
        self.status = ttk.Label(foot, style="Status.TLabel", anchor="w")
        self.status.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 7))
        foot.bind("<Configure>", lambda e: self.status.configure(wraplength=max(140, e.width - 4)))
        self.help_button = self.button(foot, "help", self.show_help)
        self.help_button.grid(row=1, column=0, sticky="w")
        self.start_button = self.button(foot, "start", self.start, "Primary.TButton")
        self.start_button.grid(row=1, column=2, sticky="e")
        self.stop_button = self.button(foot, "stop", self.stop)
        self.stop_button.grid(row=1, column=1, sticky="e", padx=(0, 8))
        self.stop_button.state(["disabled"])
        self.apply_language()
        self.editor.focus_set()

    def initialize_style(self) -> None:
        style = self.style = ttk.Style(self.root)
        style.theme_use("clam")
        self.fonts = {
            name: font.Font(root=self.root, size=size, weight=weight)
            for name, size, weight in (("Body", 10, "normal"), ("Head", 11, "bold"),
                                       ("Hero", 24, "bold"), ("Small", 9, "normal"))
        }
        style.configure(".", font=self.fonts["Body"], background=BRAND, foreground=INK)
        style.configure("Hero.TLabel", font=self.fonts["Hero"], foreground=INK)
        style.configure("Tag.TLabel", font=self.fonts["Small"], foreground=ACCENT)
        style.configure("Heading.TLabel", font=self.fonts["Head"])
        style.configure("Muted.TLabel", font=self.fonts["Small"], foreground=QUIET)
        style.configure("Status.TLabel", foreground=ACCENT)
        style.configure("Card.TFrame", background=PANEL)
        style.configure("CardHeading.TLabel", background=PANEL, font=self.fonts["Head"])
        style.configure("CardMuted.TLabel", background=PANEL, foreground=QUIET)
        style.configure("Preview.TFrame", background=MILD)
        style.configure("PreviewHead.TLabel", background=MILD, font=self.fonts["Head"])
        style.configure("Preview.TLabel", background=MILD, foreground=QUIET)
        style.configure("TButton", background=PANEL, bordercolor=LINE, padding=(10, 5), focuscolor=ACCENT)
        style.map("TButton", background=[("active", MILD)], bordercolor=[("focus", ACCENT)])
        style.configure("Primary.TButton", background=ACCENT, foreground="#ffffff",
                        bordercolor=ACCENT, focuscolor="#ffffff", padding=(14, 7))
        style.map("Primary.TButton", background=[("disabled", LINE), ("active", HOT)],
                  foreground=[("disabled", QUIET)])

    def t(self, key: str, **kwargs: object) -> str:
        return TEXT[self.language][key].format(**kwargs)

    def label(self, parent: tk.Misc, key: str, style: str = "TLabel", **kwargs: object) -> ttk.Label:
        item = ttk.Label(parent, style=style, **kwargs)
        self.labels.append((item, key))
        return item

    def button(self, parent: tk.Misc, key: str, action, style: str = "TButton") -> ttk.Button:
        item = ttk.Button(parent, command=action, style=style, takefocus=True)
        self.labels.append((item, key))
        return item

    def apply_language(self) -> None:
        family = "Microsoft YaHei UI" if self.language == "zh" else "Segoe UI"
        for item in self.fonts.values():
            item.configure(family=family)
        for control, key in self.labels:
            control.configure(text=self.t(key))
        self.root.title(self.t("title"))
        self.update_preview()
        self.update_status()

    def change_language(self, _event=None) -> None:
        choice = "zh" if self.language_picker.current() == 1 else "en"
        if choice == self.language:
            return
        self.close_help()
        self.language = choice
        self.status_key = "ready"
        try:
            self.preferences.save(choice)
        except OSError:
            self.status_key = "language_error"
        self.apply_language()

    def text(self) -> str:
        return self.editor.get("1.0", "end-1c")

    def update_preview(self, event=None) -> None:
        if event is not None and not self.editor.edit_modified():
            return
        self.editor.edit_modified(False)
        draft = normalize(self.text())
        # Fold to a short, truthful preview so long text cannot hide the buttons.
        first = draft[:130]
        lines = first.split("\n")
        sample = " ↵ ".join(lines[:2])
        if not draft:
            sample = self.t("preview_empty")
        elif len(draft) > len(first) or len(lines) > 2:
            sample += self.t("preview_more")
        self.preview.configure(text=sample)
        self.count.configure(text=self.t("chars", count=len(draft)))

    def update_status(self) -> None:
        key = self.status_key if not self.session.active else self.session.status
        self.status.configure(text=self.t(key, remaining=self.session.remaining,
                                          total=self.session.total, sent=self.session.sent))

    def start(self) -> None:
        if self.session.active:
            return
        draft = normalize(self.text())
        if not draft:
            self.status_key = "empty"
            self.editor.focus_set()
        elif "\n" in draft and not self.enter.get():
            self.status_key = "newline"
            self.line_check.focus_set()
        else:
            try:
                delay, interval = timing(self.delay.get(), self.interval.get())
            except ValueError:
                self.status_key = "settings_error"
            else:
                self.close_help()
                self.session.start(draft, delay, interval, time.monotonic(), allow_enter=self.enter.get())
                self.generation += 1
                self.active_controls(True)
                self.root.iconify()
                self.pending = self.root.after(25, self.tick, self.generation)
        self.update_status()

    def active_controls(self, active: bool) -> None:
        self.start_button.state(["disabled" if active else "!disabled"])
        self.stop_button.state(["!disabled" if active else "disabled"])
        self.language_picker.configure(state="disabled" if active else "readonly")
        self.line_check.state(["disabled" if active else "!disabled"])
        self.editor.configure(state="disabled" if active else "normal")
        for spin in self.spinners:
            spin.state(["disabled" if active else "!disabled"])

    def tick(self, generation: int) -> None:
        if generation != self.generation or not self.session.active:
            return
        self.pending = None
        self.session.tick(time.monotonic(), self.keyboard)
        if self.session.active:
            if self.session.phase == "countdown":
                self.root.title(f'{self.t("title")} ({self.session.remaining}s)')
            self.update_status()
            self.pending = self.root.after(self.session.wake_delay(time.monotonic()), self.tick, generation)
        else:
            self.finished()

    def cancel_pending(self) -> None:
        self.generation += 1
        if self.pending is not None:
            self.root.after_cancel(self.pending)
            self.pending = None

    def finished(self) -> None:
        self.cancel_pending()
        self.status_key = self.session.status
        self.root.title(self.t("title"))
        self.active_controls(False)
        self.update_status()
        self.root.deiconify()

    def stop(self) -> None:
        if self.session.active:
            self.session.cancel()
            self.finished()

    def show_help(self) -> None:
        if self.help_window is not None:
            self.help_window.lift()
            return
        win = self.help_window = tk.Toplevel(self.root)
        win.title(f"{self.t('title')} · {self.t('help')}")
        win.transient(self.root)
        win.geometry("575x390")
        win.minsize(470, 365)
        win.protocol("WM_DELETE_WINDOW", self.close_help)
        win.bind("<Escape>", lambda _event: self.close_help())
        panel = ttk.Frame(win, padding=20)
        panel.pack(fill="both", expand=True)
        content = tk.Text(panel, background=PANEL, fg=INK, wrap="word", font=self.fonts["Body"],
                          relief="flat", padx=12, pady=9)
        content.pack(fill="both", expand=True)
        content.insert("1.0", "\n\n".join(self.t(k) for k in
                       ("help_intro", "help_steps", "help_limits", "help_privacy")))
        content.configure(state="disabled")
        ttk.Button(panel, text=self.t("close"), command=self.close_help).pack(anchor="e", pady=(9, 0))

    def close_help(self) -> None:
        if self.help_window is not None:
            self.help_window.destroy()
            self.help_window = None

    def close(self) -> None:
        self.cancel_pending()
        self.session.cancel()
        self.root.destroy()


def main() -> None:
    if os.name != "nt":
        raise SystemExit("Text Typer requires Windows.")
    from win_input import WindowsKeyboard
    root = tk.Tk()
    app = TyperApp(root, WindowsKeyboard(), Language())
    app.root.mainloop()
