"""Packaging smoke test. No native keyboard backend or real user settings."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import tkinter as tk

import text_typer_app
from text_typer_app import TyperApp
from typer_core import Language


class MemoryKeyboard:
    def __init__(self):
        self.sent = []
        self.stop_requested = False

    def window(self):
        return 1

    def is_own(self, _target):
        return False

    def cancelled(self):
        return self.stop_requested

    def send(self, char):
        self.sent.append(char)


def require(ok):
    if not ok:
        raise AssertionError("Text Typer portable smoke test failed")


def verify():
    with TemporaryDirectory(prefix="text-typer-self-test-") as directory:
        preferences = Language(Path(directory) / "settings.json")
        keyboard = MemoryKeyboard()
        root = tk.Tk()
        root.withdraw()
        app = TyperApp(root, keyboard, preferences)
        try:
            root.update_idletasks()
            require(app.language == "en" and root.title() == "Text Typer")
            app.start_button.invoke()
            require(app.status_key == "empty" and not keyboard.sent)
            app.editor.insert("1.0", "A\nB")
            app.start_button.invoke()
            require(app.status_key == "newline" and not keyboard.sent)
            app.editor.delete("1.0", "end")
            sample = "A\u4f60\u597d"
            app.editor.insert("1.0", sample)
            app.update_preview()
            require(app.preview.cget("text") == sample)
            app.language_picker.current(1)
            app.language_picker.event_generate("<<ComboboxSelected>>")
            require(app.language == "zh" and preferences.load() == "zh")
            app.help_button.invoke()
            require(app.help_window is not None and app.help_window.winfo_exists())
            app.help_window.withdraw()
            app.close_help()
            app.delay.set("2")
            root.iconify = root.deiconify = lambda: None
            clock = SimpleNamespace(now=100.0)
            real_time = text_typer_app.time
            text_typer_app.time = SimpleNamespace(monotonic=lambda: clock.now)
            try:
                app.start_button.invoke()
                require(app.session.phase == "countdown" and not keyboard.sent)
                keyboard.stop_requested = True
                app.tick(app.generation)
                require(app.status_key == "stopped" and not keyboard.sent)
                keyboard.stop_requested = False
                app.start_button.invoke()
                for clock.now in (102.01, 102.2, 102.4, 102.8):
                    app.tick(app.generation)
                require(app.status_key == "done" and "".join(keyboard.sent) == sample)
            finally:
                text_typer_app.time = real_time
        finally:
            app.close()
        fresh_root = tk.Tk()
        fresh_root.withdraw()
        reopened = TyperApp(fresh_root, keyboard, preferences)
        try:
            require(reopened.language == "zh" and not reopened.text())
        finally:
            reopened.close()
    return 0
