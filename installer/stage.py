"""Monta um runtime local Windows x64, sem congelar o código Python."""
import os
import sys
import shutil
import subprocess
import json
from pathlib import Path
from audit_runtime import make_inventory

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / 'build-msi' / 'payload'
RUNTIME = STAGE / 'runtime'


def main():
    if sys.platform != 'win32' or sys.maxsize <= 2**32:
        raise SystemExit('Use Python x64 no Windows.')
    if STAGE.exists():
        shutil.rmtree(STAGE)
    RUNTIME.mkdir(parents=True)
    source = Path(sys.base_prefix)
    for name in ('python.exe', 'pythonw.exe', 'LICENSE.txt'):
        shutil.copy2(source / name, RUNTIME / name)
    for dll in source.glob('*.dll'):
        shutil.copy2(dll, RUNTIME / dll.name)
    shutil.copytree(source / 'DLLs', RUNTIME / 'DLLs',
                    ignore=shutil.ignore_patterns('*.pdb', '*.lib', '_test*.pyd'))
    shutil.copytree(source / 'Lib', RUNTIME / 'Lib',
                    ignore=shutil.ignore_patterns('site-packages', '__pycache__', 'test', 'tests',
                                                  'idlelib', 'tkinter', 'turtledemo', 'ensurepip', '*.pyc'))
    target = RUNTIME / 'Lib' / 'site-packages'
    lock = ROOT / 'installer' / 'requirements-msi.txt'
    wheelhouse = ROOT / 'build-msi' / 'wheels'
    if wheelhouse.exists():
        shutil.rmtree(wheelhouse)
    wheelhouse.mkdir()
    subprocess.run([sys.executable, '-m', 'pip', 'download', '--only-binary=:all:', '--no-deps',
                    '--dest', str(wheelhouse), '-r', str(lock)], check=True)
    subprocess.run([sys.executable, '-m', 'pip', 'install', '--no-index', '--no-deps', '--no-compile',
                    '--find-links', str(wheelhouse), '--target', str(target), '-r', str(lock)], check=True)
    shutil.copy2(lock, STAGE / 'requirements-msi.txt')
    # Não usa Python global, PYTHONPATH, registro Python ou pacotes do usuário.
    (RUNTIME / f'python{sys.version_info.major}{sys.version_info.minor}._pth').write_text(
        '.\nDLLs\nLib\nLib/site-packages\n..\nimport site\n', encoding='ascii')
    for name in ('app.py', 'downloader.py', 'storage.py', 'dependencies.py', 'clipboard_watch.py',
                 'ui_components.py', 'requirements.txt', 'LICENSE', 'THIRD_PARTY_NOTICES.md'):
        shutil.copy2(ROOT / name, STAGE / name)
    shutil.copytree(ROOT / 'assets', STAGE / 'assets')
    shutil.copy2(ROOT / 'installer' / 'launcher.pyw', STAGE / 'launch.pyw')
    shutil.copy2(ROOT / 'installer' / 'DISTRIBUTION.md', STAGE / 'DISTRIBUTION.md')
    make_inventory(STAGE, target, wheelhouse)
    # Ícone original do Figma convertido em ICO com o Qt já instalado no ambiente de build.
    os.environ['QT_QPA_PLATFORM'] = 'offscreen'
    from PySide6.QtWidgets import QApplication
    from PySide6.QtGui import QIcon
    qt = QApplication([])
    pix = QIcon(str(STAGE / 'assets' / 'logo.svg')).pixmap(256, 256)
    if pix.isNull() or not pix.save(str(STAGE / 'VicDownload.ico'), 'ICO'):
        raise RuntimeError('Não foi possível gerar o ícone.')
    # Testa o runtime relocável antes de criar o MSI.
    subprocess.run([str(RUNTIME / 'python.exe'), '-B', '-c',
                    'import sys, app, yt_dlp; from PySide6.QtWidgets import QApplication; '
                    'from pathlib import Path; assert Path(sys.prefix).resolve() == Path(sys.executable).parent.resolve(); '
                    'q=QApplication([]); print("Runtime OK",sys.version)'],
                   cwd=STAGE, check=True)


if __name__ == '__main__':
    main()
