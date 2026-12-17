"""One RAM cache per open sequence. Only reset/reload releases decoded frames."""
import sys

from media import read_image_custom
from qt import C, G, Signal, Slot


if sys.platform == 'win32':
    import ctypes

    class MemoryStatus(ctypes.Structure):
        _fields_ = [('length', ctypes.c_uint32), ('load', ctypes.c_uint32),
                    ('total', ctypes.c_uint64), ('available', ctypes.c_uint64),
                    ('remaining', ctypes.c_uint64 * 5)]


def available_bytes():
    if sys.platform == 'win32':
        status = MemoryStatus()
        status.length = ctypes.sizeof(status)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return status.available
    return None


class Decode(C.QRunnable):
    def __init__(self, generation, index, path, done):
        super().__init__()
        self.generation, self.index, self.path, self.done = generation, index, path, done

    def run(self):
        try:
            image = read_image_custom(self.path)
        except Exception:
            image = G.QImage()
        self.done.emit(self.generation, self.index, image)


class Cache(C.QObject):
    loaded = Signal(int, int, G.QImage)
    changed = Signal(int)
    pressure_changed = Signal()

    def __init__(self, parent):
        super().__init__(parent)
        self.pool = C.QThreadPool(self)
        self.pool.setMaxThreadCount(max(1, min(4, C.QThread.idealThreadCount() - 1)))
        self.generation = 0
        self.in_flight = set()
        self.loaded.connect(self._receive, C.Qt.ConnectionType.QueuedConnection)
        self.retry = C.QTimer(self)
        self.retry.setInterval(1000)
        self.retry.timeout.connect(self._schedule)
        self.reset()

    @property
    def busy(self):
        return bool(self.in_flight)

    def reset(self, files=(), first=None):
        self.generation += 1
        self.retry.stop()
        self.files = files
        self.images = {}
        self.size = self.failures = 0
        self.index = self.cursor = 0
        self.end = len(files) - 1
        self.next_file = 0
        if first is not None:
            self.images[0] = first
            self.size = first.sizeInBytes()
        # Do not queue the entire directory. Keep worker and queued image counts bounded,
        # and give a seek priority as soon as any worker finishes its current read.
        self.workers = self.pool.maxThreadCount()
        if files and str(files[0]).lower().endswith('.exr'):
            self.workers = min(self.workers, 2)

    def request(self, index, start, end):
        previous = self.index
        self.index, self.end = index, end
        if len(self.images) != len(self.files) and not self.retry.isActive():
            if index != previous + 1 or self.cursor < index:
                self.cursor = index if start <= index <= end else start
            self._schedule()
        return self.images.get(index)

    def _needed(self, i):
        return i not in self.images and (self.generation, i) not in self.in_flight

    def _next(self):
        if self._needed(self.index):
            return self.index
        # Fill near the playhead first, then finish the entire sequence, not just I/O.
        while self.cursor <= self.end:
            i = self.cursor
            self.cursor += 1
            if self._needed(i):
                return i
        while self.next_file < len(self.files):
            i = self.next_file
            self.next_file += 1
            if self._needed(i):
                return i
        return None

    def _schedule(self):
        while self.files and len(self.in_flight) < self.workers and len(self.images) < len(self.files):
            # Back off only under actual system memory pressure. Never evict frames.
            free = available_bytes()
            estimate = self.size // max(1, len(self.images) - self.failures)
            if free is not None and free < (512 << 20) + estimate * (1 + len(self.in_flight)):
                if not self.retry.isActive():
                    self.retry.start()
                    self.pressure_changed.emit()
                return
            if self.retry.isActive():
                self.retry.stop()
                self.pressure_changed.emit()
            index = self._next()
            if index is None:
                return
            self.in_flight.add((self.generation, index))
            self.pool.start(Decode(self.generation, index, self.files[index], self.loaded))

    @Slot(int, int, G.QImage)
    def _receive(self, generation, index, image):
        self.in_flight.discard((generation, index))
        if generation == self.generation and index not in self.images:
            self.images[index] = image
            self.size += image.sizeInBytes()
            self.failures += int(image.isNull())
            if len(self.images) == len(self.files):
                self.retry.stop()
            self.changed.emit(index)
        self._schedule()

    def shutdown(self):
        self.reset()
        self.pool.waitForDone()
        self.in_flight.clear()
