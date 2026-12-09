from pathlib import Path

from PyInstaller.utils.hooks import collect_all, copy_metadata


project_root = Path(SPECPATH).parent
datas = [
    (str(project_root / "app.py"), "."),
    (str(project_root / ".streamlit" / "config.toml"), ".streamlit"),
]
binaries = []
hiddenimports = ["streamlit.web.cli", "dicom_piqe"]

for package in [
    "streamlit",
    "pydicom",
    "pypiqe",
    "cv2",
    "pylibjpeg",
    "pylibjpeg_libjpeg",
    "pylibjpeg_openjpeg",
    "pylibjpeg_rle",
    "gdcm",
]:
    package_datas, package_binaries, package_hiddenimports = collect_all(package)
    datas += package_datas
    binaries += package_binaries
    hiddenimports += package_hiddenimports

for distribution in [
    "streamlit",
    "pydicom",
    "pypiqe",
    "opencv-python",
    "pylibjpeg",
    "pylibjpeg-libjpeg",
    "pylibjpeg-openjpeg",
    "pylibjpeg-rle",
    "python-gdcm",
]:
    datas += copy_metadata(distribution)

a = Analysis(
    [str(project_root / "main.py")],
    pathex=[str(project_root)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="DICOM PIQE Viewer",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
)
bundle = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="DICOM PIQE Viewer",
)
