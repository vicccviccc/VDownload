"""Capturas de QA da interface real, usando apenas dados fictícios."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import sys
from pathlib import Path
import tempfile
import base64
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PySide6.QtCore import QByteArray, QBuffer, QIODevice
from PySide6.QtGui import QFontInfo, QFontDatabase
from PySide6.QtWidgets import QApplication
from app import App, configure_application
from storage import LocalStore


def main():
    qt = QApplication([])
    configure_application(qt)
    print('Fonte selecionada:', qt.font().family(), 'fonte real:', QFontInfo(qt.font()).family(), 'familias:', ', '.join(QFontDatabase.families()[:20]), flush=True)
    out = Path('ui-captures')
    out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        store = LocalStore(tmp)
        store.save_preferences({'mode':'MP4', 'quality':'1080p','fps':'Automático','folder':tmp})
        store.record('Vídeo demonstrativo', 'youtu.be/abcdefghijk', 'MP4', '1080p', tmp, {'channel':'Canal de teste','duration':'12:48','size':248*1024*1024}, '60 FPS')
        store.record('Áudio demonstrativo', 'youtu.be/12345678901', 'MP3', '192 kbps', tmp, {'channel':'Canal de teste','duration':'04:32','size':10*1024*1024})
        w = App(store, check_environment=False)
        w.resize(1100,760)
        w.show()
        w.events.put(('deps', {'Python':'3.12','FFmpeg':'7.1','FFprobe':'7.1','Deno':'2.2','yt-dlp':'Teste'}))
        w.process_events()
        for i, name in enumerate(('download','historico','configuracoes','sobre')):
            w.nav.button(i).setChecked(True)
            w.navigate(i)
            qt.processEvents()
            pixmap = w.grab()
            if not pixmap.save(str(out / (name + '.png'))):
                raise RuntimeError('Falha ao salvar captura')
            # Miniatura de inspeção em log, somente dados de teste.
            buf = QBuffer()
            buf.open(QIODevice.OpenModeFlag.WriteOnly)
            pixmap.scaledToWidth(800).save(buf, 'JPEG', 55)
            print('UI_CAPTURE:' + name + ':' + base64.b64encode(bytes(buf.data())).decode('ascii'), flush=True)
            buf.close()
        w.close()


if __name__ == '__main__':
    main()
