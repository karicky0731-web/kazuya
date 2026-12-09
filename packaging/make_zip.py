"""Create a portable ZIP from the PyInstaller one-folder bundle."""

from __future__ import annotations

import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def main() -> int:
    bundle = Path(sys.argv[1]).resolve()
    archive = Path(sys.argv[2]).resolve()
    if not bundle.is_dir():
        raise SystemExit(f"Bundle directory does not exist: {bundle}")

    archive.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(archive, "w", compression=ZIP_DEFLATED, compresslevel=6) as output:
        for path in sorted(bundle.rglob("*")):
            if path.is_file():
                output.write(path, path.relative_to(bundle.parent))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
