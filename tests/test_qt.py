"""Interface real Qt, dados e downloads simulados; sem rede."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import tempfile
import time
import unittest
from unittest.mock import patch
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtTest import QTest
from app import App, STYLE, ASSETS
from storage import LocalStore


class QtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt = QApplication.instance() or QApplication([])
        cls.qt.setStyle('Fusion')
        cls.qt.setStyleSheet(STYLE.replace('CHEVRON', (ASSETS / 'chevron.svg').as_posix()).replace('CHECK', (ASSETS / 'check.svg').as_posix()))

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = LocalStore(self.tmp.name)
        self.store.save_preferences({'mode': 'MP4', 'quality': '1080p', 'fps': 'Automático', 'folder': self.tmp.name})
        self.store.save_app_preferences({'notify': False, 'open_folder': False})
        self.window = App(self.store, check_environment=False)
        self.window.show()
        self.qt.processEvents()
        self.addCleanup(self.window.deleteLater)

    def tearDown(self):
        self.window.busy = False
        self.window.dep_busy = False
        self.window.close()
        self.qt.processEvents()

    def wait_for(self, predicate):
        deadline = time.monotonic() + 5
        while not predicate() and time.monotonic() < deadline:
            QTest.qWait(30)
        self.assertTrue(predicate())

    def test_navigation_and_formats(self):
        w = self.window
        for width in (960, 1000, 1100, 1440):
            w.resize(width, 760)
            for index in range(4):
                QTest.mouseClick(w.nav.button(index), Qt.MouseButton.LeftButton)
                self.qt.processEvents()
                self.assertEqual(w.pages.currentIndex(), index)
                self.assertLessEqual(w.width(), width + 2)
        w.navigate(0)
        QTest.mouseClick(w.formats.button(1), Qt.MouseButton.LeftButton)
        self.assertFalse(w.fps.isEnabled())
        self.assertTrue(w.audio.isEnabled())
        w.audio.setCurrentText('320 kbps')
        self.assertEqual(self.store.preferences()['quality'], '320 kbps')
        QTest.mouseClick(w.formats.button(0), Qt.MouseButton.LeftButton)
        self.assertEqual(w.res.currentText(), '1080p')
        w.default_mode.setCurrentText('MP3')
        self.assertEqual(w.mode(), 'MP3')

    @patch('app.preview', return_value={'title':'Teste de prévia','channel':'Canal','duration':'02:00','thumbnail':''})
    @patch('app.missing_dependencies', return_value=[])
    def test_preview_download_and_history(self, _, fake_preview):
        w = self.window
        w.url.setText('https://youtu.be/abcdefghijk')
        self.wait_for(lambda: w.preview_title.text() == 'Teste de prévia')
        fake_preview.assert_called_once()
        def fake_download(url, folder, mode, quality, emit, **kwargs):
            emit('stream', 'video')
            emit('progress', (.5, '5 MB / 10 MB', '1 MB/s', '00:05'))
            kwargs['metadata_callback']({'channel':'Canal','duration':'02:00','size':1024})
            emit('done', 'Teste de prévia')
        with patch('app.download', side_effect=fake_download):
            QTest.mouseClick(w.start_button, Qt.MouseButton.LeftButton)
            self.wait_for(lambda: w.badge.text() == 'CONCLUÍDO')
        self.assertEqual(w.progress.value(), 100)
        self.assertEqual(self.store.history()[0]['channel'], 'Canal')
        self.assertEqual(w.start_button.text(), 'Novo download')
        self.assertEqual(w.cancel_button.text(), 'Ver histórico')
        QTest.mouseClick(w.cancel_button, Qt.MouseButton.LeftButton)
        self.assertEqual(w.pages.currentIndex(), 1)
        self.assertEqual(w.table.rowCount(), 1)
        w.search.setText('não existe')
        self.assertEqual(w.table.rowCount(), 0)
        w.search.setText('Canal')
        self.assertEqual(w.table.rowCount(), 1)
        w.set_history_filter('MP3')
        self.assertEqual(w.table.rowCount(), 0)
        w.set_history_filter('Todos')
        with patch.object(QMessageBox, 'question', return_value=QMessageBox.StandardButton.Yes):
            w.clear_history()
        self.assertEqual(self.store.history(), [])

    def test_cancel_state(self):
        w = self.window
        w.set_busy(True)
        QTest.mouseClick(w.cancel_button, Qt.MouseButton.LeftButton)
        self.assertTrue(w.cancel_event.is_set())
        w.events.put(('cancelled', None))
        w.process_events()
        self.assertFalse(w.busy)
        self.assertEqual(w.badge.text(), 'CANCELADO')
        self.assertEqual(w.start_button.text(), 'Recomeçar')
        QTest.mouseClick(w.cancel_button, Qt.MouseButton.LeftButton)
        self.assertEqual(w.badge.text(), 'EM ESPERA')

    @patch('app.versions', return_value={'Python':'3.12','FFmpeg':'7','FFprobe':'7','Deno':'2','yt-dlp':'2026.01.01'})
    def test_dependency_check(self, _):
        w = self.window
        w.check_dependencies()
        self.wait_for(lambda: not w.dep_busy)
        self.assertEqual(w.dep_labels['Deno'][0].text(), '2')
        self.assertEqual(w.dep_heading.text(), 'Tudo pronto para baixar.')
