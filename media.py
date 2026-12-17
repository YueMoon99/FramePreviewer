"""File discovery, linear EXR preview, and ordered, atomic FFmpeg export."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from threading import Event

from qt import C, G, Qt, Signal

os.environ.setdefault('OPENCV_IO_ENABLE_OPENEXR', '1')
FRAME = re.compile(r'^(.*?)([0-9]+)$')
GIF_MAX_FPS = 100  # GIF delays are whole centiseconds.


def discover(source):
    path = Path(source).absolute()
    if not path.is_file():
        raise FileNotFoundError(str(path))
    match = FRAME.fullmatch(path.stem)
    if not match:
        return [path], ['1']
    prefix = match[1]
    pattern = re.compile(re.escape(prefix) + r'([0-9]+)')
    entries = []
    for file in path.parent.iterdir():
        if file.suffix.lower() != path.suffix.lower():
            continue
        number = pattern.fullmatch(file.stem)
        if number and file.is_file():
            entries.append((int(number[1]), number[1], file))
    if not entries:
        raise FileNotFoundError(str(path))
    entries.sort(key=lambda e: (e[0], e[1], e[2].name))
    return [e[2] for e in entries], [e[1] for e in entries]


def advance(index, start, end, direction):
    target = index + direction
    if start <= target <= end:
        return target
    return start if direction > 0 else end


def read_image_custom(source):
    path = Path(source)
    if path.suffix.lower() != '.exr':
        return G.QImage(str(path))
    # Keep OpenCV optional. IMREAD_ANYCOLOR drops alpha even for RGBA EXRs.
    try:
        import cv2
        import numpy as np
    except ImportError:
        return G.QImage(str(path))
    try:
        data = cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_UNCHANGED)
        if data is None or not np.issubdtype(data.dtype, np.floating):
            return G.QImage(str(path))
        if data.ndim == 2:
            data = cv2.cvtColor(data, cv2.COLOR_GRAY2BGR)
        if data.shape[2] not in (3, 4):
            return G.QImage()
        h, w = data.shape[:2]
        rgba = np.empty((h, w, 4), dtype=np.uint8)
        np.nan_to_num(data, copy=False)
        np.clip(data, 0, 1, out=data)
        rgb = data[:, :, 2::-1]
        np.power(rgb, 1 / 2.2, out=rgb)
        rgba[:, :, :3] = rgb * 255
        rgba[:, :, 3] = np.rint(data[:, :, 3] * 255) if data.shape[2] == 4 else 255
        return G.QImage(rgba.data, w, h, 4 * w, G.QImage.Format.Format_RGBA8888).copy()
    except (OSError, ValueError, cv2.error):
        return G.QImage()


def ffmpeg_path():
    name = 'ffmpeg.exe' if os.name == 'nt' else 'ffmpeg'
    for folder in (Path(__file__).resolve().parent, Path(sys.executable).parent if getattr(sys, 'frozen', False) else None):
        if folder and (folder / name).is_file():
            return str(folder / name)
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except (ImportError, RuntimeError, OSError):
        return shutil.which(name) or name


def codec_args(fmt, alpha, bitrate, colors):
    if fmt == '.mov' and alpha:
        return ['-c:v', 'qtrle', '-pix_fmt', 'argb']
    if fmt == '.gif':
        # Per-frame palettes avoid buffering an entire long sequence in a split graph.
        palette = (f'split[a][b];[a]palettegen=stats_mode=single:max_colors={colors}[p];'
                   '[b][p]paletteuse=new=1')
        return ['-vf', palette, '-loop', '0']
    if fmt not in ('.mp4', '.mov'):
        raise ValueError(fmt)
    return ['-c:v', 'libx264', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-b:v', f'{bitrate}k']


class Cancelled(Exception):
    pass


def encode(files, target, *, fps, width, height, alpha=False, bitrate=8000, colors=128,
           progress=None, cancelled=None, set_process=None):
    """Stream exactly the selected paths, not a guessed printf pattern or frame offset."""
    target = Path(target).absolute()
    fmt = target.suffix.lower()
    if not files or not (0 < fps <= 240 and 1 <= width <= 16384 and 1 <= height <= 16384):
        raise ValueError('Invalid frame count, frame rate or size')
    if fmt == '.gif' and fps > GIF_MAX_FPS:
        raise ValueError(f'GIF supports up to {GIF_MAX_FPS} fps')
    if fmt == '.mp4' or (fmt == '.mov' and not alpha):
        if width % 2 or height % 2:
            raise ValueError('H.264 requires even width and height')
    if any(Path(f).absolute() == target for f in files):
        raise ValueError('Output must not replace a source frame')
    args = [ffmpeg_path(), '-nostdin', '-loglevel', 'error', '-y', '-f', 'rawvideo',
            '-pixel_format', 'rgba', '-video_size', f'{width}x{height}', '-framerate', str(fps),
            '-i', 'pipe:0', *codec_args(fmt, alpha, bitrate, colors)]

    def check_cancel():
        if cancelled is not None and cancelled.is_set():
            raise Cancelled()

    check_cancel()
    with tempfile.TemporaryDirectory(dir=target.parent, prefix='.frame-') as temp:
        output = Path(temp) / ('render' + fmt)
        # A file rather than a second pipe: verbose encoder failures cannot deadlock stdin.
        with tempfile.TemporaryFile(dir=temp) as log:
            proc = subprocess.Popen([*args, str(output)], stdin=subprocess.PIPE,
                                    stderr=log, stdout=subprocess.DEVNULL,
                                    creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            try:
                if set_process:
                    set_process(proc)
                pipe_failed = False
                try:
                    with proc.stdin:
                        for count, file in enumerate(files, 1):
                            check_cancel()
                            image = read_image_custom(file)
                            if image.isNull():
                                raise OSError(str(file))
                            if image.size() != C.QSize(width, height):
                                image = image.scaled(width, height, Qt.AspectRatioMode.IgnoreAspectRatio,
                                                     Qt.TransformationMode.SmoothTransformation)
                            image = image.convertToFormat(G.QImage.Format.Format_RGBA8888)
                            if image.isNull():
                                raise MemoryError(str(file))
                            ptr = image.constBits()
                            if hasattr(ptr, 'setsize'):
                                ptr.setsize(image.sizeInBytes())
                            proc.stdin.write(ptr)
                            if progress:
                                progress(count * 99 // len(files))
                except BrokenPipeError:
                    pipe_failed = True  # Read diagnostics, never commit a partial clip.
                proc.wait()
                check_cancel()
                if pipe_failed or proc.returncode != 0 or not output.is_file() or not output.stat().st_size:
                    log.seek(0)
                    raise RuntimeError(log.read(2000).decode('utf-8', 'replace') or 'FFmpeg failed')
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()
                if set_process:
                    set_process(None)
        check_cancel()
        os.replace(output, target)
    if progress:
        progress(100)


class ExportWorker(C.QThread):
    progress = Signal(int)

    def __init__(self, files, target, params):
        super().__init__()
        self.files = tuple(files)
        self.target = target
        self.params = params
        self.cancelled = Event()
        self.process = None
        self.error = None

    def cancel(self):
        self.cancelled.set()
        proc = self.process
        if proc is not None and proc.poll() is None:
            try:
                proc.kill()
            except OSError:
                pass  # Process may have already exited.

    def _set_process(self, proc):
        self.process = proc

    def run(self):
        try:
            encode(self.files, self.target, progress=self.progress.emit, cancelled=self.cancelled,
                   set_process=self._set_process, **self.params)
        except Exception as exc:
            self.error = str(exc) or type(exc).__name__
