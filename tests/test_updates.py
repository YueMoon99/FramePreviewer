import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from qt import C, G, W, Qt
from FramePreviewer import SequenceViewer
if C.__name__.startswith('PyQt'):
    from PyQt6.QtTest import QTest
else:
    from PySide6.QtTest import QTest


class UpdateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = W.QApplication.instance() or W.QApplication([])

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.settings = C.QSettings(str(self.root / 'prefs.ini'), C.QSettings.Format.IniFormat)
        self.w = SequenceViewer(self.settings, tray=False)
        self.addCleanup(self.w.close)
        self.w.show()
        self.app.processEvents()

    def test_header_and_links(self):
        h = self.w.title_bar
        self.assertIn('v3.0', self.w.windowTitle())
        self.assertEqual(h.ver.text(), 'v3.0')
        self.assertEqual(h.star.text(), '★ 去 GitHub 点个星')
        with patch.object(G.QDesktopServices, 'openUrl') as op:
            h.star.click()
            h.ver.click()
            self.assertEqual([c.args[0].toString() for c in op.call_args_list], [
                'https://github.com/YueMoon99/FramePreviewer',
                'https://github.com/YueMoon99/FramePreviewer/releases/latest'])
        self.w.switch_language()
        self.assertEqual(h.star.text(), '★ Star on GitHub')
        self.assertIn('right-click', h.ver.toolTip().lower())

    def test_official_release_page_when_api_is_limited(self):
        import updates
        page = 'Release FramePreviewer v2.2 · YueMoon99/FramePreviewer · GitHub'
        url = updates.PROJECT_URL + '/releases/tag/FramePreviewer'
        self.assertEqual(updates.parse_release_page(url, page).tag, 'v2.2')
        self.assertIsNone(updates.parse_release_page('https://example.org/releases/tag/FramePreviewer', page))
        self.assertIsNone(updates.parse_release_page(updates.PROJECT_URL, page))

    def test_release_version_and_title_fallback(self):
        import updates
        self.assertEqual(updates.VERSION, 'v3.0')
        old = updates.parse_release({'tag_name': 'FramePreviewer', 'name': 'FramePreviewer v2.2'})
        self.assertEqual(old.tag, 'v2.2')
        self.assertFalse(old.newer)
        self.assertFalse(updates.parse_release({'tag_name': 'v3.0.0'}).newer)
        self.assertTrue(updates.parse_release({'tag_name': 'FramePreviewer-v3.0.1'}).newer)
        self.assertTrue(updates.parse_release({'tag_name': 'v3.10'}).newer)
        for data in (None, [], {}, {'tag_name': 'foo'}, {'tag_name': 'v4.0', 'prerelease': True},
                     {'tag_name': 'v4.0', 'draft': True}):
            self.assertIsNone(updates.parse_release(data))

    def test_menu_check_and_persistence(self):
        import updates
        h = self.w.title_bar
        self.assertTrue(h.auto_check.isChecked())
        h.auto_check.trigger()
        self.assertFalse(h.auto_check.isChecked())
        other = SequenceViewer(self.settings, tray=False)
        self.addCleanup(other.close)
        self.assertFalse(other.title_bar.auto_check.isChecked())
        rel = updates.parse_release({'tag_name':'v3.1', 'body':'New frames\nnotes',
                                     'html_url': updates.PROJECT_URL + '/releases/tag/v3.1'})
        with patch('updates.fetch_latest', return_value=rel) as fetch:
            other.title_bar.check_updates()
            fetch.assert_not_called()
            h.check_now.trigger()
            for _ in range(60):
                QTest.qWait(10)
                if h.ver.property('hasUpdate'):
                    break
            fetch.assert_called_once()
        self.assertIn('v3.0 → v3.1', h.ver.text())
        self.assertIn('有新版本', h.ver.text())
        self.assertIn('New frames', h.ver.toolTip())
        with patch.object(G.QDesktopServices, 'openUrl') as op:
            h.ver.click()
            self.assertEqual(op.call_args.args[0].toString(), updates.PROJECT_URL + '/releases/tag/v3.1')
        self.w.resize(640,380)
        self.w.switch_language()
        self.app.processEvents()
        self.assertEqual(self.w.width(),640)
        self.assertTrue(h.star.isVisible())
        self.assertTrue(h.ver.property('hasUpdate'))

    def test_manual_failure_does_not_affect_pure_mode(self):
        path = self.root / 'image.png'
        image = G.QImage(24, 32, G.QImage.Format.Format_ARGB32)
        image.fill(G.QColor(120, 10, 20, 127))
        self.assertTrue(image.save(str(path)))
        self.assertTrue(self.w.load_sequence(path))
        h=self.w.title_bar
        with patch('updates.fetch_latest',return_value=None):
            h.check_now.trigger()
            self.w.toggle_ui_visibility()
            QTest.qWait(90)
            self.assertTrue(self.w.is_ui_hidden)
            self.assertFalse(h.ver.isVisible())
            self.assertEqual([c for c in self.w.findChildren(W.QWidget) if c.isVisible()], [self.w.view])
            self.w.restore_ui_visibility()
            self.assertIn('GitHub', h.ver.toolTip())
            self.assertFalse(h.ver.property('hasUpdate'))
