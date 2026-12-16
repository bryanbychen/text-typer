# Text Typer

[简体中文](README.zh-CN.md)

A small offline Windows tool that sends text, one character at a time, to a text editor you choose. It uses Windows keyboard events; it does not paste or send text over the network.

## Download for Windows (x64)

[Download TextTyper-windows-x64.exe](https://github.com/bryanbychen/text-typer/releases/download/v1.0.0/TextTyper-windows-x64.exe) · [Release notes and checksums](https://github.com/bryanbychen/text-typer/releases/tag/v1.0.0).
Download `TextTyper-windows-x64.exe` and open it. No Python or installation required.
The executable is unsigned; Windows may display a SmartScreen warning. Verify the
file against the release's `SHA256SUMS.txt` before using it.

## App preview

![Text Typer showing a fictional English and Chinese draft, countdown, per-character speed and the Start typing button](docs/images/text-typer-en.png)

This is the real Tk app rendered on an isolated Windows desktop with fictional text and a fake keyboard backend. No text was sent to another app.

## Run from source

1. On Windows, install Python 3.10 or later with Tcl/Tk. No pip packages are needed.
2. Open PowerShell in this repository and run:

   ```powershell
   py -3 text_typer.pyw
   ```

   If py is unavailable but python runs Python 3, use python text_typer.pyw instead. You can also run the included `启动逐字输入工具.bat`.

3. Open an empty local editor such as Notepad. Try `Hello, 你好!`. Review the preview, select **Start typing**, then click the editor before the countdown ends.
4. Hold **F8** until it stops. Switching to another foreground window also stops the run. If the Text Typer window is open, its **Stop** button and **Esc** are available.

## What it does

- Shows a draft preview and a character count after tab expansion, before sending anything.
- English at first launch, with a persistent Simplified Chinese UI option. Both UIs support Unicode input.
- Countdown: **2–30 seconds** (default 5). Interval: **20–1,000 ms** (default 80). Windows can delay delivery slightly.
- Tabs expand to four-column tab stops. Multi-line drafts require explicit consent: line breaks emit **Enter**, which can submit a form.
- No network requests or saved drafts. Sending does not use the clipboard. The app stores only the chosen interface language in `%LOCALAPPDATA%\TextTyper\settings.json`.

Use only in apps and fields where automated typing is allowed. The tool identifies the foreground **window**, not the field inside it. Do not switch fields during a run or use it for passwords or other sensitive content. It does not bypass Windows or application restrictions.

## Verification and design

[Build the portable EXE and verify it on Windows](packaging/README.md).

Run `py -3 -m unittest discover -s tests -v` to exercise timing, cancellation, focus changes, input preparation and language persistence without issuing real keystrokes.

The refresh draws on [Windows layout and spacing guidance](https://learn.microsoft.com/en-us/windows/apps/design/style/spacing). I reviewed [Microsoft Fluent System Icons](https://github.com/microsoft/fluentui-system-icons/blob/main/LICENSE) (MIT) and [Lucide](https://github.com/lucide-icons/lucide/blob/main/LICENSE) (ISC with listed exceptions) as references; no external icon, illustration, font, or Dayperch code is bundled. Original Text Typer project: [bryanbychen](https://github.com/bryanbychen). The repository does not currently declare a project license.
