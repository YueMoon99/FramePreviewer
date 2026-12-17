import os
import subprocess
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from media import discover, read_image_custom, encode, ffmpeg_path, advance
from qt import G


class MediaTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.files = []
        for i, value in zip(('0001.png', '2.PNG', '07.png', '10.png'), (0, 64, 128, 255)):
            path = self.root / ("示例 'v2. " + i)
            img = G.QImage(64, 32, G.QImage.Format.Format_RGBA8888)
            img.fill(G.QColor(200, 50, 25, value))
            self.assertTrue(img.save(str(path)))
            self.files.append(path)
        self.still = self.root / 'still.png'
        self.assertTrue(img.save(str(self.still)))

    def test_discover(self):
        (self.root / "示例 'v2. 009.png").mkdir()
        paths, labels = discover(self.files[1])
        self.assertEqual(paths, self.files)
        self.assertEqual(labels, ['0001', '2', '07', '10'])
        self.assertEqual(discover(self.still)[0], [self.still])
        with self.assertRaises(OSError):
            discover(self.root / 'gone_123.png')

    def test_loop_from_outside(self):
        self.assertEqual([advance(i, 2, 4, 1) for i in range(6)], [2, 2, 3, 4, 2, 2])
        self.assertEqual([advance(i, 2, 4, -1) for i in range(6)], [4, 4, 4, 2, 3, 4])
        self.assertEqual(advance(0, 3, 3, 1), 3)

    def test_exr_alpha(self):
        try:
            import cv2
            import numpy as np
        except ImportError:
            self.skipTest('No OpenCV')
        if not cv2.haveImageWriter('.exr'):
            self.skipTest('No EXR codec')
        pixels = np.ones((6, 8, 4), dtype=np.float32)
        pixels[:, :, 3] = .25
        path = self.root / '图.exr'
        cv2.imencode('.exr', pixels)[1].tofile(str(path))
        self.assertAlmostEqual(read_image_custom(path).pixelColor(1, 1).alpha(), 64, delta=1)

    def decode(self, output):
        raw = subprocess.check_output([ffmpeg_path(), '-v', 'error', '-i', str(output),
                                       '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-'])
        return list(raw[3::64 * 32 * 4])

    def test_alpha_gap_range(self):
        out = self.root / '透明.mov'
        encode(self.files[1:4], out, fps=29.97, width=64, height=32, alpha=True)
        self.assertEqual(self.decode(out), [64, 128, 255])

    def test_high_rate_gif_is_rejected_before_encoding(self):
        out = self.root / 'too-fast.gif'
        for rate in (100.001, 120, 240):
            with self.subTest(rate=rate), self.assertRaisesRegex(ValueError, '100'):
                encode(self.files, out, fps=rate, width=64, height=32)
        self.assertFalse(out.exists())

    def test_video_and_gif(self):
        for suffix in ('mp4', 'mov', 'gif'):
            with self.subTest(fmt=suffix):
                out = self.root / ('test.' + suffix)
                encode(self.files, out, fps=25, width=64, height=32)
                self.assertEqual(len(self.decode(out)), 4)
        out = self.root / 'still.mp4'
        encode([self.still], out, fps=24, width=64, height=32)
        self.assertEqual(len(self.decode(out)), 1)

    def test_failed_encode_preserves_target(self):
        out = self.root / 'test.mov'
        out.write_bytes(b'old')
        before = set(self.root.iterdir())
        with self.assertRaises(Exception):
            encode([self.still, self.root / 'gone.png'], out, fps=25, width=64, height=32)
        self.assertEqual(set(self.root.iterdir()), before)
        self.assertEqual(out.read_bytes(), b'old')

    def test_cancel_mid_write_does_not_change_destination(self):
        from threading import Event
        from media import Cancelled
        stop = Event()
        out = self.root / 'previous.mp4'
        out.write_bytes(b'keep')
        before = set(self.root.iterdir())
        with self.assertRaises(Cancelled):
            encode(self.files, out, fps=24, width=64, height=32,
                   cancelled=stop, progress=lambda _: stop.set())
        self.assertEqual(out.read_bytes(), b'keep')
        self.assertEqual(set(self.root.iterdir()), before)

    def test_misnamed_exr_does_not_crash(self):
        path = self.root / 'fake.exr'
        path.write_bytes(self.files[0].read_bytes())
        self.assertIsInstance(read_image_custom(path), G.QImage)

    def test_broken_pipe_is_not_success(self):
        from unittest.mock import patch
        # Simulate an encoder closing input early but reporting success on the partial clip.
        class EarlyExit:
            returncode = 0

            def __init__(self, cmd, **kwargs):
                self.stdin = self
                Path(cmd[-1]).write_bytes(b'partial')

            def __enter__(self):
                return self

            def __exit__(self, *args):
                pass

            def write(self, data):
                raise BrokenPipeError()

            def poll(self):
                return 0

            def wait(self):
                return 0

        out = self.root / 'partial.mp4'
        out.write_bytes(b'keep')
        with patch('media.ffmpeg_path', return_value='ffmpeg'), patch('media.subprocess.Popen', EarlyExit):
            with self.assertRaises(RuntimeError):
                encode(self.files, out, fps=24, width=64, height=32)
        self.assertEqual(out.read_bytes(), b'keep')
