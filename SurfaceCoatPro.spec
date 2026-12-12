# PyInstaller build file.   Build with:   pyinstaller SurfaceCoatPro.spec
from PyInstaller.utils.hooks import collect_data_files

a = Analysis(
    ["main.py"],
    pathex=["."],
    datas=collect_data_files("customtkinter"),   # CustomTkinter themes and assets
    hiddenimports=["matplotlib.backends.backend_tkagg"],
    excludes=["pytest", "IPython", "PyQt5", "PySide6"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="SurfaceCoatPro",
    console=False,          # windowed application, no terminal
)
coll = COLLECT(exe, a.binaries, a.datas, name="SurfaceCoatPro")
