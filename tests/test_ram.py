import os
import unittest
from collections import Counter
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from cache import Cache
from qt import G, W


class FullCacheTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = W.QApplication.instance() or W.QApplication([])

    def drain(self, cache):
        for _ in range(len(cache.files) + 8):
            if not cache.busy:
                return
            self.assertTrue(cache.pool.waitForDone(2000))
            self.app.processEvents()
        self.fail('preload did not finish')

    def test_full_sequence_including_outside_range_is_retained(self):
        # Exercise both the former 240-frame read-ahead and the 360-frame entry cap.
        files = list(range(507))
        cache = Cache(None)
        self.addCleanup(cache.shutdown)
        image = G.QImage(16, 16, G.QImage.Format.Format_RGB32)
        image.fill(G.QColor('cyan'))
        with patch('cache.read_image_custom', side_effect=lambda i: image.copy()) as read:
            cache.reset(files, image)
            cache.request(0, 0, 30)
            self.drain(cache)
            self.assertEqual(len(cache.images), len(files))
            self.assertEqual(cache.size, len(files) * image.sizeInBytes())
            for i in [*files, *reversed(files), *files]:
                self.assertIsNotNone(cache.request(i, 0, len(files) - 1))
            self.drain(cache)
            self.assertEqual(Counter(call.args[0] for call in read.call_args_list), Counter(files[1:]))
            cache.reset()
            self.assertFalse(cache.images)
            self.assertEqual(cache.size, 0)

    def test_seeks_and_range_changes_never_discard_or_duplicate_decodes(self):
        cache = Cache(None)
        self.addCleanup(cache.shutdown)
        files = list(range(80))
        first = G.QImage(80, 80, G.QImage.Format.Format_ARGB32)
        with patch('cache.read_image_custom', side_effect=lambda i: G.QImage() if i == 10 else first.copy()) as read:
            cache.reset(files, first)
            for i in (0, 75, 3, 6, 3, 20, 75, 75):
                cache.request(i, 66, 78)
            self.drain(cache)
            self.assertEqual(len(cache.images), len(files))
            self.assertTrue(cache.request(10, 0, 79).isNull())
            self.assertEqual(Counter(call.args[0] for call in read.call_args_list), Counter(files[1:]))
            self.assertEqual(cache.size, 79 * first.sizeInBytes())

    def test_old_generation_cannot_complete_new_cache(self):
        cache = Cache(None)
        self.addCleanup(cache.shutdown)
        first = G.QImage(8, 8, G.QImage.Format.Format_RGB32)
        with patch('cache.read_image_custom', side_effect=lambda i: first.scaled(i, i)):
            cache.reset(list(range(8, 18)), first)
            cache.request(0, 0, 9)
            cache.reset(list(range(40, 55)), first.scaled(40, 40))
            cache.request(14, 0, 14)
            self.drain(cache)
            self.assertEqual([cache.images[i].width() for i in range(15)], list(range(40, 55)))
