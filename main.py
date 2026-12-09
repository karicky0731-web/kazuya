"""Launch the local Streamlit application."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def main() -> int:
    application_directory = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
    app_path = application_directory / "app.py"
    arguments = [
        "streamlit",
        "run",
        str(app_path),
        "--server.address=127.0.0.1",
        "--browser.gatherUsageStats=false",
    ]

    if getattr(sys, "frozen", False):
        from streamlit.web import cli as streamlit_cli

        sys.argv = arguments
        streamlit_cli.main()
        return 0

    return subprocess.call(
        [sys.executable, "-m", *arguments],
        cwd=application_directory,
    )


if __name__ == "__main__":
    raise SystemExit(main())
