"""Our own line drawing of a generic gamepad, painted with the theme's colors.

Step cards use it to highlight the buttons to press; the Test page uses it to
show live presses and stick positions. Drawn in a 260 x 170 grid, scaled.
"""

from PyQt6.QtCore import QPointF, QRectF, QSize, Qt
from PyQt6.QtGui import QPainter, QPainterPath, QPalette, QPen
from PyQt6.QtWidgets import QSizePolicy, QWidget

W, H = 260.0, 170.0
ROUND = {  # name: (x, y, radius)
    "l3": (78, 72, 14),
    "r3": (160, 100, 14),
    "y": (192, 56, 7),
    "x": (178, 70, 7),
    "b": (206, 70, 7),
    "a": (192, 84, 7),
    "stadia": (130, 58, 8),
    "assistant": (114, 76, 5),
    "capture": (146, 76, 5),
}
OVAL = {"menu": (104, 58), "options": (156, 58)}  # 12 x 7 pills
SHOULDER = {"l1": QRectF(48, 30, 52, 8), "r1": QRectF(160, 30, 52, 8), "l2": QRectF(56, 18, 40, 9), "r2": QRectF(164, 18, 40, 9)}


class ControllerArt(QWidget):
    def __init__(self, highlight=(), cable=None, parent=None):
        super().__init__(parent)
        self.highlight = set(highlight)
        self.cable = cable  # None, "plugged" or "unplugged"
        self.pressed: set[str] = set()
        self.axes: dict[str, float] = {}
        self.setMinimumSize(QSize(208, 136))
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

    def sizeHint(self) -> QSize:
        return QSize(260, 170)

    def show_input(self, pressed: set[str], axes: dict[str, float]) -> None:
        self.pressed = pressed
        self.axes = axes
        self.update()

    def _lit(self, name: str) -> bool:
        if name in self.highlight or name in self.pressed:
            return True
        return name in ("l2", "r2") and self.axes.get(f"{name}_axis", 0) > 0.5

    def paintEvent(self, _event) -> None:
        pal = self.palette()
        ink = pal.color(QPalette.ColorRole.WindowText)
        fill = pal.color(QPalette.ColorRole.Base)
        accent = pal.color(QPalette.ColorRole.Highlight)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        scale = min(self.width() / W, self.height() / H)
        p.translate((self.width() - W * scale) / 2, (self.height() - H * scale) / 2)
        p.scale(scale, scale)
        pen = QPen(ink, 1.6)

        def shape(draw, lit: bool):
            p.setPen(pen)
            p.setBrush(accent if lit else fill)
            draw()

        for name, rect in SHOULDER.items():
            shape(lambda r=rect: p.drawRoundedRect(r, 4, 4), self._lit(name))

        body = QPainterPath()
        body.setFillRule(Qt.FillRule.WindingFill)
        body.addRoundedRect(QRectF(34, 36, 192, 72), 34, 34)
        body.addEllipse(QPointF(76, 112), 40, 44)
        body.addEllipse(QPointF(184, 112), 40, 44)
        shape(lambda: p.drawPath(body.simplified()), False)

        self._dpad(p, pen, fill, accent)
        for name, (x, y, r) in ROUND.items():
            dx, dy = self._stick_offset(name)
            shape(lambda x=x, y=y, r=r: p.drawEllipse(QPointF(x, y), r, r), self._lit(name))
            if name in ("l3", "r3"):
                p.setBrush(ink)
                p.drawEllipse(QPointF(x + dx, y + dy), 3.5, 3.5)
        for name, (x, y) in OVAL.items():
            shape(lambda x=x, y=y: p.drawRoundedRect(QRectF(x - 6, y - 3.5, 12, 7), 3.5, 3.5), self._lit(name))
        self._cable(p, pen, fill, accent)
        p.end()

    def _stick_offset(self, name: str) -> tuple[float, float]:
        side = {"l3": "left", "r3": "right"}.get(name)
        if not side:
            return 0.0, 0.0
        return self.axes.get(f"{side}_x", 0.0) * 8, self.axes.get(f"{side}_y", 0.0) * 8

    def _dpad(self, p: QPainter, pen: QPen, fill, accent) -> None:
        cx, cy, arm, half = 100.0, 100.0, 11.0, 4.5
        dx, dy = self.axes.get("dpad_x", 0), self.axes.get("dpad_y", 0)
        arms = {
            "left": (QRectF(cx - arm - half, cy - half, arm, half * 2), dx < 0),
            "right": (QRectF(cx + half, cy - half, arm, half * 2), dx > 0),
            "up": (QRectF(cx - half, cy - arm - half, half * 2, arm), dy < 0),
            "down": (QRectF(cx - half, cy + half, half * 2, arm), dy > 0),
        }
        p.setPen(pen)
        for rect, lit in arms.values():
            p.setBrush(accent if lit or "dpad" in self.highlight else fill)
            p.drawRect(rect)
        p.setBrush(fill)
        p.drawRect(QRectF(cx - half, cy - half, half * 2, half * 2))

    def _cable(self, p: QPainter, pen: QPen, fill, accent) -> None:
        if not self.cable:
            return
        p.setPen(pen)
        plug_top = 20.0 if self.cable == "plugged" else 4.0
        p.drawLine(QPointF(130, 0), QPointF(130, plug_top))
        p.setBrush(accent)
        p.drawRoundedRect(QRectF(125, plug_top, 10, 10 if self.cable == "unplugged" else 16), 2, 2)
        if self.cable == "unplugged":
            p.setPen(QPen(accent, 1.6, Qt.PenStyle.DashLine))
            p.drawLine(QPointF(130, 18), QPointF(130, 34))
