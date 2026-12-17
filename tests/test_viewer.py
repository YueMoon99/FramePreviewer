import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from qt import C, G, W, Qt
from FramePreviewer import SequenceViewer
if C.__name__.startswith('PyQt'):
    from PyQt6.QtTest import QTest
else:
    from PySide6.QtTest import QTest


class ViewerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = W.QApplication.instance() or W.QApplication([])
        cls.app.setStyle('Fusion')

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for series, red in [('a', 60), ('b', 150)]:
            for i in range(6):
                img = G.QImage(160, 80, G.QImage.Format.Format_RGBA8888)
                img.fill(G.QColor(red, i, 20, 127))
                img.setPixelColor(0, 0, G.QColor('transparent'))
                img.save(str(self.root / f'{series}{i:04}.png'))
        settings = C.QSettings(str(self.root / 'test.ini'), C.QSettings.Format.IniFormat)
        self.w = SequenceViewer(settings=settings, tray=False)
        self.addCleanup(self.w.close)
        self.w.resize(800, 520)
        self.w.show()
        self.w.activateWindow()
        self.app.processEvents()
        self.w.load_sequence(self.root / 'a0003.png')
        self.app.processEvents()

    def test_pure_mode_transparency_and_esc(self):
        w = self.w
        w.view.background = 'red'
        w.btn_hide_ui.click()
        self.app.processEvents()
        self.assertTrue(w.is_ui_hidden)
        self.assertTrue(w.title_bar.isHidden() and w.bottom_widget.isHidden())
        self.assertEqual(w.view.geometry(), w.rect())
        shot = w.grab().toImage()
        for i in (0, shot.height() - 1):
            self.assertEqual(shot.pixelColor(0, i).alpha(), 0)
        self.assertEqual(shot.pixelColor(shot.rect().center()).alpha(), 127)
        QTest.keyClick(w, Qt.Key.Key_Space)
        self.assertTrue(w.is_playing)
        QTest.keyClick(w, Qt.Key.Key_Escape)
        self.app.processEvents()
        self.assertFalse(w.is_ui_hidden)
        self.assertTrue(w.title_bar.isVisible() and w.bottom_widget.isVisible())
        self.assertEqual(w.view.background, 'red')
        self.assertTrue(w.is_playing)

    def test_drag_window_does_not_toggle_play(self):
        w = self.w
        w.toggle_ui_visibility()
        self.app.processEvents()
        pos = w.pos()
        center = w.view.rect().center()
        QTest.mousePress(w.view, Qt.MouseButton.LeftButton, pos=center)
        QTest.mouseMove(w.view, center + C.QPoint(25, 20))
        QTest.mouseRelease(w.view, Qt.MouseButton.LeftButton, pos=center)
        self.assertNotEqual(w.pos(), pos)
        self.assertFalse(w.is_playing)

    def test_restore_and_clear(self):
        w = self.w
        w.toggle_ui_visibility()
        w.hide()
        w.restore_panel()
        self.assertFalse(w.is_ui_hidden)
        w.toggle_ui_visibility()
        w.clear_sequence()
        self.assertFalse(w.is_ui_hidden)
        self.assertEqual(w.timeline.out_point, 0)
        self.assertEqual(w.timeline.labels, [])
        self.assertTrue(w.view.image.isNull())
        self.assertFalse(w.btn_hide_ui.isEnabled())

    def test_cache_survives_loops_and_pure_mode_without_source_files(self):
        # Delete only this test's generated frames once resident. Playback must not reopen them.
        w = self.w
        for _ in range(100):
            if len(w.cache.images) == len(w.file_list):
                break
            QTest.qWait(10)
        self.assertIn('6/6', w.bottom_widget.ram.text())
        for frame in w.file_list:
            frame.unlink()
        w.toggle_ui_visibility()
        w.toggle_playback()
        for step in range(1, 15):
            w._tick()
            self.assertFalse(w.waiting)
            self.assertEqual(w.view.image.pixelColor(1, 1).green(), step % 6)
        w.toggle_playback()
        w.restore_ui_visibility()
        self.assertEqual(w.timeline.index, w.current_index)
        self.assertEqual(w.bottom_widget.name.text(), 'a0002.png')
        self.assertEqual(len(w.cache.images), 6)
        self.assertTrue(w.notice.isHidden())

    def test_old_cache_cannot_replace_new_sequence(self):
        w = self.w
        w.load_sequence(self.root / 'b0000.png')
        w.seek_to_frame(5)
        for _ in range(100):
            QTest.qWait(10)
            if w.view.image.pixelColor(1, 1).green() == 5:
                break
        pixel = w.view.image.pixelColor(1, 1)
        self.assertEqual((pixel.red(), pixel.green()), (150, 5))

    def test_narrow_bilingual_and_shortcuts(self):
        w = self.w
        w.switch_language()
        w.resize(680, 420)
        self.app.processEvents()
        self.assertEqual(w.width(), 680)
        self.assertTrue(w.btn_hide_ui.isVisible())
        w.seek_to_frame(2)
        QTest.keyClick(w, Qt.Key.Key_I)
        w.seek_to_frame(4)
        QTest.keyClick(w, Qt.Key.Key_O)
        QTest.keyClick(w, Qt.Key.Key_Right)
        self.assertEqual(w.current_index, 2)
        QTest.keyClick(w, Qt.Key.Key_Left)
        self.assertEqual(w.current_index, 4)
        QTest.keyClick(w, Qt.Key.Key_H)
        self.assertTrue(w.is_ui_hidden)
        QTest.keyClick(w, Qt.Key.Key_H)
        self.assertFalse(w.is_ui_hidden)

    def test_drag_both_handles_from_same_point(self):
        t = self.w.timeline
        self.w.seek_to_frame(3)
        self.w.mark_in_point()
        self.w.mark_out_point()
        start = C.QPoint(t.frame_x(3) + 4, t.height() - 10)
        end = C.QPoint(t.frame_x(5), t.height() - 10)
        QTest.mousePress(t, Qt.MouseButton.LeftButton, pos=start)
        QTest.mouseMove(t, end)
        QTest.mouseRelease(t, Qt.MouseButton.LeftButton, pos=end)
        self.assertEqual((t.in_point, t.out_point), (3, 5))

    def test_broken_open_does_not_destroy_sequence(self):
        w = self.w
        prior = w.file_list
        self.assertFalse(w.load_sequence(self.root / 'gone001.png'))
        self.assertEqual(w.file_list, prior)
        self.assertFalse(w.view.image.isNull())

    def test_help_points_to_free_official_download_in_both_languages(self):
        from unittest.mock import patch
        messages = []

        def capture(dialog):
            messages.append(' '.join(item.text() for item in dialog.findChildren(W.QLabel)))
            return 0

        with patch.object(W.QDialog, 'exec', capture):
            self.w.show_help_dialog()
            self.w.switch_language()
            self.w.show_help_dialog()
        self.assertIn('免费下载', messages[0])
        self.assertIn('Free download', messages[1])
        for message in messages:
            self.assertIn('https://github.com/YueMoon99/FramePreviewer/releases/latest', message)
            self.assertNotIn('禁止倒卖', message)
            self.assertNotIn('unauthorized resale', message)

    def test_pure_keeps_zoom_and_has_no_other_widgets(self):
        w = self.w
        w.view.set_zoom(1.25)
        w.view.pan = C.QPointF(-15, 20)
        w.toggle_ui_visibility()
        self.app.processEvents()
        self.assertEqual([c for c in w.findChildren(W.QWidget) if c.isVisible()], [w.view])
        QTest.mouseClick(w.view, Qt.MouseButton.RightButton)
        self.assertFalse(w.is_ui_hidden)
        self.assertEqual(w.view.pan, C.QPointF(-15, 20))
        self.assertEqual(w.view.zoom, 1.25)

    def test_broken_middle_frame_stops_without_empty_screen_prompt(self):
        w = self.w
        (self.root / 'b0001.png').write_bytes(b'not an image')
        self.assertTrue(w.load_sequence(self.root / 'b0000.png'))
        w.toggle_playback()
        for _ in range(80):
            QTest.qWait(10)
            if not w.is_playing:
                break
        self.assertFalse(w.is_playing)
        self.assertEqual(w.current_index, 1)
        self.assertTrue(w.notice.isVisible())
        self.assertFalse(w.view.empty.isVisible())
        self.assertFalse(w.btn_hide_ui.isEnabled())
        w.next_frame()
        for _ in range(80):
            QTest.qWait(10)
            if not w.waiting:
                break
        self.assertEqual(w.view.image.pixelColor(1, 1).green(), 2)
        self.assertTrue(w.btn_hide_ui.isEnabled())
        self.assertFalse(w.notice.isVisible())

    def test_drop_and_zoom_entry(self):
        w = self.w
        files = C.QMimeData()
        files.setUrls([C.QUrl.fromLocalFile(str(self.root / 'b0002.png'))])
        args = (Qt.DropAction.CopyAction, files, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
        self.app.sendEvent(w, G.QDragEnterEvent(w.rect().center(), *args))
        drop = G.QDropEvent(C.QPointF(w.rect().center()), *args)
        self.app.sendEvent(w, drop)
        self.assertTrue(drop.isAccepted())
        self.assertEqual(w.file_list[0].name, 'b0000.png')
        for text, expected in (('125', 1.25), ('0', 1.25), ('nan', 1.25)):
            edit = w.bottom_widget.zoom.lineEdit()
            edit.setFocus()
            edit.selectAll()
            QTest.keyClicks(edit, text)
            QTest.keyClick(edit, Qt.Key.Key_Return)
            self.assertEqual(w.view.zoom, expected)
        QTest.keyClick(w, Qt.Key.Key_F)
        self.assertIsNone(w.view.zoom)

    def test_one_frame_range_does_not_spin_or_play_outside_it(self):
        w = self.w
        w.seek_to_frame(3)
        w.mark_in_point()
        w.mark_out_point()
        w.seek_to_frame(5)
        w.toggle_playback()
        self.assertEqual(w.current_index, 3)
        self.assertFalse(w.timer.isActive())
        self.assertFalse(w.is_playing)

    def test_fps_and_language_persist_in_old_settings(self):
        w = self.w
        w.bottom_widget.fps.setCurrentText('29.97 fps')
        w.switch_language()
        self.assertEqual(w.settings.value('last_fps'), '29.97')
        other = SequenceViewer(settings=w.settings, tray=False)
        self.addCleanup(other.close)
        self.assertEqual(other.fps, 29.97)
        self.assertEqual(other.lang, 'en')

    def test_stale_signal_after_clear_does_not_repopulate_view(self):
        w = self.w
        w.seek_to_frame(5)
        w.clear_sequence()
        QTest.qWait(50)
        self.assertFalse(w.file_list)
        self.assertFalse(w.cache.images)
        self.assertTrue(w.view.image.isNull())
        self.assertEqual(w.timeline.labels, [])

    def test_export_waits_for_the_selected_frame_size(self):
        from unittest.mock import patch
        w = self.w
        for i, size in enumerate(((320, 180), (640, 480))):
            image = G.QImage(*size, G.QImage.Format.Format_RGB32)
            image.fill(G.QColor('green'))
            self.assertTrue(image.save(str(self.root / f'mixed{i}.png')))
        self.assertTrue(w.load_sequence(self.root / 'mixed0.png'))
        w.seek_to_frame(1)
        w.mark_in_point()
        w.mark_out_point()
        self.assertTrue(w.waiting)
        with patch('FramePreviewer.ExportDialog') as dialog:
            dialog.return_value.exec.return_value = 0
            w.open_export_dialog()  # The keyboard shortcut must also be gated.
            dialog.assert_not_called()
            self.assertFalse(w.title_bar.export.isEnabled())
            w.title_bar.sync(w)
            self.assertFalse(w.title_bar.export.isEnabled())
            for _ in range(100):
                QTest.qWait(10)
                if not w.waiting:
                    break
            self.assertTrue(w.title_bar.export.isEnabled())
            w.open_export_dialog()
            self.assertEqual(dialog.call_args.args[1], C.QSize(640, 480))

    def test_refresh_failure_remains_visible_during_playback(self):
        w = self.w
        w.file_list[0].write_bytes(b'bad frame')
        w.toggle_playback()
        w.refresh_sequence()
        self.assertTrue(w.notice.isVisible())
        for _ in range(100):
            QTest.qWait(10)
            if w.current_index > 0 and not w.waiting:
                break
        self.assertGreater(w.current_index, 0)
        self.assertFalse(w.waiting)
        self.assertTrue(w.is_playing)
        self.assertTrue(w.notice.isVisible())
        QTest.keyClick(w, Qt.Key.Key_Escape)
        self.assertFalse(w.notice.isVisible())

    def test_gif_rate_validation_does_not_change_video_rate(self):
        from dialogs import ExportDialog
        dialog = ExportDialog(self.w, C.QSize(320, 180), 120, '0 – 5')
        self.addCleanup(dialog.close)
        dialog.format.setCurrentText('GIF')
        self.assertFalse(dialog.save.isEnabled())
        self.assertIn('100', dialog.invalid.text())
        dialog.format.setCurrentText('MP4')
        self.assertEqual(dialog.fps.value(), 120)
        self.assertTrue(dialog.save.isEnabled())
        dialog.format.setCurrentText('GIF')
        dialog.fps.setValue(100)
        self.assertTrue(dialog.save.isEnabled())
        dialog.fps.setValue(100.001)
        self.assertFalse(dialog.save.isEnabled())

    def test_export_dialog_codecs_and_dimensions(self):
        from dialogs import ExportDialog
        dialog = ExportDialog(self.w, C.QSize(321, 200), 29.97, '1 – 2')
        self.addCleanup(dialog.close)
        self.assertFalse(dialog.save.isEnabled())
        dialog.format.setCurrentText('MOV')
        dialog.alpha.setChecked(True)
        self.assertTrue(dialog.save.isEnabled())
        self.assertTrue(dialog.params()['alpha'])
        self.assertTrue(dialog.bitrate.isHidden())
        dialog.format.setCurrentText('GIF')
        self.assertFalse(dialog.params()['alpha'])
        self.assertFalse(dialog.colors.isHidden())
        dialog.format.setCurrentText('MP4')
        dialog.scale_by(2)
        self.assertTrue(dialog.save.isEnabled())
        self.assertEqual(dialog.params()['width'], 642)
