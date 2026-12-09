# -*- coding: utf-8 -*-
"""Golden Dragon desktop companion for Cantaloupe App (RUN84)."""
from __future__ import annotations

import math
import random
import time

from PySide6.QtCore import Qt, QTimer, QPoint, QPointF, QRect, Signal
from PySide6.QtGui import (
    QColor, QLinearGradient, QRadialGradient, QPainter, QPainterPath,
    QPen, QBrush, QRegion, QTransform,
)
from PySide6.QtWidgets import (
    QApplication, QWidget, QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QSlider, QSpinBox, QPushButton, QDialogButtonBox,
)


class DragonSizeDialog(QDialog):
    """Compact size picker; values are applied live while the dialog is open."""

    def __init__(self, current_size: int, parent=None, on_change=None):
        super().__init__(parent)
        self.setWindowTitle("Kích thước Kim Long")
        self.setModal(True)
        self.setMinimumWidth(330)
        self._on_change = on_change
        self._initial = max(10, min(500, int(current_size)))

        root = QVBoxLayout(self)
        title = QLabel("Điều chỉnh kích thước rồng")
        title.setStyleSheet("font-size: 15px; font-weight: 700; color: #80601d;")
        root.addWidget(title)

        self.value_label = QLabel(f"{self._initial} × {self._initial} px")
        self.value_label.setAlignment(Qt.AlignCenter)
        self.value_label.setStyleSheet("font-size: 20px; font-weight: 800; color: #bd861c; padding: 8px;")
        root.addWidget(self.value_label)

        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(10, 500)
        self.slider.setSingleStep(1)
        self.slider.setPageStep(10)
        self.slider.setValue(self._initial)
        root.addWidget(self.slider)

        row = QHBoxLayout()
        row.addWidget(QLabel("Nhập chính xác:"))
        self.spin = QSpinBox()
        self.spin.setRange(10, 500)
        self.spin.setSingleStep(1)
        self.spin.setSuffix(" px")
        self.spin.setValue(self._initial)
        row.addWidget(self.spin)
        root.addLayout(row)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

        self.slider.valueChanged.connect(self._from_slider)
        self.spin.valueChanged.connect(self._from_spin)

    def _apply(self, value: int):
        value = max(10, min(500, int(value)))
        self.value_label.setText(f"{value} × {value} px")
        if self._on_change:
            self._on_change(value)

    def _from_slider(self, value: int):
        self.spin.blockSignals(True)
        self.spin.setValue(value)
        self.spin.blockSignals(False)
        self._apply(value)

    def _from_spin(self, value: int):
        self.slider.blockSignals(True)
        self.slider.setValue(value)
        self.slider.blockSignals(False)
        self._apply(value)


