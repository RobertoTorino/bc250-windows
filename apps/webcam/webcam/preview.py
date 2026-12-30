# SPDX-License-Identifier: GPL-3.0-or-later
"""The camera's picture in the window, through Qt Multimedia (QCamera into a QVideoSink; PyQt6 brings it): Preview
starts the camera in a mode and hands over its frames as pictures, at most 30 a second however fast the mode is, and
says when the camera sends nothing. While the preview runs, other apps can show the camera too, as the camera sends
it.

A Look is how the full-screen picture is shown (zoomed in, moved, black and white) and shown() makes a picture so;
PictureView draws the result, whole and centered on black, and passes a drag and the mouse wheel on. FramedPicture is
the same on a page of the window."""

from __future__ import annotations

import time
from collections.abc import Callable

from PyQt6.QtCore import QObject, QPointF, QRect, QRectF, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import QSizePolicy, QWidget

from bc250_core.theme import muted, ring
from bc250_core.widgets import current_theme

from . import camera
from .modes import Mode

DEVICE_IDS = tuple(f"vid_{camera.VENDOR}&pid_{product}" for product in camera.READY)    # in the webcam's device path
FRAME_GAP_S = 1 / 30                        # the most pictures a second the window draws
SILENT_MS = 4000                            # no frame for this long: the camera sends nothing in this mode, or no more
# The camera sends nothing at all in some modes: every 1080-line mode at 15 fps (1920x1080, 3840x1080, 5148x1088;
# the Bazzite app on a BC-250, 23-10-2026, and USB HD Cam on a ROG XBOX Ally X, 31-10-2026).
NO_PICTURE = ("The camera sends no picture in this mode. Choose another mode or rate. With Full bandwidth, try "
              "Reduced and plug the camera in again.")
ZOOMS = (1.0, 1.5, 2.0, 3.0, 4.0)           # Zoom − and Zoom + go through these
PAN_STEP = 0.1                              # an arrow key moves the picture this much of what shows


class Look:
    """How the picture is shown: *zoom* (ZOOMS), the middle of what shows (*x*, *y*: 0 to 1 of the picture's width
    and height, kept so that the zoomed part stays inside the picture) and *gray* (black and white)."""

    def __init__(self, gray: bool = False):
        self.zoom, self.x, self.y, self.gray = 1.0, 0.5, 0.5, gray

    def step_zoom(self, delta: int) -> bool:
        """The next zoom in (+1) or out (-1); whether it changed (not past the first or the last)."""
        at = ZOOMS.index(self.zoom) if self.zoom in ZOOMS else 0
        picked = ZOOMS[max(0, min(len(ZOOMS) - 1, at + delta))]
        changed, self.zoom = picked != self.zoom, picked
        self._keep_inside()
        return changed

    def pan(self, dx: float, dy: float) -> bool:
        """Moves the middle by *dx*, *dy* of what shows (an arrow key: PAN_STEP); whether it moved. At 1x there is
        nothing to move."""
        before = (self.x, self.y)
        self.x += dx / self.zoom
        self.y += dy / self.zoom
        self._keep_inside()
        return (self.x, self.y) != before

    def _keep_inside(self) -> None:
        half = 0.5 / self.zoom
        self.x = min(max(self.x, half), 1 - half)
        self.y = min(max(self.y, half), 1 - half)

    def area(self, width: int, height: int) -> QRect:
        """The part of a *width* x *height* picture that shows, in its pixels."""
        w, h = max(1, round(width / self.zoom)), max(1, round(height / self.zoom))
        left = min(max(0, round(self.x * width - w / 2)), width - w)
        top = min(max(0, round(self.y * height - h / 2)), height - h)
        return QRect(left, top, w, h)

    @property
    def label(self) -> str:
        zoom = f"{self.zoom:g}x"
        return f"{zoom}, black and white" if self.gray else zoom


def shown(image: QImage, look: Look) -> QImage:
    """*image* as *look* shows it: the zoomed part only, at the camera's own pixels, gray when it is black and white."""
    if look.zoom != 1.0:
        image = image.copy(look.area(image.width(), image.height()))
    if look.gray:
        image = image.convertToFormat(QImage.Format.Format_Grayscale8)
    return image


