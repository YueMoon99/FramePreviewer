"""The canvas has no overlay widgets in image-only mode."""
from qt import C, G, W, Qt, Signal
from style import MINT, INK, MUTED, label, button, vector, STRIP


class Preview(W.QWidget):
    toggle_play = Signal()
    zoom_changed = Signal()
    open_file = Signal()

    def __init__(self):
        super().__init__()
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.setSizePolicy(W.QSizePolicy.Policy.Expanding, W.QSizePolicy.Policy.Expanding)
        self.image = G.QImage()
        self.background = 'grid'
        self.pure = False
        self.zoom = None
        self.pan = C.QPointF()
        self.origin = None
        self.over = False
        grid = G.QPixmap(24, 24)
        grid.fill(G.QColor('#343941'))
        p = G.QPainter(grid)
        for x in (0, 12):
            p.fillRect(x, x, 12, 12, G.QColor('#444a53'))
        p.end()
        self.grid = G.QBrush(grid)
        self.empty = W.QWidget(self)
        self.empty.setCursor(Qt.CursorShape.ArrowCursor)
        v = W.QVBoxLayout(self.empty)
        v.setSpacing(0)
        v.setContentsMargins(0, 0, 0, 0)
        art = label()
        art.setPixmap(vector(STRIP, 192, 88))
        self.heading = label(role='title')
        self.hint = label(role='info')
        self.browse = button('open', lambda: self.open_file.emit(), 'primary', size=38)
        self.browse.setMinimumWidth(156)
        for item, gap in ((art, 16), (self.heading, 8), (self.hint, 23), (self.browse, 0)):
            v.addWidget(item, 0, Qt.AlignmentFlag.AlignCenter)
            v.addSpacing(gap)
        layout = W.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.empty, 0, Qt.AlignmentFlag.AlignCenter)

    def show_image(self, image):
        self.image = image
        self.empty.setVisible(image.isNull() and not self.pure and not self.window().file_list)
        self.update()

    def factor(self):
        if self.zoom is not None:
            return self.zoom
        if self.image.isNull():
            return 1.0
        return min(self.width() / self.image.width(), self.height() / self.image.height())

    def set_zoom(self, value=None, anchor=None):
        old = self.factor()
        self.zoom = None if value is None else max(0.001, min(value, 64.0))
        if anchor is None or old == 0:
            self.pan = C.QPointF()
        else:
            delta = anchor - C.QPointF(self.width() / 2, self.height() / 2)
            self.pan = delta - (delta - self.pan) * (self.factor() / old)
        self.zoom_changed.emit()
        self.update()

    def paintEvent(self, event):
        p = G.QPainter(self)
        # Replace the entire backing store including old alpha; never draw chrome here.
        p.setCompositionMode(G.QPainter.CompositionMode.CompositionMode_Source)
        p.fillRect(self.rect(), G.QColor('transparent' if self.pure else '#101318'))
        p.setCompositionMode(G.QPainter.CompositionMode.CompositionMode_SourceOver)
        if not self.image.isNull():
            size = C.QSizeF(self.image.size()) * self.factor()
            rect = C.QRectF(C.QPointF(), size)
            rect.moveCenter(C.QPointF(self.width() / 2, self.height() / 2) + self.pan)
            if not self.pure and self.image.hasAlphaChannel():
                brush = self.grid if self.background == 'grid' else G.QBrush(G.QColor(self.background))
                p.fillRect(rect, brush)
            p.setRenderHint(G.QPainter.RenderHint.SmoothPixmapTransform, self.factor() < 2)
            p.drawImage(rect, self.image)
        elif not self.pure:
            margin = 26
            p.setPen(G.QPen(G.QColor('#303941'), 2))
            for x, dx in ((margin, 1), (self.width()-margin, -1)):
                for y, dy in ((margin, 1), (self.height()-margin, -1)):
                    p.drawLine(x, y, x+dx*18, y)
                    p.drawLine(x, y, x, y+dy*18)
        if self.over and not self.pure:
            p.setPen(G.QPen(G.QColor(MINT), 2, Qt.PenStyle.DashLine))
            p.drawRect(self.rect().adjusted(6, 6, -6, -6))
        p.end()

    def wheelEvent(self, event):
        steps = event.angleDelta().y() / 120
        if steps and not self.image.isNull():
            self.set_zoom(self.factor() * 1.15 ** max(-20, min(20, steps)), event.position())
            event.accept()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.RightButton and self.pure:
            self.window().restore_ui_visibility()
        elif event.button() == Qt.MouseButton.LeftButton and not self.image.isNull():
            self.origin = event.globalPosition().toPoint()
            self.start_pan = self.pan
            self.start_pos = self.window().pos()
            self.dragged = False

    def mouseMoveEvent(self, event):
        if self.origin is None or not event.buttons() & Qt.MouseButton.LeftButton:
            return
        delta = event.globalPosition().toPoint() - self.origin
        if not self.dragged and delta.manhattanLength() < 5:
            return
        self.dragged = True
        self.setCursor(Qt.CursorShape.ClosedHandCursor)
        if self.pure:
            self.window().move(self.start_pos + delta)
        else:
            self.pan = self.start_pan + C.QPointF(delta)
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.origin is not None:
            delta = event.globalPosition().toPoint() - self.origin
            self.origin = None
            self.unsetCursor()
            if not self.dragged and delta.manhattanLength() < 5:
                self.toggle_play.emit()


