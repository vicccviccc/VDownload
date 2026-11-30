"""Regressões de geometria em todas as abas e diferentes escalas Qt."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import tempfile
import unittest
from PySide6.QtCore import Qt, QPoint
from PySide6.QtWidgets import QApplication, QBoxLayout, QPushButton, QComboBox, QLineEdit
from PySide6.QtTest import QTest
from app import App, configure_application
from storage import LocalStore


class LayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt = QApplication.instance() or QApplication([])
        configure_application(cls.qt)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = LocalStore(self.tmp.name)
        self.store.save_app_preferences({'notify': False})
        for i in range(8):
            self.store.record('Vídeo de teste ' + str(i), 'youtu.be/abcdefghijk', 'MP4',
                              '1080p', self.tmp.name, {'channel': 'Canal de teste', 'size': 1024})
        self.w = App(self.store, check_environment=False)
        self.w.show()
        self.qt.processEvents()

    def tearDown(self):
        self.w.close()
        self.w.deleteLater()
        self.qt.processEvents()

    def test_resolution_matrix(self):
        w = self.w
        scale = float(os.environ.get('QT_SCALE_FACTOR', '1'))
        resolutions = [(1280,720), (1366,768), (1920,1080), (2560,1440), (3840,2160)]
        for physical_w, physical_h in resolutions:
            width = int(physical_w / scale)
            height = int(physical_h / scale) - 40
            if width < w.minimumWidth() or height < w.minimumHeight():
                continue
            w.resize(width, height)
            for index in range(4):
                w.navigate(index)
                QTest.qWait(210)
                page = w.pages.currentWidget()
                body = w.page_bodies[index]
                with self.subTest(resolution=(physical_w, physical_h), scale=scale, page=index):
                    self.assertEqual(w.width(), width)
                    self.assertEqual(w.height(), height)
                    self.assertEqual(w.sidebar.height(), w.centralWidget().height())
                    self.assertLess(w.nav.button(0).mapTo(w.sidebar, QPoint(0, 0)).y(), 180)
                    self.assertLessEqual(body.width(), min(page.MAX_WIDTH, page.viewport().width()) + 1)
                    self.assertEqual(page.horizontalScrollBar().maximum(), 0)
                    self.assertGreater(body.width(), 400)
                    for control in (body.findChildren(QPushButton) + body.findChildren(QComboBox) + body.findChildren(QLineEdit)):
                        if not control.isVisibleTo(body):
                            continue
                        origin = control.mapTo(body, QPoint(0, 0))
                        self.assertGreaterEqual(origin.x(), 0, control.text() if isinstance(control, QPushButton) else str(control))
                        self.assertLessEqual(origin.x() + control.width(), body.width() + 1)
                    if index == 0:
                        self.assertEqual(w.preview_card.height(), 104)
                        thumb = w.thumbnail.mapTo(w.preview_card, QPoint(0, 0))
                        self.assertLessEqual(abs(thumb.y() + w.thumbnail.height()/2 - w.preview_card.height()/2), 2)
                        self.assertLess(w.download_note.height(), 240)
                        self.assertLessEqual(w.activity_card.width(), 320 if body.width() >= 864 else body.width())
                        self.assertLess(w.download_form.height(), 780)
                        self.assertLessEqual(w.start_button.width(), page.MAX_WIDTH)
                    if index == 1:
                        self.assertLessEqual(w.table.height(), 520)
                    # A última ação fica alcançável por rolagem, mesmo em 720p.
                    if page.verticalScrollBar().maximum():
                        page.verticalScrollBar().setValue(page.verticalScrollBar().maximum())
                        self.qt.processEvents()
                        self.assertGreaterEqual(page.verticalScrollBar().value(), 1)
                        page.verticalScrollBar().setValue(0)
            print(f'OK_LAYOUT {physical_w}x{physical_h} escala={scale} janela={width}x{height}', flush=True)

    def test_preview_long_title_does_not_resize(self):
        w = self.w
        w.resize(1920, 1000)
        w.navigate(0)
        QTest.qWait(220)
        before = w.preview_card.height()
        title = 'Um título extremamente longo ' * 50
        w.preview_title.setText(title)
        w.preview_detail.setText('Canal muito longo ' * 30)
        QTest.qWait(50)
        self.assertEqual(w.preview_card.height(), before)
        self.assertEqual(w.preview_title.toolTip(), title)
        self.assertEqual(w.preview_title.text(), title)

    def test_motion_and_reduced_motion(self):
        w = self.w
        w.navigate(1)
        self.assertIsNotNone(w.page_bodies[1].graphicsEffect())
        w.navigate(2)
        w.navigate(3)
        QTest.qWait(240)
        for body in w.page_bodies:
            self.assertIsNone(body.graphicsEffect())
        w.progress.setRange(0, 100)
        w.progress.setValue(0)
        w.progress.animate_to(70)
        QTest.qWait(230)
        self.assertEqual(w.progress.value(), 70)
        w.progress.animate_to(90)
        w.progress.setValue(100)
        QTest.qWait(230)
        self.assertEqual(w.progress.value(), 100)
        w.reduce_motion.setChecked(True)
        self.assertTrue(self.store.app_preferences()['reduce_motion'])
        w.navigate(0)
        self.assertIsNone(w.page_bodies[0].graphicsEffect())
        w.progress.animate_to(20)
        self.assertEqual(w.progress.value(), 20)
