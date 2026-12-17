import os
import unittest
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from cache import Cache
from qt import W, G


class CacheTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = W.QApplication.instance() or W.QApplication([])

    def test_memory_pressure_pauses_and_resumes_without_eviction(self):
        frame = G.QImage(16, 8, G.QImage.Format.Format_RGB32)
        cache = Cache(None)
        self.addCleanup(cache.shutdown)
        cache.reset(['first', 'second'], frame)
        with patch('cache.available_bytes', return_value=0):
            self.assertIs(cache.request(0, 0, 1), frame)
            self.assertTrue(cache.retry.isActive())
            self.assertFalse(cache.busy)
            self.assertEqual(list(cache.images), [0])
        with patch('cache.available_bytes', return_value=2 ** 32), patch('cache.read_image_custom', return_value=frame):
            cache.retry.timeout.emit()
            self.assertTrue(cache.pool.waitForDone(2000))
            self.app.processEvents()
            self.assertFalse(cache.retry.isActive())
            self.assertEqual(set(cache.images), {0, 1})

    def test_mixed_frame_sizes_are_kept_once_without_a_decode_loop(self):
        first = G.QImage(8, 8, G.QImage.Format.Format_RGB32)
        huge = G.QImage(512, 512, G.QImage.Format.Format_RGB32)
        cache = Cache(None)
        self.addCleanup(cache.shutdown)
        cache.reset(['small', 'large'], first)
        with patch('cache.read_image_custom', return_value=huge) as read:
            cache.request(0, 0, 1)
            self.assertTrue(cache.pool.waitForDone(2000))
            self.app.processEvents()
            for i in (1, 0, 1, 0):
                self.assertEqual(cache.request(i, 0, 1).size(), (first, huge)[i].size())
            self.assertFalse(cache.busy)
            self.assertEqual(cache.size, first.sizeInBytes() + huge.sizeInBytes())
            read.assert_called_once_with('large')