class Timeline(W.QWidget):
    seek = Signal(int)
    changed = Signal()

    def __init__(self):
        super().__init__()
        self.setFixedHeight(53)
        self.setMouseTracking(True)
        self.reset([])

    def reset(self, labels):
        self.labels = labels
        self.index = self.in_point = 0
        self.out_point = max(0, len(labels) - 1)
        self.drag = None
        self.cache_strip = G.QImage(len(labels), 1, G.QImage.Format.Format_ARGB32_Premultiplied)
        self.cache_strip.fill(Qt.GlobalColor.transparent)
        self.update()

    def mark_cached(self, index, valid):
        # One pixel per source frame. Never traverse the full cache on a playback tick.
        self.cache_strip.setPixelColor(index, 0, G.QColor('#61b49d' if valid else '#ff907c'))

    def frame_x(self, index):
        if len(self.labels) <= 1:
            return 12
        return 12 + round(index * (self.width() - 24) / (len(self.labels) - 1))

    def _frame(self, x):
        ratio = min(1, max(0, (x - 12) / max(1, self.width() - 24)))
        return round(ratio * (len(self.labels) - 1))

    def paintEvent(self, event):
        if not self.labels:
            return
        p = G.QPainter(self)
        font = G.QFont('Consolas')
        font.setPixelSize(12)
        p.setFont(font)
        left, right = 12, self.width() - 12
        last = len(self.labels) - 1
        a, b = self.frame_x(self.in_point), self.frame_x(self.out_point)
        x = self.frame_x(self.index)
        # A ruler with real source labels, including skipped and padded numbers.
        spacing = max(64, p.fontMetrics().horizontalAdvance(self.labels[-1]) + 20)
        steps = max(1, min(last, (right-left) // spacing))
        p.setPen(G.QColor(MUTED))
        for tick in range(steps + 1 if last else 1):
            i = round(tick * last / steps)
            label = self.labels[i]
            width = p.fontMetrics().horizontalAdvance(label)
            px = min(self.width() - width, max(0, self.frame_x(i) - width // 2))
            p.drawText(px, 13, label)
        count = min(last, steps * 5)
        for tick in range(count + 1):
            tx = self.frame_x(round(tick * last / max(1, count)))
            p.fillRect(tx, 18 if tick % 5 == 0 else 21, 1, 5 if tick % 5 == 0 else 2, G.QColor('#657080'))
        p.fillRect(left, 27, right - left, 16, G.QColor('#303742'))
        p.fillRect(a, 27, max(1, b - a), 16, G.QColor('#29594f'))
        if last:
            half = (right - left) / (2 * last)
            p.save()
            p.setClipRect(left, 41, right - left, 2)
            p.drawImage(C.QRectF(left - half, 41, right - left + 2 * half, 2), self.cache_strip)
            p.restore()
        for cx in (a - 9, b):
            p.fillRect(cx, 25, 9, 20, G.QColor(MINT))
            p.fillRect(cx + 4, 31, 1, 8, G.QColor(INK))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(G.QColor('#f5f7f9'))
        p.fillRect(x-1, 23, 2, 25, p.brush())
        p.drawPolygon(G.QPolygon([C.QPoint(x+d, y) for d, y in ((-5,18),(5,18),(5,23),(0,28),(-5,23))]))
        if self.drag in ('in', 'out'):
            selected = self.in_point if self.drag == 'in' else self.out_point
            number = self.labels[selected]
            width = p.fontMetrics().horizontalAdvance(number) + 14
            px = max(0, min(self.frame_x(selected) - width // 2, self.width() - width))
            box = C.QRect(px, 0, width, 17)
            p.fillRect(box, G.QColor(MINT))
            p.setPen(G.QColor(INK))
            p.drawText(box, Qt.AlignmentFlag.AlignCenter, number)
        p.end()

    def _hit(self, pos):
        if pos.y() >= 24:
            start = self.frame_x(self.in_point)
            end = self.frame_x(self.out_point)
            if start - 12 <= pos.x() <= start:
                return 'in'
            if end <= pos.x() <= end + 12:
                return 'out'
        return 'seek'

    def mousePressEvent(self, event):
        if self.labels and event.button() == Qt.MouseButton.LeftButton:
            self.drag = self._hit(event.pos())
            if self.drag == 'seek':
                self.seek.emit(self._frame(event.pos().x()))
            else:
                self.press_x = event.pos().x()
                self.press_index = self.in_point if self.drag == 'in' else self.out_point
                self.update()

    def mouseMoveEvent(self, event):
        if not self.labels:
            return
        if not self.drag:
            self.setCursor(Qt.CursorShape.PointingHandCursor if self._hit(event.pos()) == 'seek'
                           else Qt.CursorShape.SizeHorCursor)
        elif self.drag == 'seek':
            self.seek.emit(self._frame(event.pos().x()))
        else:
            # Preserve the grabbed handle offset even with multiple frames per pixel.
            delta = (event.pos().x() - self.press_x) * (len(self.labels) - 1) / max(1, self.width() - 24)
            target = self.press_index + round(delta)
            if self.drag == 'in':
                self.in_point = max(0, min(target, self.out_point))
            else:
                self.out_point = min(len(self.labels) - 1, max(target, self.in_point))
            self.changed.emit()
            self.update()

    def mouseReleaseEvent(self, event):
        self.drag = None
        self.update()
