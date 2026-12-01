"""Monta o MSI apenas com arquivos do projeto; nenhuma biblioteca de terceiros."""
import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / 'build-msi' / 'payload'

def main():
    if STAGE.exists():
        shutil.rmtree(STAGE)
    STAGE.mkdir(parents=True)
    for name in ('app.py', 'downloader.py', 'storage.py', 'dependencies.py',
                 'clipboard_watch.py', 'ui_components.py', 'requirements.txt',
                 'instalar.bat', 'abrir.bat', 'LICENSE', 'THIRD_PARTY_NOTICES.md'):
        shutil.copy2(ROOT / name, STAGE / name)
    shutil.copy2(ROOT / 'installer' / 'requirements-msi.txt', STAGE)
    shutil.copy2(ROOT / 'installer' / 'DISTRIBUTION.md', STAGE)
    shutil.copytree(ROOT / 'assets', STAGE / 'assets')
    # Qt e Python do CI são ferramentas de build, não entram no pacote.
    os.environ['QT_QPA_PLATFORM'] = 'offscreen'
    from PySide6.QtWidgets import QApplication
    from PySide6.QtGui import QIcon
    qt = QApplication([])
    pix = QIcon(str(STAGE / 'assets' / 'logo.svg')).pixmap(256, 256)
    if pix.isNull() or not pix.save(str(STAGE / 'VicDownload.ico'), 'ICO'):
        raise RuntimeError('Não foi possível gerar o ícone.')
    # Compila apenas o launcher próprio com .NET Framework do Windows, sem redistribuir o runtime.
    compiler = Path(os.environ['WINDIR']) / 'Microsoft.NET' / 'Framework64' / 'v4.0.30319' / 'csc.exe'
    subprocess.run([str(compiler), '/nologo', '/target:winexe', '/optimize+', '/codepage:65001',
                    '/r:System.Windows.Forms.dll', '/r:System.Drawing.dll',
                    '/win32icon:' + str(STAGE / 'VicDownload.ico'),
                    '/out:' + str(STAGE / 'VicDownload.exe'),
                    str(ROOT / 'installer' / 'Launcher.cs')], check=True)
    files = []
    allowed = {'.py', '.bat', '.txt', '.md', '.svg', '.ico', '.png', '.jpg', '.jpeg', '.json'}
    for path in sorted(STAGE.rglob('*')):
        if path.is_file():
            if path.name not in ('LICENSE', 'VicDownload.exe') and path.suffix.lower() not in allowed:
                raise RuntimeError(f'Arquivo inesperado no MSI: {path}')
            files.append({'path': path.relative_to(STAGE).as_posix(),
                          'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
    (STAGE / 'package-inventory.json').write_text(json.dumps(
        {'bundled_third_party_runtimes': False, 'files': files}, indent=2), encoding='utf-8')
    print(f'Payload: {len(files)} arquivos; sem runtimes de terceiros.')

if __name__ == '__main__':
    main()
