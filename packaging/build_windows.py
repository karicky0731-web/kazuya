"""Build a Windows x64 portable bundle and ZIP archive with PyInstaller."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path


def main() -> int:
    packaging_directory = Path(__file__).resolve().parent
    project_root = packaging_directory.parent
    spec = packaging_directory / "DICOM-Piqe-Viewer.spec"

    subprocess.run(
        [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", str(spec)],
        cwd=project_root,
        check=True,
    )

    bundle = project_root / "dist" / "DICOM PIQE Viewer"
    if not bundle.is_dir():
        raise SystemExit(f"PyInstaller did not create the bundle: {bundle}")

    shutil.copy2(packaging_directory / "PORTABLE_README.txt", bundle / "README.txt")
    shutil.copy2(project_root / "LICENSE", bundle / "LICENSE.txt")
    archive = project_root / "dist" / "DICOM-Piqe-Viewer-Windows-x64.zip"
    subprocess.run(
        [sys.executable, str(packaging_directory / "make_zip.py"), str(bundle), str(archive)],
        cwd=project_root,
        check=True,
    )
    print(f"Created {archive} ({archive.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
