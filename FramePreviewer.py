"""FramePreviewer — desktop image sequence player by 舟午YueMoon."""
import math
import sys
from pathlib import Path
from time import perf_counter

from cache import Cache
from canvas import Preview
from dialogs import ExportDialog, show_help
from media import FRAME, ExportWorker, advance, discover, read_image_custom
from qt import C, G, Qt, W, Slot
from studio import Dock, Header
from style import STYLE, icon, label
from updates import VERSION


class SequenceViewer(W.QWidget):
    def __init__(self, settings=None, tray=True):
        flags = Qt.WindowType
        super().__init__(None, flags.Window | flags.FramelessWindowHint | flags.NoDropShadowWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAcceptDrops(True)
        self.setMinimumSize(640, 380)
        self.resize(1080, 720)
        self.setWindowIcon(icon('logo'))
        self.setStyleSheet(STYLE)
        self.settings = settings if settings is not None else C.QSettings('YueMoon', 'FramePreviewer')
        self.lang = self.settings.value('language', 'cn')
        self.file_list = []
        self.current_index = 0
        self.is_playing = False
        self.waiting = False
        self.closing = False
        self.export_thread = None
        self.tray_icon = None
        self.cache = Cache(self)
        self.cache.changed.connect(self._frame_ready)
        self.cache.pressure_changed.connect(self._cache_progress)
        self.progress_timer = C.QTimer(self)
        self.progress_timer.setSingleShot(True)
        self.progress_timer.setInterval(80)
        self.progress_timer.timeout.connect(self._cache_progress)
        self.timer = C.QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.timeout.connect(self._tick)

        self.title_bar = Header(self)
        self.btn_hide_ui = self.title_bar.focus
        self.view = Preview()
        self.view.open_file.connect(self.open_file)
        self.view.toggle_play.connect(self.toggle_playback)
        self.bottom_widget = Dock(self)
        self.timeline = self.bottom_widget.timeline
        self.view.zoom_changed.connect(self._sync_zoom)
        self.fps = float(self.bottom_widget.fps.currentData())
        self.frame_error = False
        self.notice = label()
        self.notice.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.notice.setWordWrap(True)
        self.notice.setStyleSheet('background:#39292b; color:#ffc2ad; padding:7px 15px;')
        self.notice.hide()
        layout = W.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.title_bar)
        layout.addWidget(self.notice)
        layout.addWidget(self.view, 1)
        layout.addWidget(self.bottom_widget)
        if tray and W.QSystemTrayIcon.isSystemTrayAvailable():
            self._init_tray()
        self._shortcuts()
        self.update_language()
        self.view.setFocus()

    def text(self, cn, en):
        return en if self.lang == 'en' else cn

    def update_language(self):
        tr = self.text
        self.setWindowTitle(f'FramePreviewer {VERSION}  ·  ' + tr('序列帧预览器', 'Image sequence player'))
        self.title_bar.sync(self)
        self.bottom_widget.sync(self)
        self.view.heading.setText(tr('拖入序列中的任意一帧', 'Drop any frame here'))
        self.view.hint.setText(tr('自动识别同一文件夹中的编号序列', 'Find numbered frames in the same folder automatically'))
        self.view.browse.setText(tr('打开序列', 'Open sequence') + '    Ctrl+O')
        if self.file_list:
            self.bottom_widget.sync_frame(self)
        if self.tray_icon:
            self.action_show.setText(tr('恢复界面', 'Restore UI'))
            self.action_quit.setText(tr('完全退出', 'Quit'))

    def switch_language(self):
        self.lang = self.text('en', 'cn')
        self.settings.setValue('language', self.lang)
        self.update_language()

    def _shortcuts(self):
        for key, callback in (
            ('Ctrl+O', self.open_file), ('F5', self.refresh_sequence), ('Ctrl+E', self.open_export_dialog),
            ('Ctrl+Q', self.force_quit), ('F1', self.show_help_dialog), ('H', self.toggle_ui_visibility),
            ('Esc', self.restore_ui_visibility), ('Space', self.toggle_playback),
            ('Left', self.prev_frame), ('Right', self.next_frame), ('Home', self.jump_in), ('End', self.jump_out),
            ('I', self.mark_in_point), ('O', self.mark_out_point), ('R', self.reset_range),
            ('F', self.fit_to_window), ('1', self.actual_size),
        ):
            shortcut = G.QShortcut(G.QKeySequence(key), self)
            shortcut.setAutoRepeat(key in ('Left', 'Right'))
            shortcut.activated.connect(callback)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if any((event.oldSize().width() < edge) != (event.size().width() < edge)
               for edge in (740, 860, 940)):
            self.title_bar.sync(self)

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == C.QEvent.Type.WindowStateChange:
            self.title_bar.sync_maximized(self)

    def _init_tray(self):
        self.tray_icon = W.QSystemTrayIcon(self.windowIcon(), self)
        self.tray_icon.setToolTip(f'FramePreviewer {VERSION}')
        self.tray_menu = W.QMenu(self)
        self.action_show = self.tray_menu.addAction('')
        self.action_show.triggered.connect(self.restore_panel)
        self.tray_menu.addSeparator()
        self.action_quit = self.tray_menu.addAction('')
        self.action_quit.triggered.connect(self.force_quit)
        self.tray_icon.setContextMenu(self.tray_menu)
        self.tray_icon.activated.connect(self._tray_activated)
        self.tray_icon.show()

    def _tray_activated(self, reason):
        if reason == W.QSystemTrayIcon.ActivationReason.DoubleClick:
            self.restore_panel()

    def restore_panel(self):
        self.restore_ui_visibility()
        if self.isMinimized():
            self.showNormal()
        else:
            self.show()
        self.raise_()
        self.activateWindow()

    def closeEvent(self, event):
        self._set_playing(False)
        if self.tray_icon and not self.closing and W.QSystemTrayIcon.isSystemTrayAvailable():
            self.hide()
            event.ignore()
            return
        self.shutdown()
        event.accept()

    def force_quit(self):
        self.shutdown()
        self.close()
        W.QApplication.quit()

    def shutdown(self):
        if self.closing:
            return
        self.closing = True
        self._set_playing(False)
        self.settings.sync()
        if self.tray_icon:
            self.tray_icon.hide()
        if self.export_thread is not None:
            self.export_thread.cancel()
            self.export_thread.wait()
        self.title_bar.startup.stop()
        self.title_bar.reset_status.stop()
        self.progress_timer.stop()
        self.cache.shutdown()

    @property
    def is_ui_hidden(self):
        return self.view.pure

    def toggle_ui_visibility(self):
        if self.view.image.isNull() and not self.is_ui_hidden:
            return
        self.view.pure = not self.view.pure
        self.view.setFocus()
        W.QToolTip.hideText()
        self.notice.hide()
        self.title_bar.setVisible(not self.is_ui_hidden)
        self.bottom_widget.setVisible(not self.is_ui_hidden)
        self.view.empty.hide()
        if not self.is_ui_hidden:
            self.bottom_widget.sync_frame(self)
            self._cache_progress()
        self.layout().activate()
        self.view.update()

    def restore_ui_visibility(self):
        if self.is_ui_hidden:
            self.toggle_ui_visibility()
        else:
            self.notice.hide()
            self._sync_zoom()
            self.view.setFocus()

    def _error(self, message, *, frame_error=False):
        if self.is_ui_hidden:
            self.restore_ui_visibility()
        self.frame_error = frame_error
        self.notice.setText(message)
        self.notice.show()

    def open_file(self):
        title = self.text('打开序列中的任意一帧', 'Open any image in the sequence')
        folder = str(self.file_list[0].parent) if self.file_list else ''
        filters = self.text('图片', 'Images') + ' (*.png *.jpg *.jpeg *.exr *.tif *.tiff *.bmp *.webp *.tga *.gif);;*'
        path, _ = W.QFileDialog.getOpenFileName(self, title, folder, filters)
        if path:
            self.load_sequence(path)

    def dragEnterEvent(self, event):
        if any(url.isLocalFile() for url in event.mimeData().urls()):
            event.acceptProposedAction()
            self.view.over = True
            self.view.update()

    def dragLeaveEvent(self, event):
        self.view.over = False
        self.view.update()

    def dropEvent(self, event):
        self.view.over = False
        self.view.update()
        for url in event.mimeData().urls():
            if url.isLocalFile():
                if self.load_sequence(url.toLocalFile()):
                    event.acceptProposedAction()
                break

    def load_sequence(self, source):
        # Validate before touching the old session, so a failed drop isn't destructive.
        try:
            files, labels = discover(source)
            first = read_image_custom(files[0])
            if first.isNull():
                raise OSError(files[0].name)
        except (OSError, ValueError, MemoryError) as exc:
            self._error(self.text('无法打开，原预览已保留：', 'Cannot open. Preview unchanged: ') + str(exc))
            return False
        self._set_playing(False)
        self.notice.hide()
        self.frame_error = False
        self.file_list = files
        self.current_index = 0
        self.waiting = False
        self.timeline.reset(labels)
        self.cache.reset(files, first)
        self.timeline.mark_cached(0, True)
        self.view.show_image(first)
        self.fit_to_window()
        self.update_language()
        self.cache.request(0, 0, self.timeline.out_point)
        self.view.setFocus()
        return True

    def refresh_sequence(self):
        if self.file_list:
            source = next((p for p in self.file_list if p.is_file()), self.file_list[0])
            self.load_sequence(source)

    def clear_sequence(self):
        self.restore_ui_visibility()
        self._set_playing(False)
        self.progress_timer.stop()
        self.cache.reset()
        self.file_list = []
        self.current_index = 0
        self.waiting = False
        self.timeline.reset([])
        self.view.show_image(G.QImage())
        self.view.set_zoom()
        self.update_language()

    def change_background(self):
        self.view.background = self.bottom_widget.background.currentData()
        self.view.update()
        self.view.setFocus()

    def _sync_zoom(self):
        self.bottom_widget.sync_zoom(self.view.zoom)

    def apply_manual_zoom(self):
        combo = self.bottom_widget.zoom
        text = combo.currentText().strip()
        if text == combo.itemText(0):
            self.fit_to_window()
        else:
            try:
                scale = float(text.rstrip('%')) / 100
                if not math.isfinite(scale) or scale <= 0:
                    raise ValueError
            except ValueError:
                self._sync_zoom()
            else:
                self.view.set_zoom(scale)
        self.view.setFocus()

    def fit_to_window(self):
        self.view.set_zoom()

    def actual_size(self):
        self.view.set_zoom(1.0)

    @property
    def can_export(self):
        return (bool(self.file_list) and not self.waiting and not self.view.image.isNull()
                and self.export_thread is None and not self.closing)

    def _display(self, image):
        self.waiting = False
        if image.isNull():
            self._set_playing(False)
            self._error(self.text('无法解码：', 'Cannot decode: ') + self.file_list[self.current_index].name,
                        frame_error=True)
        elif self.frame_error:
            # A good frame resolves a decoder error, not a failed open, refresh or export.
            self.frame_error = False
            self.notice.hide()
        self.view.show_image(image)
        self.btn_hide_ui.setEnabled(not image.isNull())
        self.title_bar.export.setEnabled(self.can_export)
        if not self.is_ui_hidden:
            self.bottom_widget.sync_frame(self)

    def _cache_progress(self):
        if self.file_list and not self.closing and not self.is_ui_hidden:
            self.bottom_widget.sync_cache(self)
            self.timeline.update()

    @Slot(int)
    def _frame_ready(self, index):
        if self.closing:
            return
        image = self.cache.images[index]
        self.timeline.mark_cached(index, not image.isNull())
        if len(self.cache.images) == len(self.file_list):
            self.progress_timer.stop()
            self._cache_progress()
        elif not self.progress_timer.isActive():
            self.progress_timer.start()
        if index == self.current_index:
            self._display(image)
            if self.is_playing and not self.timer.isActive():
                self._schedule_tick(reset=True)

    def _request(self, index):
        self.current_index = index
        t = self.timeline
        image = self.cache.request(index, t.in_point, t.out_point)
        if image is not None:
            self._display(image)
        else:
            self.waiting = True
            self.title_bar.export.setEnabled(False)
            t.index = index
            t.update()

    def seek_to_frame(self, index):
        if self.file_list:
            self._set_playing(False)
            self._request(max(0, min(index, len(self.file_list) - 1)))

    def range_changed(self):
        if self.file_list:
            if self.is_playing and self.timeline.in_point == self.timeline.out_point:
                self.jump_in()
            self.timeline.update()
            self.cache.request(self.current_index, self.timeline.in_point, self.timeline.out_point)

    def mark_in_point(self):
        self.timeline.in_point = min(self.current_index, self.timeline.out_point)
        self.range_changed()

    def mark_out_point(self):
        self.timeline.out_point = max(self.current_index, self.timeline.in_point)
        self.range_changed()

    def reset_range(self):
        self.timeline.in_point = 0
        self.timeline.out_point = max(0, len(self.file_list) - 1)
        self.range_changed()

    def jump_in(self):
        self.seek_to_frame(self.timeline.in_point)

    def jump_out(self):
        self.seek_to_frame(self.timeline.out_point)

    def _adjacent(self, direction):
        return advance(self.current_index, self.timeline.in_point, self.timeline.out_point, direction)

    def next_frame(self):
        self.seek_to_frame(self._adjacent(1))

    def prev_frame(self):
        self.seek_to_frame(self._adjacent(-1))

    def update_timer_interval(self):
        rate = self.bottom_widget.fps.currentData()
        self.settings.setValue('last_fps', rate)
        self.fps = float(rate)
        if self.is_playing:
            self._schedule_tick(reset=True)
        if self.file_list:
            self.bottom_widget.sync_frame(self)
        self.view.setFocus()

    def toggle_playback(self):
        if not self.file_list:
            return
        if self.timeline.in_point == self.timeline.out_point:
            self.jump_in()
            return
        self._set_playing(not self.is_playing)

    def _set_playing(self, play):
        if self.is_playing == play:
            return
        self.is_playing = play
        self.bottom_widget.sync_play(self)
        if play:
            self._schedule_tick(reset=True)
        else:
            self.timer.stop()

    def _schedule_tick(self, reset=False):
        # Accumulate deadlines rather than rounding every 29.97/60 fps interval down.
        # Python 3.11 on Windows: monotonic() uses 15.6 ms GetTickCount64 ticks.
        # perf_counter() uses QueryPerformanceCounter, also for 60/90/120 fps.
        now = perf_counter()
        if reset or self.deadline < now - 1 / self.fps:
            self.deadline = now
        self.deadline += 1 / self.fps
        self.timer.start(max(1, round((self.deadline - now) * 1000)))

    def _tick(self):
        if not self.is_playing or self.waiting:
            return
        self._request(self._adjacent(1))
        # A cache miss resumes from _frame_ready, instead of outrunning the decoder.
        if self.is_playing and not self.waiting:
            self._schedule_tick()

    def show_help_dialog(self):
        show_help(self)

    def open_export_dialog(self):
        if not self.can_export:
            return
        self._set_playing(False)
        t = self.timeline
        bounds = f'{t.labels[t.in_point]} – {t.labels[t.out_point]}'
        dialog = ExportDialog(self, self.view.image.size(), self.fps, bounds)
        try:
            if not dialog.exec():
                return
            files = self.file_list[t.in_point:t.out_point + 1] if dialog.selection.isChecked() else self.file_list
            fmt = dialog.format.currentText()
            params = dialog.params()
        finally:
            dialog.deleteLater()
        ext = '.' + fmt.lower()
        prefix = FRAME.sub(r'\1', files[0].stem).rstrip(' ._-')
        default = files[0].with_name((prefix + '_' if prefix else '') + 'export' + ext)
        path, _ = W.QFileDialog.getSaveFileName(self, self.text('保存文件', 'Save as'), str(default), f'{fmt} (*{ext})')
        if not path:
            return
        if Path(path).suffix.lower() != ext:
            path += ext
            if Path(path).exists():
                answer = W.QMessageBox.question(self, 'FramePreviewer', self.text('覆盖文件？', 'Replace file?') + '\n' + path)
                if answer != W.QMessageBox.StandardButton.Yes:
                    return
        if Path(path).absolute() in self.file_list:
            self._error(self.text('不能覆盖源帧。', 'Cannot replace a source frame.'))
            return
        self.start_export(files, path, params)

    def start_export(self, files, path, params):
        if self.export_thread is not None:
            return
        tr = self.text
        worker = self.export_thread = ExportWorker(files, path, params)
        progress = self.progress_dialog = W.QProgressDialog(tr('正在导出…', 'Exporting…'), tr('取消', 'Cancel'), 0, 100, self)
        progress.setWindowTitle(tr('导出序列', 'Export sequence'))
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.setMinimumWidth(350)
        progress.setAutoClose(False)
        progress.setAutoReset(False)
        progress.canceled.connect(worker.cancel)
        worker.progress.connect(progress.setValue)
        worker.finished.connect(self._export_finished)
        self.title_bar.export.setEnabled(False)
        progress.show()
        worker.start()

    @Slot()
    def _export_finished(self):
        worker, self.export_thread = self.export_thread, None
        self.progress_dialog.hide()
        self.progress_dialog.deleteLater()
        self.title_bar.export.setEnabled(self.can_export)
        worker.deleteLater()
        if self.closing or worker.cancelled.is_set():
            return
        if worker.error:
            self._error(self.text('导出失败：', 'Export failed: ') + worker.error[:300])
        else:
            W.QMessageBox.information(self, self.text('导出完成', 'Export complete'), str(worker.target))


def main():
    if sys.platform == 'win32':
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('YueMoon.FramePreviewer')
    app = W.QApplication(sys.argv)
    app.setApplicationName('FramePreviewer')
    app.setApplicationVersion(VERSION.lstrip('v'))
    app.setStyle('Fusion')
    viewer = SequenceViewer()
    app.setWindowIcon(viewer.windowIcon())
    app.aboutToQuit.connect(viewer.shutdown)
    usable = viewer.screen().availableGeometry().size()
    viewer.resize(viewer.size().boundedTo(usable * .9))
    if len(sys.argv) > 1:
        viewer.load_sequence(sys.argv[1])
    viewer.show()
    return app.exec()


if __name__ == '__main__':
    sys.exit(main())
