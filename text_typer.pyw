"""Launch the Text Typer desktop app."""
import sys

from text_typer_app import main

if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        from portable_smoke import verify
        raise SystemExit(verify())
    main()
