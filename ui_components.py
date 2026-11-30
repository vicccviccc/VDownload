"""Componentes responsivos e animações leves da interface Qt."""
from PySide6.QtCore import Qt, QSize, QRectF, QEvent, QPropertyAnimation, QVariantAnimation, QEasingCurve
from PySide6.QtGui import QColor, QPainter, QFontMetrics
from PySide6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QBoxLayout, QScrollArea,
                               QSizePolicy, QLabel, QPushButton, QCheckBox, QProgressBar,
                               QGraphicsOpacityEffect)


def reduced_motion():
    app = QApplication.instance()
    return bool(app and app.property('reduceMotion'))


class ResponsivePage(QScrollArea):
    """Limita a área de trabalho e adapta colunas sem esticar o conteúdo."""
    MAX_WIDTH = 1360

    def __init__(self, body):
        super().__init__()
        self.body = body
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setFrameShape(QScrollArea.Shape.NoFrame)
        self.host = QWidget()
        outer = QVBoxLayout(self.host)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        body.setMaximumWidth(self.MAX_WIDTH)
        body.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        outer.addWidget(body, 0, Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        outer.addStretch(1)
        self.setWidget(self.host)
        self._last_size = None
        self.viewport().installEventFilter(self)

    def eventFilter(self, watched, event):
        if watched is self.viewport() and event.type() == QEvent.Type.Resize:
            self.adapt()
        return super().eventFilter(watched, event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.adapt()

    def showEvent(self, event):
        super().showEvent(event)
        self.adapt()

    def adapt(self):
        width = max(1, min(self.MAX_WIDTH, self.viewport().width()))
        height = self.viewport().height()
        if (width, height) == self._last_size:
            return
        self._last_size = (width, height)
        # Espaço externo uniforme entre abas em monitores mais altos.
        top = max(0, min(80, (height - 760) // 3))
        self.host.layout().setContentsMargins(0, top, 0, 0)
        margin = 32 if width >= 800 else 20 if width >= 620 else 14
        self.body.layout().setContentsMargins(margin, 28, margin, 24)
        # Fixed to available logical width, not physical display pixels.
        self.body.setFixedWidth(width)
        inner = max(1, width - 2 * margin)
        for config in self.body.adaptive_rows:
            layout, breakpoint = config[:2]
            vertical = inner < breakpoint
            layout.setDirection(QBoxLayout.Direction.TopToBottom if vertical
                                else QBoxLayout.Direction.LeftToRight)
            layout.setAlignment(Qt.AlignmentFlag.AlignTop)
            if len(config) == 3:
                side = config[2]
                side.setMinimumWidth(0)
                side_width = 320 if inner >= 1000 else 292
                side.setMaximumWidth(16777215 if vertical else side_width)
                if not vertical:
                    side.setMinimumWidth(side_width)
        self.body.layout().invalidate()
        self.host.layout().invalidate()
        self.host.updateGeometry()


class ElidedLabel(QLabel):
    """Texto de metadados em uma linha, com título completo no tooltip."""
    def __init__(self, text, size=12, bold=False, role=None):
        super().__init__()
        self.setTextFormat(Qt.TextFormat.PlainText)
        if role:
            self.setObjectName(role)
        self.setStyleSheet(f'font-size: {size}px; font-weight: {600 if bold else 400};')
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.setFixedHeight(size + 8)
        self.setText(text)

    def setText(self, text):
        super().setText(text)
        self.setToolTip(text)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setFont(self.font())
        painter.setPen(self.palette().windowText().color())
        text = self.fontMetrics().elidedText(self.text(), Qt.TextElideMode.ElideRight, self.width())
        painter.drawText(self.rect(), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, text)


class MotionButton(QPushButton):
    """Realce animado sem alterar a geometria nem interceptar cliques."""
    def __init__(self, text):
        super().__init__(text)
        self._hover = 0.0
        self._motion = QVariantAnimation(self)
        self._motion.setDuration(150)
        self._motion.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._motion.valueChanged.connect(self._apply_hover)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def _apply_hover(self, value):
        self._hover = float(value)
        self.update()

    def _animate(self, target):
        self._motion.stop()
        if reduced_motion():
            self._apply_hover(target)
            return
        self._motion.setStartValue(self._hover)
        self._motion.setEndValue(float(target))
        self._motion.start()

    def enterEvent(self, event):
        super().enterEvent(event)
        self._animate(1.0)

    def leaveEvent(self, event):
        super().leaveEvent(event)
        self._animate(0.0)

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.isEnabled() and self._hover > 0:
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(190, 166, 255, round(24 * self._hover)))
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 7, 7)


class ToggleSwitch(QCheckBox):
    """Interruptor com movimento do indicador e comportamento de QCheckBox."""
    def __init__(self, text):
        super().__init__(text)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self._position = 0.0
        self._animation = QVariantAnimation(self)
        self._animation.setDuration(170)
        self._animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._animation.valueChanged.connect(self._set_position)
        self.toggled.connect(self._animate_toggle)

    def hitButton(self, pos):
        return self.rect().contains(pos)

    def sizeHint(self):
        return QSize(self.fontMetrics().horizontalAdvance(self.text()) + 48, 28)

    def minimumSizeHint(self):
        return QSize(48, 28)

    def _set_position(self, value):
        self._position = float(value)
        self.update()

    def _animate_toggle(self, checked):
        self._animation.stop()
        target = float(checked)
        if reduced_motion() or not self.isVisible():
            self._set_position(target)
        else:
            self._animation.setStartValue(self._position)
            self._animation.setEndValue(target)
            self._animation.start()

    def paintEvent(self, event):
        # Sincroniza inclusive mudanças feitas com QSignalBlocker.
        if self._animation.state() != QVariantAnimation.State.Running:
            self._position = float(self.isChecked())
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        t = self._position
        a, b = (52, 53, 67), (190, 166, 255)
        painter.setBrush(QColor(*(round(x+(y-x)*t) for x,y in zip(a,b))))
        track = QRectF(0, (self.height()-18)/2, 34, 18)
        painter.drawRoundedRect(track, 9, 9)
        painter.setBrush(QColor('#15161c') if t > .5 else QColor('#a6a6b8'))
        painter.drawEllipse(QRectF(3 + 16*t, track.y()+3, 12, 12))
        painter.setPen(QColor('#a6a6b8') if self.isEnabled() else QColor('#777784'))
        painter.setFont(self.font())
        painter.drawText(QRectF(44, 0, max(0,self.width()-44), self.height()),
                         Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                         self.fontMetrics().elidedText(self.text(), Qt.TextElideMode.ElideRight, max(0,self.width()-44)))
        if self.hasFocus():
            painter.setPen(QColor('#bea6ff'))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(0, 0, -1, -1), 5, 5)


class SmoothProgressBar(QProgressBar):
    def __init__(self):
        super().__init__()
        self._target = 0
        self._animation = QPropertyAnimation(self, b'value', self)
        self._animation.setDuration(180)
        self._animation.setEasingCurve(QEasingCurve.Type.OutCubic)

    def setRange(self, minimum, maximum):
        if (minimum, maximum) != (self.minimum(), self.maximum()):
            self._animation.stop()
        super().setRange(minimum, maximum)

    def setValue(self, value):
        # Chamadas explícitas (reset, conclusão e cancelamento) são imediatas.
        self._animation.stop()
        self._target = int(value)
        super().setValue(value)

    def animate_to(self, value):
        value = int(value)
        if reduced_motion() or self.maximum() == 0 or value < self.value():
            self.setValue(value)
            return
        if self._animation.state() == QPropertyAnimation.State.Running and self._target == value:
            return
        self._animation.stop()
        self._target = value
        self._animation.setStartValue(max(0, self.value()))
        self._animation.setEndValue(value)
        self._animation.start()

    def finish_motion(self):
        if self._animation.state() == QPropertyAnimation.State.Running:
            self.setValue(self._target)


class FadeTransition:
    """Fade curto de entrada; não move widgets nem bloqueia interação."""
    def __init__(self, parent):
        self.animation = QPropertyAnimation(parent)
        self.animation.setPropertyName(b'opacity')
        self.animation.setDuration(180)
        self.animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.animation.finished.connect(self.stop)
        self.widget = None

    def play(self, widget):
        self.stop()
        if reduced_motion():
            return
        self.widget = widget
        effect = QGraphicsOpacityEffect(widget)
        effect.setOpacity(.70)
        widget.setGraphicsEffect(effect)
        self.animation.setTargetObject(effect)
        self.animation.setStartValue(.70)
        self.animation.setEndValue(1.0)
        self.animation.start()

    def stop(self):
        self.animation.stop()
        self.animation.setTargetObject(None)
        if self.widget is not None:
            widget, self.widget = self.widget, None
            widget.setGraphicsEffect(None)
