"""VicDownload 3.0 — interface Qt e integração com o motor local."""
import sys
import os
import queue
import threading
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen
import base64

from PySide6.QtCore import Qt, QTimer, QSize, QUrl, QSignalBlocker, QByteArray, QBuffer, QIODevice
from PySide6.QtGui import QIcon, QPixmap, QDesktopServices, QFont, QFontDatabase
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFrame, QLabel, QLineEdit, QPushButton,
    QComboBox, QCheckBox, QProgressBar, QStackedWidget, QHBoxLayout, QVBoxLayout,
    QGridLayout, QFileDialog, QMessageBox, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QSystemTrayIcon, QScrollArea, QButtonGroup, QSizePolicy, QBoxLayout,
)
from downloader import (VIDEO_QUALITIES, AUDIO_QUALITIES, FPS_OPTIONS,
                        youtube_url, missing_dependencies, download, preview,
                        friendly_error, human_size, DownloadCancelled)
from storage import LocalStore, filter_history, history_stats
from clipboard_watch import ClipboardWatcher
from dependencies import versions, update_ytdlp
from ui_components import ResponsivePage, ElidedLabel, MotionButton, SmoothProgressBar, FadeTransition, ToggleSwitch

ASSETS = Path(__file__).resolve().parent / 'assets'
VERSION = '3.0.4'
STYLE = """
QWidget { background: #15161c; color: #f4f2fa; font-size: 12px; }
QLabel { background: transparent; }
QFrame#side { background: #101116; }
QFrame#card { background: #1c1d25; border: 1px solid #2e303b; border-radius: 10px; }
QFrame#field { background: #14151b; border-radius: 8px; }
QFrame#soft { background: #292238; border-radius: 8px; }
QFrame#quiet { background: #20212a; border-radius: 8px; }
QLabel#muted { color: #a6a6b8; }
QLabel#dim { color: #9294a5; }
QLabel#accent { color: #bea6ff; }
QLabel#success { color: #8ed7b0; }
QLabel#attention { color: #f0a2b1; }
QLabel#pink { color: #e8b4ce; }
QPushButton { color: #f4f2fa; background: #24252e; border: 1px solid #2e303b;
 border-radius: 7px; padding: 8px 12px; min-height: 24px; font-weight: 600; }
QPushButton:hover { border-color: #bea6ff; }
QPushButton:pressed { background: #292238; }
QPushButton:focus, QLineEdit:focus, QComboBox:focus, QCheckBox:focus { border: 1px solid #bea6ff; }
QPushButton:disabled { color: #777784; background: #20212a; border-color: #272832; }
QPushButton#primary { color: #15161c; background: #bea6ff; border-color: #bea6ff; }
QPushButton#primary:hover { border-color: #d0c0ff; }
QPushButton#primary:pressed { background: #a58ce8; }
QPushButton#primary:disabled { background: #605477; color: #d0c7df; border-color: #605477; }
QPushButton#nav { background: transparent; border-color: transparent; text-align: left; color: #a6a6b8; padding: 8px 12px; }
QPushButton#nav:checked, QPushButton#segment:checked { background: #292238; color: #bea6ff; border-color: transparent; }
QPushButton#nav:hover, QPushButton#segment:hover { border-color: transparent; }
QPushButton#segment { background: #14151b; border: none; color: #a6a6b8; }
QLineEdit, QComboBox { background: #14151b; border: 1px solid #2e303b; border-radius: 7px;
 color: #f4f2fa; min-height: 36px; padding: 0 10px; }
QLineEdit:disabled, QComboBox:disabled { color: #777784; }
QComboBox::drop-down { border: none; width: 24px; }
QComboBox::down-arrow { image: url(CHEVRON); width: 16px; height: 16px; }
QComboBox QAbstractItemView { background: #1c1d25; color: #f4f2fa; selection-background-color: #292238; }
QProgressBar { background: #34343f; border: none; border-radius: 3px; }
QProgressBar::chunk { background: #bea6ff; border-radius: 3px; }
QTableWidget { background: #1c1d25; border: none; gridline-color: #2e303b; selection-background-color: #292238; }
QHeaderView::section { color: #a6a6b8; background: #14151b; padding: 10px; border: none; font-size: 10px; }
QCheckBox { background: transparent; spacing: 10px; color: #a6a6b8; }
QCheckBox::indicator { width: 16px; height: 16px; border: 1px solid #9294a5; border-radius: 4px; background: #14151b; }
QCheckBox::indicator:checked { background: #bea6ff; border-color: #bea6ff; image: url(CHECK); }
QScrollArea { border: none; background: transparent; }
QScrollBar:vertical { background: #15161c; width: 8px; }
QScrollBar::handle:vertical { background: #44434f; border-radius: 4px; min-height: 24px; }
"""


def icon(name):
    if name == 'logo':
        installed = ASSETS.parent / 'VicDownload.ico'
        if installed.is_file():
            return QIcon(str(installed))
    return QIcon(str(ASSETS / (name + '.svg')))


def label(text='', size=12, bold=False, role=None, wrap=False):
    obj = QLabel(text)
    obj.setTextFormat(Qt.TextFormat.PlainText)
    if role:
        obj.setObjectName(role)
    obj.setStyleSheet(f'font-size: {size}px; font-weight: {600 if bold else 400};')
    obj.setWordWrap(wrap)
    obj.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
    return obj


def button(text, callback=None, role=None, icon_name=None):
    obj = MotionButton(text)
    if role:
        obj.setObjectName(role)
    if icon_name:
        obj.setIcon(icon(icon_name))
        obj.setIconSize(QSize(17, 17))
    if callback:
        obj.clicked.connect(callback)
    return obj


def panel(role='card', margin=20, spacing=12):
    obj = QFrame()
    obj.setObjectName(role)
    layout = QVBoxLayout(obj)
    layout.setContentsMargins(margin, margin, margin, margin)
    layout.setSpacing(spacing)
    obj.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
    return obj, layout


def combo(items, current):
    obj = QComboBox()
    obj.addItems(items)
    obj.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
    obj.setMinimumContentsLength(5)
    obj.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
    obj.setCurrentText(current)
    return obj