class PictureView(QWidget):
    """The newest picture, whole and centered on black; a line of text when there is none. The mouse dragged over it
    sends dragged(dx, dy), how far as a part of the picture drawn; the mouse wheel sends wheeled(+1 or -1)."""

    dragged = pyqtSignal(float, float)
    wheeled = pyqtSignal(int)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.image: QImage | None = None
        self.text = ""
        self.pressed_at: QPointF | None = None
        self.setMinimumHeight(200)

    def drawn(self) -> QRectF:
        """Where the picture is drawn: whole, as large as fits, centered."""
        if self.image is None or self.image.isNull():
            return QRectF()
        scale = min(self.width() / self.image.width(), self.height() / self.image.height())
        width, height = self.image.width() * scale, self.image.height() * scale
        return QRectF((self.width() - width) / 2, (self.height() - height) / 2, width, height)

    def mousePressEvent(self, event) -> None:  # noqa: N802 (Qt override)
        self.pressed_at = event.position()
        event.accept()

    def mouseMoveEvent(self, event) -> None:  # noqa: N802 (Qt override)
        area = self.drawn()
        if self.pressed_at is None or area.isEmpty():
            return
        moved = event.position() - self.pressed_at
        self.pressed_at = event.position()
        self.dragged.emit(moved.x() / area.width(), moved.y() / area.height())

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802 (Qt override)
        self.pressed_at = None

    def wheelEvent(self, event) -> None:  # noqa: N802 (Qt override)
        turned = event.angleDelta().y()
        if turned:
            self.wheeled.emit(1 if turned > 0 else -1)
        event.accept()

    def show_image(self, image: QImage) -> None:
        self.image, self.text = image, ""
        self.update()

    def clear(self, text: str = "") -> None:
        if (self.image, self.text) != (None, text):
            self.image, self.text = None, text
            self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt override)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.fillRect(self.rect(), QColor("black"))
        if self.image is None:
            self.draw_text(painter, current_theme().text)
            return
        painter.drawImage(self.drawn(), self.image)

    def draw_text(self, painter: QPainter, color: str) -> None:
        font = painter.font()
        font.setPixelSize(max(15, min(30, self.height() // 28)))
        painter.setFont(font)
        painter.setPen(QColor(color))
        painter.drawText(self.rect().adjusted(32, 0, -32, 0),
                         Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, self.text)


class FramedPicture(PictureView):
    """The picture on a page of the window: with rounded corners and a thin frame. Without a picture its text stands in
    a box of that look."""

    RADIUS = 14

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setMinimumHeight(1)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt override)
        theme, painter = current_theme(), QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        frame = QPen(QColor(ring(theme)), 2)
        if self.image is None:
            painter.setPen(frame)
            painter.setBrush(QColor(theme.button_low))
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(3, 3, -3, -3), self.RADIUS, self.RADIUS)
            self.draw_text(painter, muted(theme))
            return
        place = self.drawn().adjusted(3, 3, -3, -3)
        corners = QPainterPath()
        corners.addRoundedRect(place, self.RADIUS, self.RADIUS)
        painter.setClipPath(corners)
        painter.drawImage(place, self.image)
        painter.setClipping(False)
        painter.setPen(frame)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(place, self.RADIUS, self.RADIUS)


def camera_modes() -> list[Mode]:
    """The modes the webcam reports, as Qt reads them; none when it is not there."""
    device = _device()
    if device is None:
        return []
    return [Mode(f.resolution().width(), f.resolution().height(), round(f.maxFrameRate()))
            for f in device.videoFormats()]


def _device():
    from PyQt6.QtMultimedia import QMediaDevices
    return next((device for device in QMediaDevices.videoInputs()
                 if any(each in bytes(device.id()).decode(errors="replace").lower() for each in DEVICE_IDS)), None)


class Preview(QObject):
    """The camera, started in a mode: picture(QImage) for each frame drawn, failed(str) when it stops on its own."""

    picture = pyqtSignal(QImage)
    failed = pyqtSignal(str)

    def __init__(self, clock: Callable[[], float] = time.monotonic, parent: QObject | None = None):
        super().__init__(parent)
        self.clock = clock
        self.camera = self.session = self.sink = None
        self.last = 0.0
        self.silence = QTimer(self)
        self.silence.setSingleShot(True)
        self.silence.setInterval(SILENT_MS)
        self.silence.timeout.connect(self._silent)

    @property
    def running(self) -> bool:
        return self.camera is not None

    def start(self, mode: Mode) -> str:
        """Starts the camera in *mode*; "" when it started, else why not."""
        from PyQt6.QtMultimedia import QCamera, QMediaCaptureSession, QVideoSink
        self.stop()
        device = _device()
        if device is None:
            return "Windows does not list the webcam yet. Try again in a moment."
        found = next((f for f in device.videoFormats() if f.resolution().width() == mode.width
                      and f.resolution().height() == mode.height and round(f.maxFrameRate()) == mode.fps), None)
        if found is None:
            return f"The camera does not offer {mode.label}."
        self.camera = QCamera(device)
        self.camera.setCameraFormat(found)
        self.sink = QVideoSink()
        self.session = QMediaCaptureSession()
        self.session.setCamera(self.camera)
        self.session.setVideoSink(self.sink)
        self.sink.videoFrameChanged.connect(self._frame)
        self.camera.errorOccurred.connect(self._error)
        self.last = 0.0
        self.camera.start()
        self.silence.start()
        return ""

    def stop(self) -> None:
        self.silence.stop()
        if self.camera is not None:
            self.camera.stop()
            self.sink.videoFrameChanged.disconnect(self._frame)
        self.camera = self.session = self.sink = None

    def _frame(self, frame) -> None:
        now = self.clock()
        if now - self.last < FRAME_GAP_S:
            return
        self.last = now
        self.silence.start()                # from this frame on: a camera that stops sending is told too
        image = frame.toImage()
        if not image.isNull():
            self.picture.emit(image)

    def _silent(self) -> None:
        if self.running:
            self.stop()
            self.failed.emit(NO_PICTURE)

    def _error(self, _error, text: str) -> None:
        self.stop()
        self.failed.emit(f"The camera stopped: {text or 'it is gone'}.")
