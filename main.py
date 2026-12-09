"""Launch the local Streamlit application."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def main() -> int:
    app_path = Path(__file__).with_name("app.py")
    return subprocess.call(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            str(app_path),
            "--server.address=127.0.0.1",
            "--browser.gatherUsageStats=false",
        ],
        cwd=app_path.parent,
    )


if __name__ == "__main__":
    raise SystemExit(main())