def field(layout, title, widget):
    layout.addWidget(label(title, 11, role='muted'))
    layout.addWidget(widget)


def row():
    obj = QHBoxLayout()
    obj.setSpacing(12)
    return obj


def thumb_bytes(url):
    # Apenas miniaturas do YouTube, com limite de tamanho e tempo.
    parsed = urlsplit(url)
    if parsed.scheme != 'https' or parsed.hostname not in ('i.ytimg.com', 'i9.ytimg.com', 'img.youtube.com'):
        return b''
    try:
        with urlopen(url, timeout=8) as response:
            target = urlsplit(response.geturl())
            if target.scheme != 'https' or target.hostname not in ('i.ytimg.com', 'i9.ytimg.com', 'img.youtube.com'):
                return b''
            data = response.read(2_000_001)
            return data if len(data) <= 2_000_000 else b''
    except (OSError, ValueError):
        return b''


class App(QMainWindow):
    def __init__(self, store=None, check_environment=True):
        super().__init__()
        self.setWindowTitle('VicDownload')
        self.setWindowIcon(icon('logo'))
        self.resize(1100, 760)
        self.setMinimumSize(760, 480)
        self.store = store if store is not None else LocalStore()
        self.prefs = self.store.preferences()
        self.extra = self.store.app_preferences()
        QApplication.instance().setProperty('reduceMotion', self.extra.get('reduce_motion', False))
        if self.prefs['mode'] == 'MP4':
            self.extra['video_quality'] = self.prefs['quality']
        else:
            self.extra['audio_quality'] = self.prefs['quality']
        self.busy = False
        self.terminal_state = None
        self.dep_busy = False
        self.preview_running = False
        self.preview_pending = False
        self.preview_generation = 0
        self.preview_url = None
        self.preview_thumb = ''
        self.events = queue.Queue()
        self.cancel_event = threading.Event()
        self.watcher = ClipboardWatcher()
        self.active = None
        self.download_metadata = {}
        self.history_limit = 4
        self.history_mode = 'Todos'
        self.synchronizing = False
        self.tray = QSystemTrayIcon(icon('logo'), self)
        self.tray.setToolTip('VicDownload')
        self.build()
        self.preview_timer = QTimer(self)
        self.preview_timer.setSingleShot(True)
        self.preview_timer.timeout.connect(self.start_preview)
        self.event_timer = QTimer(self)
        self.event_timer.timeout.connect(self.process_events)
        self.event_timer.start(60)
        self.clipboard_timer = QTimer(self)
        self.clipboard_timer.timeout.connect(self.poll_clipboard)
        self.clipboard_timer.start(900)
        if check_environment:
            QTimer.singleShot(0, self.check_dependencies)

    def build(self):
        root = QWidget()
        self.setCentralWidget(root)
        shell = QHBoxLayout(root)
        shell.setContentsMargins(0, 0, 0, 0)
        shell.setSpacing(0)
        side, nav = panel('side', 14, 8)
        self.sidebar = side
        side.setFixedWidth(184)
        side.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        brand = row()
        logo = QLabel()
        logo.setPixmap(icon('logo').pixmap(30, 30))
        logo.setFixedSize(30, 30)
        brand.addWidget(logo)
        brand.addWidget(label('VicDownload', 17, True))
        nav.addSpacing(12)
        nav.addLayout(brand)
        nav.addWidget(label('SEU CONTEÚDO. OFFLINE.', 9, True, 'dim'))
        nav.addSpacing(18)
        self.nav = QButtonGroup(self)
        self.nav.setExclusive(True)
        for index, (title, glyph) in enumerate((('Novo download', 'plus'), ('Histórico', 'history'),
                                               ('Configurações', 'settings'), ('Sobre', 'info'))):
            b = button(title, role='nav', icon_name=glyph)
            b.setCheckable(True)
            b.setFixedHeight(40)
            self.nav.addButton(b, index)
            nav.addWidget(b)
        nav.addStretch()
        privacy, pl = panel('quiet', 12, 5)
        pl.addWidget(label('✓ Processamento local', 10, True))
        pl.addWidget(label('Sem conta. Sem distrações.', 10, role='dim', wrap=True))
        nav.addWidget(privacy)
        nav.addWidget(label('v' + VERSION + ' · VicDownload', 10, role='dim'))
        shell.addWidget(side)
        self.pages = QStackedWidget()
        shell.addWidget(self.pages, 1)
        self.page_bodies = [self.download_page(), self.history_page(), self.settings_page(), self.about_page()]
        for body in self.page_bodies:
            self.pages.addWidget(ResponsivePage(body))
        self.page_transition = FadeTransition(self)
        self.nav.idClicked.connect(self.navigate)
        self.nav.button(0).setChecked(True)
        self.navigate(0)
        self.apply_options()

    def page(self, title, subtitle):
        body = QWidget()
        layout = QVBoxLayout(body)
        layout.setContentsMargins(32, 28, 32, 24)
        layout.setSpacing(18)
        body.setProperty('responsive', True)
        body.adaptive_rows = []
        layout.addWidget(label(title, 26, True, wrap=True))
        layout.addWidget(label(subtitle, 12, role='muted'))
        return body, layout

    def download_page(self):
        body, layout = self.page('Novo download', 'Um link. A melhor versão do seu conteúdo.')
        cols = row()
        cols.setSpacing(24)
        form, fl = panel(spacing=12)
        self.download_form = form
        field_label = row()
        field_label.addWidget(label('LINK DO VÍDEO', 10, True, 'muted'))
        field_label.addStretch()
        field_label.addWidget(label('Ctrl + V', 10, role='dim'))
        fl.addLayout(field_label)
        link = row()
        self.url = QLineEdit()
        self.url.setPlaceholderText('Cole o link do YouTube aqui')
        self.url.setAccessibleName('Link do vídeo')
        self.url.textChanged.connect(self.schedule_preview)
        self.url.returnPressed.connect(self.start)
        link.addWidget(self.url, 1)
        self.paste_button = button('Colar', self.paste, icon_name='clip')
        link.addWidget(self.paste_button)
        fl.addLayout(link)
        preview_card, pv = panel('field', 10, 6)
        preview_card.setFixedHeight(104)
        self.preview_card = preview_card
        pr = row()
        pr.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        self.thumbnail = label('Sem prévia', 10, role='dim', wrap=True)
        self.thumbnail.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.thumbnail.setFixedSize(122, 68)
        self.thumbnail.setStyleSheet('background:#24252e;border-radius:5px;color:#9294a5;font-size:10px;')
        pr.addWidget(self.thumbnail, 0, Qt.AlignmentFlag.AlignVCenter)
        texts = QVBoxLayout()
        texts.setSpacing(4)
        texts.addWidget(label('PRÉ-VISUALIZAÇÃO', 10, True, 'dim'))
        self.preview_title = ElidedLabel('Seu próximo vídeo começa aqui', 12, True)
        self.preview_detail = ElidedLabel('Título, canal e duração após colar o link.', 10, role='muted')
        texts.addWidget(self.preview_title)
        texts.addWidget(self.preview_detail)
        texts.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        pr.addLayout(texts, 1)
        pv.addLayout(pr)
        fl.addWidget(preview_card)
        fr = row()
        self.formats = QButtonGroup(self)
        self.formats.setExclusive(True)
        for mode in ('MP4', 'MP3'):
            b = button(mode, role='segment')
            b.setCheckable(True)
            b.setFixedWidth(88)
            self.formats.addButton(b, 0 if mode == 'MP4' else 1)
            fr.addWidget(b)
        self.format_text = label('Vídeo + áudio', 12, True, wrap=True)
        fr.addWidget(self.format_text, 1)
        body.adaptive_rows.append((fr, 510))
        self.formats.idClicked.connect(self.change_format)
        fl.addLayout(fr)
        opts = row()
        self.res = combo(VIDEO_QUALITIES, self.extra['video_quality'])
        self.fps = combo(FPS_OPTIONS, self.prefs['fps'])
        self.audio = combo(AUDIO_QUALITIES, self.extra['audio_quality'])
        for name, widget in [('Resolução', self.res), ('Quadros por segundo', self.fps), ('Áudio', self.audio)]:
            col = QVBoxLayout()
            col.setSpacing(6)
            field(col, name, widget)
            opts.addLayout(col, 1)
            widget.currentTextChanged.connect(self.save_options)
        fl.addLayout(opts)
        body.adaptive_rows.append((opts, 510))
        fl.addWidget(label('Salvar em', 11, role='muted'))
        self.folder = QLineEdit(self.prefs['folder'])
        self.folder.setReadOnly(True)
        dest = row()
        dest.addWidget(self.folder, 1)
        self.folder_button = button('Alterar', self.choose_folder, icon_name='folder')
        dest.addWidget(self.folder_button)
        fl.addLayout(dest)
        self.auto = ToggleSwitch('Baixar novos links copiados')
        self.auto.toggled.connect(self.toggle_auto)
        fl.addWidget(self.auto)
        actions = row()
        self.start_button = button('Baixar agora', self.primary_action, 'primary')
        self.cancel_button = button('Cancelar', self.secondary_action)
        self.cancel_button.setEnabled(False)
        self.start_button.setFixedHeight(42)
        self.cancel_button.setFixedHeight(42)
        actions.addWidget(self.start_button, 3)
        actions.addWidget(self.cancel_button, 1)
        fl.addLayout(actions)
        cols.addWidget(form, 1)
        right_widget = QWidget()
        right_widget.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        right = QVBoxLayout(right_widget)
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(16)
        progress, progress_layout = panel(spacing=14)
        self.activity_card = progress
        heading = row()
        heading.addWidget(label('Atividade', 13, True))
        heading.addStretch()
        self.badge = label('EM ESPERA', 10, role='dim')
        heading.addWidget(self.badge)
        progress_layout.addLayout(heading)
        self.status = label('Pronto quando você estiver.', 20, True, wrap=True)
        self.details = label('Cole um link e escolha como salvar.', 11, role='muted', wrap=True)
        progress_layout.addWidget(self.status)
        progress_layout.addWidget(self.details)
        progress_layout.addSpacing(12)
        pct = row()
        self.stage_label = label('Aguardando download', 10, role='dim', wrap=True)
        self.percent = label('0%', 11, True, 'accent')
        pct.addWidget(self.stage_label, 1)
        pct.addWidget(self.percent)
        progress_layout.addLayout(pct)
        self.progress = SmoothProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(5)
        progress_layout.addWidget(self.progress)
        metrics = row()
        self.metrics = []
        for title in ('Tamanho', 'Velocidade', 'Restante'):
            cell = QVBoxLayout()
            metric = label('—', 11, True, wrap=True)
            cell.addWidget(metric)
            cell.addWidget(label(title, 10, role='dim'))
            metrics.addLayout(cell, 1)
            self.metrics.append(metric)
        progress_layout.addSpacing(8)
        progress_layout.addLayout(metrics)
        self.stage = label('Nenhuma tarefa em andamento', 10, role='muted', wrap=True)
        progress_layout.addWidget(self.stage)
        progress_layout.addWidget(button('Abrir pasta de destino', self.open_folder, icon_name='folder'))
        right.addWidget(progress)
        note, nl = panel('quiet', 18, 8)
        self.download_note = note
        glyph = QLabel()
        glyph.setPixmap(icon('spark').pixmap(20, 20))
        nl.addWidget(glyph)
        nl.addWidget(label('Seu conteúdo, no seu ritmo.', 13, True, wrap=True))
        nl.addWidget(label('Salve apenas conteúdos que você tem permissão para baixar. Seus arquivos ficam no seu computador.', 11, role='muted', wrap=True))
        right.addWidget(note)
        cols.addWidget(right_widget)
        body.adaptive_rows.append((cols, 800, right_widget))
        layout.addLayout(cols)
        self.footer = label('Verificando dependências…', 10, role='dim')
        layout.addWidget(self.footer)
        layout.addStretch()
        return body

    def history_page(self):
        body, layout = self.page('Seu histórico', 'Reencontre o que você já salvou.')
        stats = row()
        self.stats = []
        for title in ('Downloads concluídos', 'Tamanho registrado', 'Seu formato mais usado'):
            card, cl = panel(margin=18, spacing=5)
            value = label('—', 23, True, 'accent')
            self.stats.append(value)
            cl.addWidget(value)
            cl.addWidget(label(title, 11, role='muted', wrap=True))
            stats.addWidget(card, 1)
        layout.addLayout(stats)
        body.adaptive_rows.append((stats, 530))
        table_card, tl = panel(margin=12)
        table_card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        controls = row()
        filter_row = row()
        self.filters = QButtonGroup(self)
        self.filters.setExclusive(True)
        for index, (title, value) in enumerate((('Todos', 'Todos'), ('Vídeos', 'MP4'), ('Áudios', 'MP3'))):
            b = button(title, role='segment')
            b.setCheckable(True)
            self.filters.addButton(b, index)
            b.clicked.connect(lambda checked=False, m=value: self.set_history_filter(m))
            filter_row.addWidget(b, 1)
        controls.addLayout(filter_row)
        self.filters.button(0).setChecked(True)
        self.search = QLineEdit()
        self.search.setPlaceholderText('Buscar título ou canal')
        self.search.textChanged.connect(lambda _: self.reset_history())
        search_row = row()
        search_row.addWidget(self.search, 1)
        search_row.addWidget(button('Limpar histórico', self.clear_history))
        controls.addLayout(search_row, 1)
        body.adaptive_rows.append((controls, 750))
        tl.addLayout(controls)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(['ARQUIVO', 'FORMATO', 'QUALIDADE', 'DATA', ''])
        self.table.verticalHeader().hide()
        self.table.setShowGrid(False)
        self.table.setWordWrap(False)
        self.table.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.table.setMinimumHeight(160)
        self.table.setMaximumHeight(520)
        self.table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.table.setIconSize(QSize(62, 36))
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for i, width in enumerate((65, 112, 108, 75), 1):
            self.table.setColumnWidth(i, width)
        tl.addWidget(self.table, 1)
        self.empty = label('Espaço para novas descobertas. Seu histórico está vazio.', 14, True, 'muted', True)
        self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty.setMinimumHeight(110)
        tl.addWidget(self.empty)
        layout.addWidget(table_card)
        bottom = row()
        self.history_count = label('', 11, role='dim')
        bottom.addWidget(self.history_count, 1)
        self.more = button('Ver mais arquivos', self.more_history)
        bottom.addWidget(self.more)
        layout.addLayout(bottom)
        layout.addStretch()
        return body

    def settings_page(self):
        body, layout = self.page('Configurações', 'Seu fluxo, do seu jeito.')
        columns = row()
        columns.setSpacing(20)
        left = QVBoxLayout()
        defaults, dl = panel(spacing=9)
        dl.addWidget(label('Padrões de download', 15, True))
        self.default_folder = QLineEdit(self.prefs['folder'])
        self.default_folder.setReadOnly(True)
        folder_row = row()
        folder_row.addWidget(self.default_folder, 1)
        self.default_folder_button = button('Alterar', self.choose_folder, icon_name='folder')
        folder_row.addWidget(self.default_folder_button)
        dl.addWidget(label('Pasta padrão', 11, role='muted'))
        dl.addLayout(folder_row)
        grid = QGridLayout()
        grid.setSpacing(8)
        self.default_mode = combo(['MP4', 'MP3'], self.prefs['mode'])
        self.default_res = combo(VIDEO_QUALITIES, self.extra['video_quality'])
        self.default_fps = combo(FPS_OPTIONS, self.prefs['fps'])
        self.default_audio = combo(AUDIO_QUALITIES, self.extra['audio_quality'])
        for i, (title, widget) in enumerate((('Formato', self.default_mode), ('Resolução', self.default_res),
                                             ('FPS', self.default_fps), ('Áudio', self.default_audio))):
            col = QVBoxLayout()
            field(col, title, widget)
            grid.addLayout(col, i // 2, i % 2)
            widget.currentTextChanged.connect(self.apply_defaults)
        dl.addLayout(grid)
        left.addWidget(defaults)
        prefs, pref = panel(spacing=10)
        pref.addWidget(label('Preferências do aplicativo', 15, True))
        self.default_auto = ToggleSwitch('Baixar novos links copiados')
        self.default_auto.toggled.connect(self.toggle_auto)
        pref.addWidget(self.default_auto)
        pref.addWidget(label('Desativado por padrão em cada sessão.', 10, role='dim'))
        self.notify = ToggleSwitch('Avisar quando concluir')
        self.notify.setChecked(self.extra['notify'])
        self.notify.toggled.connect(self.save_extra)
        pref.addWidget(self.notify)
        self.open_on_done = ToggleSwitch('Abrir pasta ao concluir')
        self.open_on_done.setChecked(self.extra['open_folder'])
        self.open_on_done.toggled.connect(self.save_extra)
        pref.addWidget(self.open_on_done)
        self.reduce_motion = ToggleSwitch('Reduzir animações')
        self.reduce_motion.setChecked(self.extra.get('reduce_motion', False))
        self.reduce_motion.toggled.connect(self.save_extra)
        pref.addWidget(self.reduce_motion)
        appearance = row()
        appearance.addWidget(label('Aparência', 11, role='muted'), 1)
        appearance.addWidget(label('Escuro · Violeta', 11, role='accent'))
        pref.addLayout(appearance)
        left.addWidget(prefs)
        left.setAlignment(Qt.AlignmentFlag.AlignTop)
        columns.addLayout(left, 6)
        right = QVBoxLayout()
        dep, dep_l = panel(spacing=10)
        self.dep_heading = label('Verificando o ambiente…', 15, True, wrap=True)
        dep_l.addWidget(self.dep_heading)
        dep_l.addWidget(label('Dependências · versões instaladas', 10, role='dim'))
        self.dep_labels = {}
        for name in ('Python', 'FFmpeg', 'FFprobe', 'Deno', 'yt-dlp'):
            box, bl = panel('field', 10, 3)
            line = row()
            line.addWidget(label(name, 12, True))
            version = label('—', 10, role='muted', wrap=True)
            line.addWidget(version, 1)
            status = label('—', 10, role='dim')
            line.addWidget(status)
            bl.addLayout(line)
            self.dep_labels[name] = (version, status)
            dep_l.addWidget(box)
        self.check_button = button('Verificar dependências', self.check_dependencies)
        self.update_button = button('Atualizar pelo MSI' if os.environ.get('VICDOWNLOAD_MSI') == '1' else 'Atualizar yt-dlp', self.update_dependencies)
        dep_l.addWidget(self.check_button)
        dep_l.addWidget(self.update_button)
        right.addWidget(dep)
        note, nl = panel('soft', 18, 8)
        nl.addWidget(label('Menos ajustes. Mais liberdade.', 13, True))
        nl.addWidget(label('FFmpeg, FFprobe e Deno: use o instalador BAT ou o gerenciador de pacotes do sistema. A atualização do yt-dlp é opcional e exige confirmação.', 11, role='muted', wrap=True))
        right.addWidget(note)
        right.setAlignment(Qt.AlignmentFlag.AlignTop)
        columns.addLayout(right, 5)
        body.adaptive_rows.append((columns, 740))
        layout.addLayout(columns)
        layout.addWidget(label('As alterações são salvas localmente no computador.', 10, role='dim', wrap=True))
        layout.addStretch()
        return body

    def about_page(self):
        body, layout = self.page('Feito para ficar com você.', 'Simples por fora. Potente por dentro.')
        card, cl = panel(margin=32)
        brand = row()
        logo = QLabel()
        logo.setPixmap(icon('about_logo').pixmap(112, 112))
        logo.setFixedSize(112, 112)
        brand.addWidget(logo)
        text = QVBoxLayout()
        text.addWidget(label('VicDownload', 34, True))
        text.addWidget(label('Seu conteúdo. Onde você quiser.', 18, role='accent', wrap=True))
        text.addWidget(label('Vídeos e áudios do YouTube, salvos com clareza e controle. Uma experiência desktop direta, sem contas e sem distrações.', 13, role='muted', wrap=True))
        text.addWidget(label('Versão ' + VERSION, 11, role='dim'))
        brand.addLayout(text, 1)
        cl.addLayout(brand)
        body.adaptive_rows.append((brand, 500))
        layout.addWidget(card)
        cols = row()
        for title, lines in [('Projetado para desktop', ['Python + PySide6 para a interface', 'yt-dlp para extração e download', 'FFmpeg e FFprobe para processamento']),
                             ('Novidades da versão', ['Pré-visualização e histórico pesquisável', 'Detecção opcional de links copiados', 'Preferências e dependências assistidas'])]:
            box, bl = panel()
            bl.addWidget(label(title, 15, True))
            for line in lines:
                bl.addWidget(label('✓  ' + line, 12, role='muted', wrap=True))
            cols.addWidget(box, 1)
        body.adaptive_rows.append((cols, 620))
        layout.addLayout(cols)
        note, nl = panel('soft', 16, 6)
        nl.addWidget(label('Liberdade com responsabilidade.', 12, True))
        nl.addWidget(label('Baixe apenas conteúdos próprios, autorizados ou de uso permitido. Respeite os direitos autorais e os termos da plataforma.', 11, role='muted', wrap=True))
        layout.addWidget(note)
        layout.addStretch()
        return body

    def navigate(self, index):
        changed = self.pages.currentIndex() != index
        if changed:
            self.page_transition.stop()
        self.pages.setCurrentIndex(index)
        if index == 1:
            self.refresh_history()
        if changed and self.isVisible():
            self.page_transition.play(self.page_bodies[index])

    def mode(self):
        return 'MP4' if self.formats.checkedId() != 1 else 'MP3'

    def apply_options(self):
        self.synchronizing = True
        self.formats.button(1 if self.prefs['mode'] == 'MP3' else 0).setChecked(True)
        self.sync_widgets()
        self.synchronizing = False

    def sync_widgets(self):
        mode = self.mode()
        self.format_text.setText('Vídeo + áudio\nCompatível com seus dispositivos.' if mode == 'MP4'
                                 else 'Áudio apenas\nSua trilha, mais leve.')
        self.res.setEnabled(not self.busy and mode == 'MP4')
        self.fps.setEnabled(not self.busy and mode == 'MP4')
        self.audio.setEnabled(not self.busy and mode == 'MP3')
        for widget, value in ((self.default_mode, mode), (self.default_res, self.res.currentText()),
                              (self.default_fps, self.fps.currentText()), (self.default_audio, self.audio.currentText())):
            with QSignalBlocker(widget):
                widget.setCurrentText(value)
        self.default_res.setEnabled(not self.busy and mode == 'MP4')
        self.default_fps.setEnabled(not self.busy and mode == 'MP4')
        self.default_audio.setEnabled(not self.busy and mode == 'MP3')

    def change_format(self, _=None):
        self.sync_widgets()
        self.save_options()

    def apply_defaults(self, _=None):
        if self.synchronizing or self.busy:
            return
        self.synchronizing = True
        self.formats.button(1 if self.default_mode.currentText() == 'MP3' else 0).setChecked(True)
        for widget, source in ((self.res, self.default_res), (self.fps, self.default_fps), (self.audio, self.default_audio)):
            widget.setCurrentText(source.currentText())
        self.synchronizing = False
        self.change_format()

    def save_options(self, _=None):
        if self.synchronizing:
            return
        self.extra.update(video_quality=self.res.currentText(), audio_quality=self.audio.currentText())
        self.prefs = {'mode': self.mode(), 'quality': self.audio.currentText() if self.mode() == 'MP3' else self.res.currentText(),
                      'fps': self.fps.currentText(), 'folder': self.folder.text()}
        if not self.store.save_preferences(self.prefs) or not self.store.save_app_preferences(self.extra):
            self.footer.setText('Não foi possível salvar as preferências.')
        self.sync_widgets()

    def save_extra(self, _=None):
        self.extra.update(notify=self.notify.isChecked(), open_folder=self.open_on_done.isChecked(),
                          reduce_motion=self.reduce_motion.isChecked())
        QApplication.instance().setProperty('reduceMotion', self.extra['reduce_motion'])
        if self.extra['reduce_motion']:
            self.page_transition.stop()
            self.progress.finish_motion()
        if not self.store.save_app_preferences(self.extra):
            self.footer.setText('Não foi possível salvar as preferências.')

    def choose_folder(self):
        if self.busy:
            return
        selected = QFileDialog.getExistingDirectory(self, 'Onde vamos salvar?', self.folder.text())
        if selected:
            self.folder.setText(selected)
            self.default_folder.setText(selected)
            self.save_options()

    def open_folder(self):
        folder = Path(self.folder.text())
        if not folder.is_dir() or not QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder))):
            QMessageBox.warning(self, 'Pasta de destino', 'Não foi possível abrir a pasta.')

    def paste(self):
        self.url.setText(QApplication.clipboard().text().strip())

    def toggle_auto(self, checked):
        if checked and not (self.auto.isChecked() and self.default_auto.isChecked()):
            checked = QMessageBox.question(self, 'Downloads automáticos',
                      'Novos links copiados serão baixados com as opções atuais. Ative somente para conteúdo autorizado. Continuar?') == QMessageBox.StandardButton.Yes
        for widget in (self.auto, self.default_auto):
            with QSignalBlocker(widget):
                widget.setChecked(checked)
        self.watcher.reset(QApplication.clipboard().text() if checked else None)

    def poll_clipboard(self):
        if self.auto.isChecked():
            url = self.watcher.observe(QApplication.clipboard().text(), busy=self.busy or self.dep_busy)
            if url:
                self.url.setText(url)
                self.start()

    def schedule_preview(self, _=None):
        self.preview_generation += 1
        self.preview_pending = False
        self.preview_url = None
        self.terminal_state = None
        if not self.busy:
            self.start_button.setText('Baixar agora')
            self.cancel_button.setText('Cancelar')
            self.cancel_button.setEnabled(False)
        self.preview_thumb = ''
        self.thumbnail.clear()
        self.thumbnail.setText('Sem prévia')
        if self.busy:
            return
        self.preview_timer.stop()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.percent.setText('0%')
        self.stage_label.setText('Aguardando download')
        self.stage.setText('Nenhuma tarefa em andamento')
        for metric in self.metrics:
            metric.setText('—')
        try:
            youtube_url(self.url.text())
        except ValueError:
            self.preview_title.setText('Seu próximo vídeo começa aqui')
            self.preview_detail.setText('Cole um link válido do YouTube.')
            self.set_status('EM ESPERA', 'Pronto quando você estiver.', 'Cole um link e escolha como salvar.')
            return
        self.preview_title.setText('Carregando informações…')
        self.preview_detail.setText('Aguarde a verificação do link.')
        self.preview_timer.start(500)

    def start_preview(self):
        if self.busy:
            return
        if self.dep_busy:
            self.preview_pending = True
            return
        if self.preview_running:
            self.preview_pending = True
            return
        try:
            url = youtube_url(self.url.text())
        except ValueError:
            return
        token = self.preview_generation
        self.preview_running = True
        self.set_status('ANALISANDO', 'Conhecendo seu vídeo…', 'Buscando título e informações disponíveis.')
        def work():
            try:
                info = preview(url)
                data = thumb_bytes(info['thumbnail'])
                self.events.put(('preview', (token, url, info, data)))
            except Exception as exc:
                self.events.put(('preview_error', (token, friendly_error(exc))))
        threading.Thread(target=work, daemon=True).start()

    def set_status(self, badge, title, detail):
        self.badge.setText(badge)
        self.status.setText(title)
        self.details.setText(detail)

    def set_busy(self, value):
        self.busy = value
        for widget in (self.url, self.paste_button, self.folder_button, self.default_folder_button,
                       self.default_mode, self.start_button, *self.formats.buttons()):
            widget.setEnabled(not value)
        self.cancel_button.setEnabled(value)
        self.cancel_button.setText('Cancelar')
        self.start_button.setText('Baixando…' if value else 'Baixar agora')
        self.update_button.setEnabled(not value and not self.dep_busy)
        self.sync_widgets()

    def primary_action(self):
        if self.terminal_state == 'done' and not self.busy:
            self.reset_download()
        else:
            self.start()

    def secondary_action(self):
        if self.busy:
            self.cancel()
        elif self.terminal_state == 'done':
            self.navigate(1)
            self.nav.button(1).setChecked(True)
        elif self.terminal_state in ('cancelled', 'error'):
            self.reset_download()

    def reset_download(self):
        if self.busy:
            return
        self.url.clear()
        self.schedule_preview()
        self.url.setFocus()

    def start(self):
        if self.busy or self.dep_busy:
            return
        try:
            url = youtube_url(self.url.text())
            if not Path(self.folder.text()).is_dir() or not os.access(self.folder.text(), os.W_OK):
                raise ValueError('Escolha uma pasta de destino válida e gravável.')
        except ValueError as exc:
            QMessageBox.warning(self, 'Novo download', str(exc))
            return
        missing = missing_dependencies()
        if missing:
            QMessageBox.warning(self, 'Dependências pendentes', '\n'.join(missing))
            self.navigate(2)
            self.nav.button(2).setChecked(True)
            return
        self.preview_timer.stop()
        self.preview_generation += 1
        self.preview_pending = False
        self.cancel_event.clear()
        self.download_metadata = {'thumbnail': self.preview_thumb} if self.preview_url == url else {}
        self.active = (url, self.folder.text(), self.mode(),
                       self.audio.currentText() if self.mode() == 'MP3' else self.res.currentText(), self.fps.currentText())
        self.terminal_state = None
        self.set_busy(True)
        self.progress.setRange(0, 0)
        self.percent.setText('—')
        for metric in self.metrics:
            metric.setText('—')
        self.set_status('BAIXANDO', 'O mundo vem com você.', 'Preparando o download.')
        self.stage_label.setText('Download em andamento')
        self.stage.setText('Buscando informações…')
        self.footer.setText('Download em andamento · Não feche o aplicativo')
        self.navigate(0)
        self.nav.button(0).setChecked(True)
        threading.Thread(target=self.worker, args=self.active, daemon=True).start()

    def worker(self, url, folder, mode, quality, fps):
        try:
            download(url, folder, mode, quality, fps=fps, cancel_event=self.cancel_event,
                     emit=lambda k, d: self.events.put((k, d)),
                     metadata_callback=lambda data: self.events.put(('metadata', data)))
        except DownloadCancelled:
            self.events.put(('cancelled', None))
        except Exception as exc:
            self.events.put(('cancelled', None) if self.cancel_event.is_set() else ('error', friendly_error(exc)))

    def cancel(self):
        if self.busy:
            self.cancel_event.set()
            self.cancel_button.setEnabled(False)
            self.set_status('CANCELANDO', 'Cancelando download…', 'Aguardando a etapa atual terminar.')

    def process_events(self):
        # Limita cada passagem para manter a interface responsiva.
        for _ in range(300):
            try:
                kind, data = self.events.get_nowait()
            except queue.Empty:
                break
            if kind in ('preview', 'preview_error'):
                self.preview_running = False
                if data[0] == self.preview_generation and not self.busy:
                    if kind == 'preview':
                        _, self.preview_url, info, raw = data
                        self.preview_title.setText(info['title'])
                        self.preview_detail.setText(f"{info['channel']} • {info['duration']} • YouTube")
                        pm = QPixmap()
                        if raw and pm.loadFromData(raw):
                            pm = pm.scaled(122, 68, Qt.AspectRatioMode.KeepAspectRatio,
                                           Qt.TransformationMode.SmoothTransformation)
                            self.thumbnail.setPixmap(pm)
                            encoded = QByteArray()
                            buffer = QBuffer(encoded)
                            if buffer.open(QIODevice.OpenModeFlag.WriteOnly) and pm.save(buffer, 'JPEG', 80):
                                self.preview_thumb = base64.b64encode(bytes(encoded)).decode('ascii')
                            buffer.close()
                        self.set_status('PRONTO PARA BAIXAR', 'Tudo certo por aqui.', 'Confira as opções e inicie seu download.')
                    else:
                        self.preview_title.setText('Não foi possível obter a prévia')
                        self.preview_detail.setText(str(data[1])[:240])
                        self.set_status('NÃO FOI POSSÍVEL', 'Confira o link.', 'Tente novamente ou altere o endereço.')
                if self.preview_pending and not self.busy:
                    self.preview_pending = False
                    self.start_preview()
                continue
            if kind in ('deps', 'updated', 'deps_error'):
                self.dep_busy = False
                self.check_button.setEnabled(True)
                self.update_button.setEnabled(not self.busy)
                self.start_button.setEnabled(not self.busy)
                if kind == 'deps_error':
                    self.dep_heading.setText('Não foi possível atualizar.')
                    QMessageBox.warning(self, 'Dependências', str(data))
                else:
                    for name, value in data.items():
                        v, status = self.dep_labels[name]
                        v.setText(value or 'Não encontrado')
                        status.setText('Pronto' if value else 'Pendente')
                        status.setStyleSheet('color:' + ('#8ed7b0' if value else '#f0a2b1'))
                    ready = all(data.values())
                    self.dep_heading.setText('Tudo pronto para baixar.' if ready else 'Dependências pendentes.')
                    if not self.busy:
                        self.footer.setText('Dependências prontas' if ready else 'Confira as dependências em Configurações.')
                if kind == 'updated':
                    QMessageBox.information(self, 'Dependências', 'yt-dlp atualizado. Reinicie o VicDownload para carregar a nova versão.')
                if self.preview_pending and not self.busy and not self.preview_running:
                    self.preview_pending = False
                    self.start_preview()
                continue
            if self.cancel_event.is_set() and kind in ('stream', 'stage', 'progress'):
                continue
            if kind == 'metadata':
                self.download_metadata.update(data)
                self.download_metadata.pop('thumbnail_url', None)
            elif kind == 'stream':
                self.stage.setText('Baixando áudio' if data == 'audio' else 'Baixando vídeo')
                self.badge.setText('BAIXANDO')
            elif kind == 'stage':
                self.stage.setText(data)
                if 'FFmpeg' in data:
                    self.set_status('PROCESSANDO', 'O último toque.', 'Processando o arquivo com FFmpeg.')
                    self.stage_label.setText('Finalizando arquivo')
                self.progress.setRange(0, 0)
                self.percent.setText('—')
            elif kind == 'progress':
                fraction, size, speed, eta = data
                self.progress.setRange(0, 100 if fraction is not None else 0)
                if fraction is not None:
                    self.progress.animate_to(round(fraction * 100))
                self.percent.setText(f'{fraction*100:.0f}%' if fraction is not None else '—')
                for widget, value in zip(self.metrics, (size, speed, eta)):
                    widget.setText(value)
            elif kind in ('done', 'error', 'cancelled'):
                self.finish(kind, data)

    def finish(self, kind, data):
        self.set_busy(False)
        self.terminal_state = kind
        self.cancel_button.setEnabled(True)
        self.start_button.setText({'done': 'Novo download', 'cancelled': 'Recomeçar', 'error': 'Tentar novamente'}[kind])
        self.cancel_button.setText({'done': 'Ver histórico', 'cancelled': 'Limpar', 'error': 'Trocar link'}[kind])
        self.progress.setRange(0, 100)
        self.progress.setValue(100 if kind == 'done' else 0)
        self.percent.setText('100%' if kind == 'done' else '—')
        self.metrics[1].setText('—')
        self.metrics[2].setText('—')
        if kind == 'done':
            url, folder, mode, quality, fps = self.active
            saved = self.store.record(data, url, mode, quality, folder, self.download_metadata, fps)
            self.set_status('CONCLUÍDO', 'Pronto. É todo seu.', str(data))
            self.stage_label.setText('Arquivo salvo')
            self.stage.setText('Arquivo salvo' if saved else 'Arquivo salvo; histórico não gravado')
            self.footer.setText('Download concluído')
            self.refresh_history()
            if self.extra['notify'] and QSystemTrayIcon.isSystemTrayAvailable():
                self.tray.show()
                self.tray.showMessage('VicDownload', 'Download concluído: ' + str(data), QSystemTrayIcon.MessageIcon.Information)
            if self.extra['open_folder']:
                self.open_folder()
        elif kind == 'cancelled':
            self.set_status('CANCELADO', 'Você está no controle.', 'Arquivos parciais podem permanecer para retomada.')
            self.stage_label.setText('Interrompido')
            self.stage.setText('Tarefa cancelada pelo usuário')
            self.footer.setText('Download cancelado')
        else:
            self.set_status('NÃO FOI POSSÍVEL', 'Não foi possível baixar.', str(data)[:280])
            self.stage_label.setText('Download não concluído')
            self.stage.setText('Confira o link e tente novamente')
            self.footer.setText('Falha no download')
            self.start_button.setText('Tentar novamente')
            QMessageBox.warning(self, 'Falha no download', str(data))
        self.active = None

    def set_history_filter(self, mode):
        self.history_mode = mode
        self.reset_history()

    def reset_history(self):
        self.history_limit = 4
        self.refresh_history()

    def more_history(self):
        self.history_limit += 4
        self.refresh_history()

    def refresh_history(self):
        entries = self.store.history()
        total, size, fmt = history_stats(entries)
        for widget, value in zip(self.stats, (str(total), human_size(size), fmt)):
            widget.setText(value)
        filtered = filter_history(entries, self.search.text(), self.history_mode)
        shown = filtered[:self.history_limit]
        self.table.setRowCount(len(shown))
        self.table.setFixedHeight(min(520, max(160, 42 + 62 * len(shown))))
        for i, entry in enumerate(shown):
            self.table.setRowHeight(i, 62)
            title = entry['title']
            if entry.get('channel'):
                title += '\n' + entry['channel'] + ' · ' + entry.get('duration', '—')
            quality = entry['quality']
            if entry['mode'] == 'MP4' and entry.get('fps') not in (None, 'Automático'):
                quality += ' · ' + entry['fps']
            quality += '\n' + human_size(entry.get('size'))
            for j, value in enumerate((title, entry['mode'], quality, entry['date'][:16].replace('T', ' '))):
                item = QTableWidgetItem(value)
                item.setToolTip(value)
                self.table.setItem(i, j, item)
            if entry.get('thumbnail'):
                try:
                    pm = QPixmap()
                    if pm.loadFromData(base64.b64decode(entry['thumbnail'], validate=True)):
                        self.table.item(i, 0).setIcon(QIcon(pm))
                except (ValueError, TypeError):
                    pass
            reuse = button('Usar', lambda checked=False, e=entry: self.reuse(e), icon_name='history')
            reuse.setEnabled(not self.busy)
            self.table.setCellWidget(i, 4, reuse)
        self.empty.setVisible(not shown)
        self.table.setVisible(bool(shown))
        self.history_count.setText(f'Exibindo {len(shown)} de {len(filtered)} registros')
        self.more.setEnabled(len(filtered) > len(shown))

    def reuse(self, entry):
        if self.busy:
            return
        self.formats.button(1 if entry['mode'] == 'MP3' else 0).setChecked(True)
        (self.audio if entry['mode'] == 'MP3' else self.res).setCurrentText(entry['quality'])
        if entry.get('fps') in FPS_OPTIONS:
            self.fps.setCurrentText(entry['fps'])
        self.change_format()
        self.url.setText(entry['url'])
        self.navigate(0)
        self.nav.button(0).setChecked(True)
        self.url.setFocus()

    def clear_history(self):
        if QMessageBox.question(self, 'Limpar histórico', 'Remover os registros? Seus arquivos não serão apagados.') == QMessageBox.StandardButton.Yes:
            if self.store.clear_history():
                self.reset_history()
            else:
                QMessageBox.warning(self, 'Histórico', 'Não foi possível limpar o histórico.')

    def check_dependencies(self):
        self.run_dependency_task(False)

    def update_dependencies(self):
        if os.environ.get('VICDOWNLOAD_MSI') == '1':
            QMessageBox.information(self, 'Atualizar VicDownload', 'Nesta instalação, o yt-dlp é atualizado junto com o aplicativo. Instale uma versão mais recente do MSI quando estiver disponível no GitHub. Seu histórico será mantido.')
            return
        if self.busy or self.dep_busy or self.preview_running:
            if self.preview_running:
                QMessageBox.information(self, 'Atualizar yt-dlp', 'Aguarde a prévia terminar antes de atualizar.')
            return
        if QMessageBox.question(self, 'Atualizar yt-dlp',
                                'Atualizar a biblioteca no ambiente Python atual pelo pip? Nenhuma outra ferramenta será alterada.') == QMessageBox.StandardButton.Yes:
            self.run_dependency_task(True)

    def run_dependency_task(self, update):
        if self.dep_busy or (update and self.busy):
            return
        self.dep_busy = True
        self.dep_heading.setText('Atualizando yt-dlp…' if update else 'Verificando o ambiente…')
        self.check_button.setEnabled(False)
        self.update_button.setEnabled(False)
        self.start_button.setEnabled(False)
        def work():
            try:
                self.events.put(('updated' if update else 'deps', update_ytdlp() if update else versions()))
            except Exception as exc:
                self.events.put(('deps_error', str(exc)))
        threading.Thread(target=work, daemon=True).start()

    def closeEvent(self, event):
        if self.busy or self.dep_busy:
            QMessageBox.information(self, 'VicDownload', 'Aguarde a tarefa em andamento terminar antes de fechar.')
            event.ignore()
        else:
            self.page_transition.stop()
            self.progress.finish_motion()
            self.tray.hide()
            event.accept()


def configure_application(qt):
    qt.setApplicationName('VicDownload')
    qt.setWindowIcon(icon('logo'))
    qt.setStyle('Fusion')
    available = set(QFontDatabase.families())
    # Inter é a fonte do Figma; nunca pede uma família inexistente.
    choices = ('Inter', 'Segoe UI', 'Arial', 'Noto Sans', 'DejaVu Sans', 'Liberation Sans')
    family = next((name for name in choices if name in available), None)
    font = QFont(family, 10) if family else QFontDatabase.systemFont(QFontDatabase.SystemFont.GeneralFont)
    qt.setFont(font)
    qt.setStyleSheet(STYLE.replace('CHEVRON', (ASSETS / 'chevron.svg').as_posix()).replace('CHECK', (ASSETS / 'check.svg').as_posix()))


def set_windows_app_id():
    if sys.platform == 'win32':
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('VicDownload.Desktop')


def main():
    set_windows_app_id()
    qt = QApplication(sys.argv)
    configure_application(qt)
    window = App()
    window.show()
    return qt.exec()


if __name__ == '__main__':
    sys.exit(main())
