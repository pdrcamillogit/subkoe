# pyinstaller legenda.spec  ->  dist/Legenda
from PyInstaller.utils.hooks import collect_data_files
a = Analysis(["legenda.py"], datas=collect_data_files("faster_whisper"), hiddenimports=["comtypes.stream"],
             excludes=["tkinter", "matplotlib", "PIL", "torch", "pandas", "scipy", "IPython", "pytest", "nvidia"])
FORA = ("opengl32sw", "Qt6Qml", "Qt6Quick", "Qt6Pdf", "Qt6VirtualKeyboard", "Qt6Designer", "Qt6OpenGL")
a.binaries = [b for b in a.binaries if not any(f.lower() in b[0].lower() for f in FORA)]
a.datas = [d for d in a.datas if "translations" not in d[0]]
exe = EXE(PYZ(a.pure), a.scripts, exclude_binaries=True, name="Legenda", icon="icone.ico", console=False, upx=False,
          version="versao.txt")
COLLECT(exe, a.binaries, a.datas, name="Legenda", upx=False)
