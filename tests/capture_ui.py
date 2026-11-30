"""Capturas de QA da interface real, usando apenas dados fictícios."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import sys
from pathlib import Path
import tempfile
import base64
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PySide6.QtCore import QByteArray, QBuffer, QIODevice
from PySide6.QtGui import QFontInfo, QFontDatabase, QPixmap, QColor
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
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
        sample = QPixmap(122, 68)
        sample.fill(QColor('#45405c'))
        w.thumbnail.setPixmap(sample)
        w.preview_title.setText('Um título longo de vídeo para testar a prévia sem deformar o cartão')
        w.preview_detail.setText('Canal de teste • 12:48 • YouTube')
        for width, height in ((1100,760), (1920,1000), (854,560)):
            w.resize(width, height)
            for i, name in enumerate(('download','historico','configuracoes','sobre')):
                w.nav.button(i).setChecked(True)
                w.navigate(i)
                QTest.qWait(240)
                pixmap = w.grab()
                stem = f'{width}x{height}-{name}'
                if not pixmap.save(str(out / (stem + '.png'))):
                    raise RuntimeError('Falha ao salvar captura')
                if width == 1920 or (width == 854 and name == 'download'):
                    buf = QBuffer()
                    buf.open(QIODevice.OpenModeFlag.WriteOnly)
                    pixmap.scaledToWidth(1000).save(buf, 'JPEG', 65)
                    print('UI_CAPTURE:' + stem + ':' + base64.b64encode(bytes(buf.data())).decode('ascii'), flush=True)
                    buf.close()
        w.close()


if __name__ == '__main__':
    main()