class GoldenDragonPet(QWidget):
    """Transparent, always-on-top animated golden baby dragon desktop pet."""

    BASE_W = 280
    BASE_H = 230

    def __init__(self, size: int = 160):
        super().__init__(None)
        self.setWindowTitle("Cantaloupe · Kim Long")
        self.setWindowFlags(
            Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
            | Qt.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)

        self._size_px = max(10, min(500, int(size)))
        self._scale = self._size_px / 160.0
        self._particles: list[dict] = []
        self._started = time.perf_counter()
        self._last_beat = -1
        self._drag_offset = None
        self._direction = 1
        self._target = QPointF(0, 0)
        self._last_move = time.perf_counter()
        self._set_canvas_size()
        self._update_mask()

        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._animate)
        self._timer.start()
        self._choose_target()

    @property
    def dragon_size(self) -> int:
        return self._size_px

    def _set_canvas_size(self):
        center = self.geometry().center() if self.isVisible() else None
        self._scale = self._size_px / 160.0
        w = max(42, int(self.BASE_W * self._scale))
        h = max(38, int(self.BASE_H * self._scale))
        self.setFixedSize(w, h)
        if center is not None:
            self.move(center.x() - w // 2, center.y() - h // 2)

    def set_dragon_size(self, value: int):
        self._size_px = max(10, min(500, int(value)))
        self._set_canvas_size()
        self._update_mask()
        self.update()

    def _update_mask(self):
        # Restrict mouse hit-testing to the dragon, wings and visible sparkles;
        # transparent corners remain click-through to the Windows desktop.
        scale = self._scale
        direction = self._direction
        region = QRegion()

        def add_ellipse(x, y, w, h):
            if direction < 0:
                x = self.BASE_W - x - w
            rect = QRect(round(x * scale), round(y * scale),
                         max(1, round(w * scale)), max(1, round(h * scale)))
            nonlocal region
            region = region.united(QRegion(rect, QRegion.RegionType.Ellipse))

        add_ellipse(22, 16, 112, 102)
        add_ellipse(146, 16, 112, 102)
        add_ellipse(25, 116, 92, 58)
        add_ellipse(73, 84, 122, 92)
        add_ellipse(151, 42, 96, 91)
        add_ellipse(95, 151, 88, 26)
        for particle in self._particles:
            radius = max(3, int(particle['r'] * 4))
            px = particle['x'] - radius
            if direction < 0:
                px = self.BASE_W - particle['x'] - radius
            rect = QRect(round(px * scale), round((particle['y'] - radius) * scale),
                         max(1, round(radius * 2 * scale)), max(1, round(radius * 2 * scale)))
            region = region.united(QRegion(rect, QRegion.RegionType.Ellipse))
        self.setMask(region)

    def _screen_rect(self) -> QRect:
        screens = QApplication.screens()
        if screens:
            rect = screens[0].geometry()
            for screen in screens[1:]:
                rect = rect.united(screen.geometry())
            return rect
        return QRect(0, 0, 1280, 720)

    def _choose_target(self):
        area = self._screen_rect()
        max_x = max(area.left(), area.right() - self.width())
        max_y = max(area.top(), area.bottom() - self.height())
        self._target = QPointF(
            random.randint(area.left(), max_x),
            random.randint(area.top(), max_y),
        )

    def show_from(self, anchor: QPoint | None = None):
        area = self._screen_rect()
        if anchor is None:
            anchor = QPoint(area.center().x(), area.center().y())
        self.move(anchor.x() - self.width() // 2, anchor.y() - self.height() // 2)
        self.show()
        self.raise_()
        self._choose_target()

    def _spawn_wing_sparkles(self, phase: float):
        # Emit a short glitter burst at the wingbeat's downstroke.
        pulse = math.sin(phase)
        for side in (-1, 1):
            tip_x = 140 + side * (70 + 13 * pulse)
            tip_y = 67 + 16 * pulse
            for _ in range(3):
                self._particles.append({
                    "x": tip_x + random.uniform(-5, 5),
                    "y": tip_y + random.uniform(-2, 4),
                    "vx": random.uniform(-0.55, 0.55),
                    "vy": random.uniform(0.35, 1.35),
                    "life": random.uniform(0.65, 1.0),
                    "max": 1.0,
                    "r": random.uniform(1.1, 2.5),
                })

    def _animate(self):
        now = time.perf_counter()
        elapsed = now - self._started
        phase = elapsed * (2 * math.pi / 0.58)
        beat = int(elapsed / 0.58)
        if beat != self._last_beat:
            self._last_beat = beat
            self._spawn_wing_sparkles(phase)

        dt = min(0.05, max(0.001, now - self._last_move))
        self._last_move = now
        if self.isVisible() and self._drag_offset is None:
            pos = self.pos()
            dx = self._target.x() - pos.x()
            dy = self._target.y() - pos.y()
            distance = math.hypot(dx, dy)
            if distance < max(28, self._size_px * 0.22):
                self._choose_target()
            else:
                speed = max(0.65, min(3.0, self._size_px / 75.0))
                vx = dx / max(1.0, distance) * speed
                vy = dy / max(1.0, distance) * speed
                self.move(round(pos.x() + vx), round(pos.y() + vy))
                if abs(vx) > 0.05:
                    self._direction = 1 if vx >= 0 else -1

        alive = []
        for p in self._particles:
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            p["vy"] += 0.035
            p["life"] -= 0.016
            if p["life"] > 0:
                alive.append(p)
        self._particles = alive[-120:]
        self._update_mask()
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
        painter.translate(self.width() / 2, self.height() / 2)
        painter.scale(self._scale, self._scale)
        painter.translate(-self.BASE_W / 2, -self.BASE_H / 2)

        elapsed = time.perf_counter() - self._started
        phase = elapsed * (2 * math.pi / 0.58)
        flap = math.sin(phase)
        bob = math.sin(elapsed * 2.1) * 3.0

        if self._direction < 0:
            painter.translate(self.BASE_W, 0)
            painter.scale(-1, 1)
        painter.translate(0, bob)

        # Rear wings: translucent champagne-gold membranes with fine veins.
        self._draw_wing(painter, 112, 88, -flap * 24 - 5, False)
        self._draw_wing(painter, 166, 88, flap * 24 + 5, True)

        # Curled tail and tiny feet.
        tail = QPainterPath()
        tail.moveTo(104, 133)
        tail.cubicTo(76, 145, 50, 163, 37, 145)
        tail.cubicTo(25, 128, 47, 116, 59, 130)
        tail.cubicTo(48, 126, 43, 138, 52, 141)
        tail.cubicTo(67, 151, 84, 130, 105, 119)
        tail.closeSubpath()
        tail_grad = QLinearGradient(35, 125, 108, 151)
        tail_grad.setColorAt(0, QColor("#b97712"))
        tail_grad.setColorAt(0.45, QColor("#ffdf79"))
        tail_grad.setColorAt(1, QColor("#d99a24"))
        painter.setPen(QPen(QColor("#a96b12"), 2.0))
        painter.setBrush(tail_grad)
        painter.drawPath(tail)

        # Body.
        body = QPainterPath()
        body.addEllipse(QRectFCompat(76, 91, 112, 78))
        body_grad = QLinearGradient(84, 90, 170, 168)
        body_grad.setColorAt(0, QColor("#fff0a5"))
        body_grad.setColorAt(0.35, QColor("#f7c84e"))
        body_grad.setColorAt(0.72, QColor("#d99620"))
        body_grad.setColorAt(1, QColor("#a96812"))
        painter.setPen(QPen(QColor("#a86c15"), 2.2))
        painter.setBrush(body_grad)
        painter.drawPath(body)

        belly = QPainterPath()
        belly.addEllipse(QRectFCompat(107, 116, 67, 48))
        belly_grad = QLinearGradient(110, 117, 164, 165)
        belly_grad.setColorAt(0, QColor("#fff9d8"))
        belly_grad.setColorAt(0.6, QColor("#f8e6a7"))
        belly_grad.setColorAt(1, QColor("#dfb65e"))
        painter.setPen(QPen(QColor(180, 128, 40, 150), 1.2))
        painter.setBrush(belly_grad)
        painter.drawPath(belly)
        painter.setPen(QPen(QColor(196, 147, 58, 130), 1.0))
        for y in (132, 144, 155):
            painter.drawLine(119, y, 160, y)

        # Head and muzzle.
        head = QPainterPath()
        head.addEllipse(QRectFCompat(157, 48, 83, 78))
        head_grad = QRadialGradient(188, 70, 65, 178, 60)
        head_grad.setColorAt(0, QColor("#fff6bd"))
        head_grad.setColorAt(0.42, QColor("#f7cf5b"))
        head_grad.setColorAt(1, QColor("#bd7b17"))
        painter.setPen(QPen(QColor("#9f6512"), 2.2))
        painter.setBrush(head_grad)
        painter.drawPath(head)

        muzzle = QPainterPath()
        muzzle.addEllipse(QRectFCompat(202, 88, 45, 28))
        painter.setPen(QPen(QColor("#bd811e"), 1.4))
        painter.setBrush(QColor("#ffe6a0"))
        painter.drawPath(muzzle)

        # Horns.
        self._draw_horn(painter, 174, 57, -1)
        self._draw_horn(painter, 218, 58, 1)

        # Eyes with glossy highlights.
        for x in (183, 216):
            painter.setPen(QPen(QColor("#74400d"), 1.3))
            painter.setBrush(QColor("#55300f"))
            painter.drawEllipse(QRectFCompat(x - 6, 76, 13, 19))
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor("#fffdf2"))
            painter.drawEllipse(QRectFCompat(x - 3, 79, 4.5, 5.5))
            painter.setBrush(QColor("#e99a64"))
            painter.drawEllipse(QRectFCompat(x - 11, 98, 9, 5))
        painter.setPen(QPen(QColor("#8e5514"), 1.5))
        painter.drawPoint(235, 103)
        painter.drawArc(QRectFCompat(218, 103, 17, 12), 205 * 16, 120 * 16)

        # Tiny feet.
        foot_grad = QLinearGradient(0, 154, 0, 179)
        foot_grad.setColorAt(0, QColor("#f7d15f"))
        foot_grad.setColorAt(1, QColor("#b97a1c"))
        painter.setPen(QPen(QColor("#a96c15"), 1.4))
        painter.setBrush(foot_grad)
        painter.drawEllipse(QRectFCompat(100, 154, 28, 18))
        painter.drawEllipse(QRectFCompat(153, 154, 28, 18))

        # Soft metallic highlight on forehead and body.
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(255, 255, 226, 145))
        painter.drawEllipse(QRectFCompat(173, 57, 23, 8))
        painter.drawEllipse(QRectFCompat(96, 103, 35, 8))

        # Falling gold dust; each burst is synchronized with the wingbeat.
        for p in self._particles:
            alpha = max(0, min(255, int(235 * p["life"] / p["max"])))
            radius = p["r"]
            glow = QRadialGradient(p["x"], p["y"], radius * 3)
            glow.setColorAt(0, QColor(255, 246, 183, alpha))
            glow.setColorAt(0.45, QColor(255, 196, 54, alpha))
            glow.setColorAt(1, QColor(255, 171, 25, 0))
            painter.setPen(Qt.NoPen)
            painter.setBrush(glow)
            painter.drawEllipse(QRectFCompat(p["x"] - radius * 3, p["y"] - radius * 3,
                                              radius * 6, radius * 6))
            painter.setPen(QPen(QColor(255, 248, 202, alpha), 1.2))
            painter.drawLine(QPointF(p["x"] - radius, p["y"]),
                             QPointF(p["x"] + radius, p["y"]))
            painter.drawLine(QPointF(p["x"], p["y"] - radius),
                             QPointF(p["x"], p["y"] + radius))

        painter.end()

    def _draw_wing(self, painter: QPainter, x: float, y: float, angle: float, mirror: bool):
        painter.save()
        painter.translate(x, y)
        if mirror:
            painter.scale(-1, 1)
        painter.rotate(angle)
        wing = QPainterPath()
        wing.moveTo(0, 0)
        wing.cubicTo(-18, -37, -49, -86, -91, -75)
        wing.cubicTo(-85, -42, -58, -12, -5, 13)
        wing.cubicTo(-43, -7, -57, -2, -68, 10)
        wing.cubicTo(-40, 19, -16, 15, 0, 0)
        wing.closeSubpath()
        grad = QLinearGradient(-35, -75, -8, 18)
        grad.setColorAt(0, QColor(255, 248, 198, 172))
        grad.setColorAt(0.45, QColor(245, 190, 72, 118))
        grad.setColorAt(1, QColor(191, 125, 26, 76))
        painter.setPen(QPen(QColor(174, 117, 35, 175), 1.5))
        painter.setBrush(grad)
        painter.drawPath(wing)

        vein_pen = QPen(QColor(255, 244, 190, 190), 1.2)
        painter.setPen(vein_pen)
        for end in ((-84, -68), (-68, -40), (-48, -17), (-22, 5)):
            vein = QPainterPath()
            vein.moveTo(0, 0)
            vein.quadTo(-24, -28, end[0], end[1])
            painter.drawPath(vein)
        painter.restore()

    def _draw_horn(self, painter: QPainter, x: float, y: float, direction: int):
        horn = QPainterPath()
        horn.moveTo(x, y + 10)
        horn.cubicTo(x - 8 * direction, y - 8, x + 5 * direction, y - 21, x + 12 * direction, y - 24)
        horn.cubicTo(x + 8 * direction, y - 8, x + 13 * direction, y + 2, x + 8 * direction, y + 13)
        horn.closeSubpath()
        grad = QLinearGradient(x, y - 20, x + 10 * direction, y + 10)
        grad.setColorAt(0, QColor("#fff4bf"))
        grad.setColorAt(0.55, QColor("#e6ad37"))
        grad.setColorAt(1, QColor("#9e6415"))
        painter.setPen(QPen(QColor("#9d6518"), 1.4))
        painter.setBrush(grad)
        painter.drawPath(horn)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()
        else:
            event.ignore()

    def mouseMoveEvent(self, event):
        if self._drag_offset is not None and event.buttons() & Qt.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag_offset = None
            self._choose_target()
            event.accept()

    def closeEvent(self, event):
        self._timer.stop()
        event.accept()


def QRectFCompat(x, y, w, h):
    """Create QRectF without making it part of the public module API."""
    from PySide6.QtCore import QRectF
    return QRectF(float(x), float(y), float(w), float(h))
