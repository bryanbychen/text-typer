"""Text Typer's settings and one explicit, cancellable typing session."""
from __future__ import annotations

import json
import math
import os
import tempfile
from pathlib import Path
from typing import Protocol


def normalize(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n").expandtabs(4)


def timing(delay: str, interval: str) -> tuple[int, int]:
    seconds, millis = int(delay), int(interval)
    if not 2 <= seconds <= 30 or not 20 <= millis <= 1000:
        raise ValueError("timing")
    return seconds, millis


def preference_path() -> Path:
    return Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "TextTyper" / "settings.json"


class Language:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path if path is not None else preference_path()

    def load(self) -> str:
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
            choice = payload.get("language") if isinstance(payload, dict) else None
            return choice if choice in ("en", "zh") else "en"
        except (OSError, ValueError):
            return "en"

    def save(self, choice: str) -> None:
        if choice not in ("en", "zh"):
            raise ValueError("language")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        pending: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=self.path.parent,
                prefix=".language-", suffix=".tmp", delete=False,
            ) as out:
                pending = Path(out.name)
                json.dump({"language": choice}, out)
            pending.replace(self.path)
        finally:
            if pending is not None:
                pending.unlink(missing_ok=True)


class Keyboard(Protocol):
    def window(self) -> int: ...
    def is_own(self, target: int) -> bool: ...
    def cancelled(self) -> bool: ...
    def send(self, char: str) -> None: ...


class Session:
    """The caller supplies the clock and keyboard. No background thread or replay."""

    def __init__(self) -> None:
        self.phase = "idle"
        self.status = "ready"
        self.total = self.sent = self.remaining = 0
        self._deadline = self._next = self._interval = 0.0
        self._target = 0
        self._text = ""

    @property
    def active(self) -> bool:
        return self.phase != "idle"

    def start(self, text: str, seconds: int, millis: int, now: float, *, allow_enter: bool = False) -> None:
        if self.active:
            raise RuntimeError("active")
        text = normalize(text)
        if not text:
            raise ValueError("empty")
        if "\n" in text and not allow_enter:
            raise ValueError("newline")
        seconds, millis = timing(str(seconds), str(millis))
        self._text = text
        self.total, self.sent, self.remaining = len(text), 0, seconds
        self._deadline, self._interval = now + seconds, millis / 1000
        self._target = 0
        self.phase = self.status = "countdown"

    def wake_delay(self, now: float) -> int:
        if self.phase == "typing":
            return max(1, min(25, math.ceil((self._next - now) * 1000)))
        return 25

    def finish(self, reason: str) -> None:
        self.phase, self.status = "idle", reason
        self._text, self._target = "", 0

    def cancel(self) -> None:
        if self.active:
            self.finish("done" if self.phase == "settling" else "stopped")

    def tick(self, now: float, keyboard: Keyboard) -> None:
        if not self.active:
            return
        if keyboard.cancelled():
            self.cancel()
            return
        if self.phase == "settling":
            if now >= self._deadline:
                self.finish("done")
            return
        if self.phase == "countdown":
            self.remaining = max(0, math.ceil(self._deadline - now))
            if now < self._deadline:
                return
            self._target = keyboard.window()
            if not self._target or keyboard.is_own(self._target):
                self.finish("no_target")
                return
            self.phase = self.status = "typing"
            self._next = now
        if keyboard.window() != self._target:
            self.finish("focus_lost")
            return
        if now < self._next:
            return
        try:
            keyboard.send(self._text[self.sent])
        except (OSError, UnicodeError):
            self.finish("send_failed")
            return
        self.sent += 1
        self._next = now + self._interval
        if self.sent == self.total:
            # Let the destination process the final key before the UI restores.
            self.phase, self._deadline = "settling", now + .35
