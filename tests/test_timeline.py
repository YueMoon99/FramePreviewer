import os
import unittest

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from canvas import Timeline
from qt import C, W, Qt
if C.__name__.startswith('PyQt'):
    from PyQt6.QtTest import QTest
else:
    from PySide6.QtTest import QTest


class TimelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = W.QApplication.instance() or W.QApplication([])

    def test_drag_dense_range_preserves_grab_offset(self):
        ruler = Timeline()
        ruler.resize(1024, 53)
        ruler.reset([str(i) for i in range(1001)])
        ruler.in_point = 150
        ruler.show()
        self.addCleanup(ruler.close)
        self.app.processEvents()
        start = C.QPoint(ruler.frame_x(150) - 7, 32)
        end = start + C.QPoint(2, 0)
        QTest.mousePress(ruler, Qt.MouseButton.LeftButton, pos=start)
        QTest.mouseMove(ruler, end)
        QTest.mouseRelease(ruler, Qt.MouseButton.LeftButton, pos=end)
        self.assertEqual(ruler.in_point, 152)
