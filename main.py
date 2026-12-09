"""Launch the local Streamlit application."""

from __future__ import annotations

import subprocess
import socket
import sys
from pathlib import Path


def main() -> int:
    application_directory = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
    app_path = application_directory / "app.py"
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as port_probe:
        port_probe.bind(("127.0.0.1", 0))
        port = port_probe.getsockname()[1]
    arguments = [
        "streamlit",
        "run",
        str(app_path),
        "--server.address=127.0.0.1",
        "--global.developmentMode=false",
        f"--server.port={port}",
        "--browser.serverAddress=127.0.0.1",
        f"--browser.serverPort={port}",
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
