"""Title bar release links, following ZZBox v0.9.0. See ZZBox-LICENSE.md."""
from threading import Thread

import updates
from qt import C, G, W, Qt, Signal, Slot
from style import button


class ReleaseLinks(W.QFrame):
    """Background checks never display dialogs or open a page without a click."""
    checked = Signal(object)

    def __init__(self, viewer):
        super().__init__()
        self.viewer = viewer
        self.ver = button(None, self.open_release, 'version', updates.VERSION, 26)
        self.star = button(None, self.open_project, 'star', size=26)
        self.ver.setFlat(True)
        self.star.setFlat(True)
        self.menu_updates = W.QMenu(self)
        self.check_now = self.menu_updates.addAction('')
        self.auto_check = self.menu_updates.addAction('')
        self.auto_check.setCheckable(True)
        self.auto_check.setChecked(viewer.settings.value('auto_check_updates', True, type=bool))
        self.auto_check.toggled.connect(self._save_auto_check)
        self.check_now.triggered.connect(lambda: self.check_updates(force=True))
        self.ver.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.ver.customContextMenuRequested.connect(self._context_menu)
        self.release = None
        self.running = self.manual = False
        self.result = ''
        self.checked.connect(self._on_update, Qt.ConnectionType.QueuedConnection)
        self.startup = C.QTimer(self)
        self.startup.setSingleShot(True)
        self.startup.timeout.connect(self.check_updates)
        self.startup.start(2200)
        self.reset_status = C.QTimer(self)
        self.reset_status.setSingleShot(True)
        self.reset_status.timeout.connect(self._reset_status)

    def _save_auto_check(self, enabled):
        self.viewer.settings.setValue('auto_check_updates', enabled)

    def _context_menu(self, pos):
        self.menu_updates.popup(self.ver.mapToGlobal(pos))

    def open_release(self):
        url = self.release.url if self.release else updates.RELEASES_URL
        G.QDesktopServices.openUrl(C.QUrl(url))

    def open_project(self):
        G.QDesktopServices.openUrl(C.QUrl(updates.PROJECT_URL))

    def check_updates(self, force=False):
        if self.viewer.closing or not (force or self.auto_check.isChecked()):
            return
        if force:
            self.startup.stop()
            self.reset_status.stop()
            self.manual = True
            self.result = 'checking'
            self.sync_links()
        if self.running:
            return
        self.running = True
        self.check_now.setEnabled(False)
        done = self.checked

        def fetch():
            release = updates.fetch_latest()
            try:
                done.emit(release)
            except RuntimeError:
                pass  # The application closed during a network request.

        Thread(target=fetch, name='FramePreviewer update', daemon=True).start()

    @Slot(object)
    def _on_update(self, release):
        self.running = False
        self.check_now.setEnabled(True)
        if self.viewer.closing or not (self.manual or self.auto_check.isChecked()):
            return
        self.result = ''
        if release is not None:
            self.release = release if release.newer else None
        if self.manual and (release is None or not release.newer):
            self.result = 'offline' if release is None else 'latest'
            self.reset_status.start(3400)
        self.manual = False
        self.sync_links()

    def _reset_status(self):
        self.result = ''
        self.sync_links()

    def sync_links(self):
        tr = self.viewer.text
        self.check_now.setText(tr('立即检查更新', 'Check for updates now'))
        self.auto_check.setText(tr('启动时自动检查更新', 'Check for updates on startup'))
        text = updates.VERSION
        tip = tr('点击查看发布页面，右键可检查更新', 'Click to open releases; right-click to check for updates')
        new = bool(self.release and not self.result)
        narrow = self.viewer.width() < 940
        if self.result == 'checking':
            text = tr('检查中…', 'Checking…')
        elif self.result == 'latest':
            text += tr(' · 已是最新版', ' · Up to date')
            tip = text + '\n' + tip
        elif self.result == 'offline':
            text += tr(' · 检查失败', ' · Check failed')
            tip = tr('暂时无法从 GitHub 获取版本信息，右键可重试', 'GitHub unavailable. Right-click to retry.')
        elif new:
            text += ' → ' + self.release.tag + tr(' · 有新版本', ' · update available')
            tip = tr('发现新版本 {}，点击打开下载页', 'Version {} is available. Click to open releases.').format(self.release.tag)
            notes = self.release.notes.strip().splitlines()
            if notes:
                tip += '\n' + notes[0][:160]
        if narrow and new:
            text = updates.VERSION + ' → ' + self.release.tag
        if self.viewer.width() < 740 and self.result:
            text = {'checking': '…', 'latest': updates.VERSION + ' ✓', 'offline': updates.VERSION + ' !'}[self.result]
        self.ver.setText(text)
        self.ver.setToolTip(tip)
        if self.ver.property('hasUpdate') != new:
            self.ver.setProperty('hasUpdate', new)
            self.ver.style().unpolish(self.ver)
            self.ver.style().polish(self.ver)
        star = tr('★ 去 GitHub 点个星', '★ Star on GitHub')
        self.star.setText('★ GitHub' if self.viewer.width() < 740 and self.viewer.file_list else star)
        self.star.setToolTip(tr('打开项目主页。觉得好用就顺手点个 Star，不用注册也能看', 'Open the FramePreviewer project on GitHub.'))
