"""Inicializador do pacote MSI: sem console e sem alterar o PATH do sistema."""
import os
import sys
import shutil
import subprocess
import threading
import traceback
from pathlib import Path
from queue import Queue, Empty

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QDialog, QLabel, QVBoxLayout, QProgressBar, QMessageBox
from app import App, configure_application
from storage import data_dir

PACKAGES = (('FFmpeg e FFprobe', 'Gyan.FFmpeg', ('ffmpeg', 'ffprobe')),
            ('Deno', 'DenoLand.Deno', ('deno',)))


def refresh_path():
    import winreg
    entries = [os.environ.get('PATH', '')]
    for root, key in ((winreg.HKEY_LOCAL_MACHINE, r'SYSTEM\CurrentControlSet\Control\Session Manager\Environment'),
                      (winreg.HKEY_CURRENT_USER, r'Environment')):
        try:
            with winreg.OpenKey(root, key) as handle:
                value, _ = winreg.QueryValueEx(handle, 'Path')
                entries.append(os.path.expandvars(value))
        except OSError:
            pass
    entries.append(str(Path(os.environ.get('LOCALAPPDATA', '')) / 'Microsoft' / 'WinGet' / 'Links'))
    os.environ['PATH'] = ';'.join(dict.fromkeys(p for group in entries for p in group.split(';') if p))


def pending_tools():
    return [(name, package) for name, package, commands in PACKAGES
            if any(not shutil.which(command) for command in commands)]


def install_tools(winget, pending, events):
    failures = []
    for name, package in pending:
        events.put(('status', 'Instalando ' + name + ' pelo WinGet…'))
        try:
            result = subprocess.run([winget, 'install', '--id', package, '--exact',
                                     '--source', 'winget', '--accept-source-agreements',
                                     '--accept-package-agreements', '--disable-interactivity'],
                                    capture_output=True, text=True, errors='replace',
                                    timeout=900, creationflags=subprocess.CREATE_NO_WINDOW)
            if result.returncode:
                failures.append(f'{name}: código {result.returncode}\n{(result.stderr or result.stdout)[-1000:]}')
        except (OSError, subprocess.SubprocessError) as exc:
            failures.append(f'{name}: {exc}')
    refresh_path()
    events.put(('done', failures))


def offer_tools(parent):
    refresh_path()
    pending = pending_tools()
    if not pending:
        return
    winget = shutil.which('winget.exe')
    if not winget:
        QMessageBox.information(parent, 'Dependências', 'Instale o App Installer (WinGet) pela Microsoft Store ou instale FFmpeg e Deno manualmente. O VicDownload pode abrir mesmo assim.')
        return
    names = ', '.join(name for name, _ in pending)
    if QMessageBox.question(parent, 'Preparar VicDownload',
        'Faltam: ' + names + '.\n\nDeseja instalar essas ferramentas pelos seus pacotes oficiais do WinGet? A instalação pode solicitar permissões do Windows. Nenhuma configuração de segurança será alterada.') != QMessageBox.StandardButton.Yes:
        return

    class ProgressDialog(QDialog):
        def reject(self):
            # Não fecha enquanto o gerenciador de pacotes estiver instalando.
            if self.finished_install:
                super().reject()

    dialog = ProgressDialog(parent)
    dialog.finished_install = False
    dialog.setWindowTitle('Preparar VicDownload')
    dialog.setMinimumWidth(420)
    layout = QVBoxLayout(dialog)
    status = QLabel('Preparando…')
    status.setWordWrap(True)
    layout.addWidget(status)
    progress = QProgressBar()
    progress.setRange(0, 0)
    layout.addWidget(progress)
    events = Queue()
    result = []
    timer = QTimer(dialog)

    def poll():
        try:
            while True:
                kind, value = events.get_nowait()
                if kind == 'status':
                    status.setText(value)
                else:
                    result.extend(value)
                    dialog.finished_install = True
                    timer.stop()
                    dialog.accept()
                    return
        except Empty:
            pass

    timer.timeout.connect(poll)
    threading.Thread(target=install_tools, args=(winget, pending, events), daemon=True).start()
    timer.start(100)
    dialog.exec()
    refresh_path()
    still_missing = pending_tools()
    if result or still_missing:
        detail = '\n'.join(result) + '\n' + ', '.join(name for name, _ in still_missing)
        QMessageBox.warning(parent, 'Dependências', 'Algumas ferramentas podem precisar de instalação manual ou de uma nova sessão do Windows.\n' + detail[:1800])


def main():
    os.environ['VICDOWNLOAD_MSI'] = '1'
    qt = QApplication(sys.argv)
    configure_application(qt)
    window = App(check_environment=False)
    window.show()
    def prepare():
        offer_tools(window)
        window.check_dependencies()
    QTimer.singleShot(0, prepare)
    return qt.exec()


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception:
        detail = traceback.format_exc()
        try:
            folder = data_dir()
            folder.mkdir(parents=True, exist_ok=True)
            (folder / 'startup-error.log').write_text(detail, encoding='utf-8')
        except OSError:
            pass
        qt = QApplication.instance() or QApplication([])
        QMessageBox.critical(None, 'VicDownload', 'Falha ao abrir o aplicativo.\n' + detail[-1500:])
        sys.exit(1)
