# Build the Windows portable executable

Use the official x64 Python 3.14.9 distribution with Tcl/Tk. In this folder's
parent (the repository root), run in PowerShell:

    python -m venv .build-venv
    ./.build-venv/Scripts/python.exe -m pip --isolated install --require-hashes --only-binary=:all: --index-url https://pypi.org/simple -r packaging/build-requirements.txt
    ./packaging/build-portable.ps1 -Python ./.build-venv/Scripts/python.exe
    ./.build-venv/Scripts/python.exe tests/verify_portable_windows.py dist/TextTyper-windows-x64.exe
    ./.build-venv/Scripts/python.exe tests/verify_portable_windows.py dist/TextTyper-windows-x64.exe --self-test

GitHub's Windows release runner tests the same executable it packages. The
ordinary launch test uses a desktop that is never switched to, a temporary
settings directory, and a system-only PATH. A second launch uses only a fake
keyboard to exercise the bilingual UI, persistence, Help, multiline consent,
countdown, cancellation, and a fictional Unicode draft. Neither test sends
real keystrokes.

Distribution notices are embedded and provided in the release as a separate
download. The unsigned portable executable extracts its bundled runtime to a
temporary Windows directory while it runs; it does not install Python.
