import string
import tempfile
import unittest
from pathlib import Path

from typer_core import Language, Session, normalize, timing
from text_typer_app import TEXT


class FakeKeyboard:
    def __init__(self):
        self.foreground, self.stop, self.failed = 22, False, False
        self.writes = []

    def window(self):
        return self.foreground

    def is_own(self, handle):
        return handle == 1

    def cancelled(self):
        return self.stop

    def send(self, char):
        if self.failed:
            raise OSError("fixture")
        self.writes.append(char)


class TypingTests(unittest.TestCase):
    def test_preflight_is_side_effect_free(self):
        app = Session()
        keyboard = FakeKeyboard()
        app.tick(99, keyboard)
        self.assertEqual(keyboard.writes, [])
        self.assertEqual(app.status, "ready")

    def test_countdown_and_unicode_go_to_fake_buffer(self):
        app, keyboard = Session(), FakeKeyboard()
        app.start("A好🙂", 2, 20, 0)
        app.tick(1.999, keyboard)
        self.assertEqual(keyboard.writes, [])
        for instant in (2, 2.021, 2.042, 3):
            app.tick(instant, keyboard)
        self.assertEqual(keyboard.writes, ["A", "好", "🙂"])
        self.assertEqual((app.status, app.sent, app.total), ("done", 3, 3))

    def test_without_newline_consent_cannot_arm(self):
        app = Session()
        with self.assertRaisesRegex(ValueError, "newline"):
            app.start("A\r\nB", 2, 20, 0)
        self.assertFalse(app.active)

    def test_newline_consent_preserves_behavior_and_tabs(self):
        app, keyboard = Session(), FakeKeyboard()
        app.start("A\tB\r\nC", 2, 20, 0, allow_enter=True)
        for i in range(10):
            app.tick(2 + .025 * i, keyboard)
        self.assertEqual("".join(keyboard.writes), "A   B\nC")
        self.assertEqual(normalize("a\rb\r\nc"), "a\nb\nc")

    def test_can_cancel_before_or_after_first_character(self):
        for early in (True, False):
            app, keyboard = Session(), FakeKeyboard()
            app.start("abc", 2, 80, 0)
            if not early:
                app.tick(2, keyboard)
            keyboard.stop = True
            app.tick(2.03, keyboard)
            keyboard.stop = False
            app.tick(10, keyboard)
            self.assertEqual(keyboard.writes, [] if early else ["a"])
            self.assertEqual(app.status, "stopped")

    def test_focus_changes_after_first_character_stop_the_run(self):
        app, keyboard = Session(), FakeKeyboard()
        app.start("ab", 2, 100, 0)
        app.tick(2, keyboard)
        keyboard.foreground = 23
        app.tick(2.01, keyboard)
        self.assertEqual(keyboard.writes, ["a"])
        self.assertEqual(app.status, "focus_lost")

    def test_cannot_send_to_missing_or_own_window(self):
        for target in (0, 1):
            app, keyboard = Session(), FakeKeyboard()
            keyboard.foreground = target
            app.start("abc", 2, 20, 0)
            app.tick(2, keyboard)
            self.assertEqual((app.status, keyboard.writes), ("no_target", []))

    def test_os_rejection_stops_without_replay(self):
        app, keyboard = Session(), FakeKeyboard()
        keyboard.failed = True
        app.start("ABC", 2, 50, 0)
        app.tick(2, keyboard)
        keyboard.failed = False
        app.tick(5, keyboard)
        self.assertEqual((app.status, app.sent, keyboard.writes), ("send_failed", 0, []))

    def test_timing_validation_and_second_start_while_active(self):
        self.assertEqual(timing("5", "80"), (5, 80))
        for delay, interval in (("0", "80"), ("2", "19"), ("a", "90"), ("31", "90")):
            with self.assertRaises(ValueError):
                timing(delay, interval)
        app = Session()
        app.start("abc", 2, 80, 0)
        with self.assertRaisesRegex(RuntimeError, "active"):
            app.start("def", 2, 80, 0)


class LanguageTests(unittest.TestCase):
    def test_english_default_and_atomic_language_only_round_trip(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "settings.json"
            first = Language(path)
            self.assertEqual(first.load(), "en")
            first.save("zh")
            self.assertEqual(Language(path).load(), "zh")
            first.save("en")
            self.assertEqual(Language(path).load(), "en")
            self.assertEqual(path.read_text(encoding="utf-8"), '{"language": "en"}')
            self.assertEqual([p.name for p in path.parent.iterdir()], ["settings.json"])

    def test_corrupt_or_unknown_settings_use_english(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "settings.json"
            for data in ("bad JSON", '{"language": "xx"}', "[]"):
                path.write_text(data, encoding="utf-8")
                self.assertEqual(Language(path).load(), "en")

    def test_complete_bilingual_messages_and_placeholders(self):
        self.assertEqual(TEXT["en"].keys(), TEXT["zh"].keys())
        fields = lambda text: {part for _, part, _, _ in string.Formatter().parse(text) if part}
        for key in TEXT["en"]:
            self.assertEqual(fields(TEXT["en"][key]), fields(TEXT["zh"][key]), key)


if __name__ == "__main__":
    unittest.main()
