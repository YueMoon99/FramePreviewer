"""Window chrome. Neither bar is part of the preview drawing surface."""
from canvas import Timeline
from release_links import ReleaseLinks
from qt import C, G, Qt, W
from style import Choice, INK, MUTED, button, icon, label, row, rule


BACKGROUNDS = (
    ('grid', '透明网格', 'Grid'), ('#000000', '纯黑', 'Black'), ('#ffffff', '纯白', 'White'),
    ('#00ff00', '纯绿', 'Green'), ('#ff0000', '纯红', 'Red'), ('#0000ff', '纯蓝', 'Blue'),
)
RATES = ('10', '12', '15', '23.976', '24', '25', '29.97', '30', '48', '50', '59.94', '60', '90', '120')


def hint(widget, text):
    widget.setToolTip(text)
    widget.setAccessibleName(text.split('  ')[0])


class Header(ReleaseLinks):
    def __init__(self, viewer):
        super().__init__(viewer)
        self.setObjectName('bar')
        self.setFixedHeight(42)
        self.origin = None
        line = row(self, (14, 0, 8, 0), 4)
        mark = label()
        mark.setPixmap(viewer.windowIcon().pixmap(18, 18))
        line.addWidget(mark)
        line.addSpacing(4)
        line.addWidget(label('FramePreviewer', 'brand'))
        line.addSpacing(4)
        line.addWidget(self.ver)
        line.addWidget(self.star)
        line.addSpacing(4)
        self.divider = rule()
        self.open = button('open', viewer.open_file, '')
        self.reload = button('refresh', viewer.refresh_sequence)
        self.clear = button('clear', viewer.clear_sequence)
        self.focus = button('focus', viewer.toggle_ui_visibility, 'subtle')
        self.export = button('export', viewer.open_export_dialog, 'primary')
        self.more = button('more', self.menu_at_button)
        self.language = button('globe', viewer.switch_language, '')
        self.help = button('help', viewer.show_help_dialog, '')
        self.minimum = button('min', viewer.showMinimized)
        self.maximum = button('max', self.maximize)
        self.close_btn = button('close', viewer.close, 'close')
        for control in (self.divider, self.open, self.reload, self.clear):
            line.addWidget(control)
        line.addStretch(1)
        for control in (self.language, self.help, self.focus, self.export, self.more, rule(),
                        self.minimum, self.maximum, self.close_btn):
            line.addWidget(control)
        self.menu = W.QMenu(self)
        self.actions = []
        for callback in (viewer.refresh_sequence, viewer.clear_sequence, viewer.switch_language,
                         viewer.show_help_dialog, viewer.force_quit):
            if len(self.actions) in (2, 4):
                self.menu.addSeparator()
            action = self.menu.addAction('')
            action.triggered.connect(callback)
            self.actions.append(action)

    def sync(self, viewer):
        tr = viewer.text
        loaded = bool(viewer.file_list)
        self.sync_links()
        small = viewer.width() < 740
        compact = viewer.width() < 860
        for control in (self.divider, self.open, self.focus, self.export, self.more):
            control.setVisible(loaded)
        self.reload.setVisible(loaded and not compact)
        self.clear.setVisible(loaded and not compact)
        self.language.setVisible(not loaded)
        self.help.setVisible(not loaded)
        self.focus.setEnabled(loaded and not viewer.view.image.isNull())
        self.export.setEnabled(viewer.can_export)
        self.open.setText('' if small else tr('打开', 'Open'))
        self.focus.setText(tr('纯画面', 'Hide UI'))
        self.export.setText('' if small else tr('导出', 'Export'))
        self.language.setText(tr('English', '简体中文'))
        self.help.setText(tr('快捷键', 'Shortcuts'))
        hint(self.open, tr('打开序列', 'Open sequence') + '  Ctrl+O')
        hint(self.reload, tr('刷新序列', 'Reload sequence') + '  F5')
        hint(self.clear, tr('清空预览，不删除文件', 'Clear preview, keep files'))
        hint(self.focus, tr('隐藏界面，按 Esc 恢复', 'Hide UI, press Esc to restore') + '  H')
        hint(self.export, tr('导出序列', 'Export sequence') + '  Ctrl+E')
        hint(self.more, tr('更多选项', 'More options'))
        hint(self.minimum, tr('最小化', 'Minimize'))
        hint(self.close_btn, tr('最小化到托盘', 'Hide to tray') if viewer.tray_icon else tr('关闭', 'Close'))
        self.sync_maximized(viewer)
        for action, text in zip(self.actions, (tr('刷新序列', 'Reload sequence') + '\tF5',
                                               tr('清空预览', 'Clear preview'), self.language.text(),
                                               self.help.text() + '\tF1', tr('完全退出', 'Quit') + '\tCtrl+Q')):
            action.setText(text)

    def sync_maximized(self, viewer):
        enlarged = viewer.isMaximized()
        self.maximum.setIcon(icon('restore' if enlarged else 'max'))
        hint(self.maximum, viewer.text('还原', 'Restore') if enlarged else viewer.text('最大化', 'Maximize'))

    def menu_at_button(self):
        self.menu.popup(self.more.mapToGlobal(C.QPoint(self.more.width() - self.menu.sizeHint().width(), 38)))

    def maximize(self):
        win = self.window()
        win.showNormal() if win.isMaximized() else win.showMaximized()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.maximize()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            window = self.window()
            if not window.windowHandle().startSystemMove():
                self.origin = event.globalPosition().toPoint() - window.pos()

    def mouseMoveEvent(self, event):
        if self.origin is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.window().move(event.globalPosition().toPoint() - self.origin)

    def mouseReleaseEvent(self, event):
        self.origin = None


class Filename(W.QLabel):
    """Do not let a long path or source number determine the minimum window size."""
    def __init__(self, role=''):
        super().__init__()
        self.setObjectName(role)
        self.setSizePolicy(W.QSizePolicy.Policy.Ignored, W.QSizePolicy.Policy.Preferred)
        self.setTextFormat(Qt.TextFormat.PlainText)

    def paintEvent(self, event):
        p = G.QPainter(self)
        text = self.fontMetrics().elidedText(self.text(), Qt.TextElideMode.ElideMiddle, self.width())
        p.setPen(self.palette().windowText().color())
        p.drawText(self.rect(), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, text)
        p.end()


class Dock(W.QFrame):
    def __init__(self, viewer):
        super().__init__()
        self.setObjectName('dock')
        layout = W.QVBoxLayout(self)
        layout.setSpacing(0)
        layout.setContentsMargins(0, 0, 0, 0)
        self.keys = W.QWidget()
        shortcuts = row(self.keys, (20, 12, 12, 12), 8)
        self.key_names = []
        for key in ('Space', '← →', 'I  O', 'H'):
            caption = label(role='muted')
            shortcuts.addWidget(label(key, 'key'))
            shortcuts.addWidget(caption)
            shortcuts.addSpacing(12)
            self.key_names.append(caption)
        shortcuts.addStretch()
        layout.addWidget(self.keys)
        self.controls = W.QWidget()
        layout.addWidget(self.controls)
        main = W.QVBoxLayout(self.controls)
        main.setContentsMargins(16, 9, 16, 10)
        main.setSpacing(6)
        info = row(space=10)
        stack = label()
        stack.setPixmap(icon('frames', MUTED).pixmap(18, 18))
        info.addWidget(stack)
        self.name = Filename()
        self.details = label(role='muted')
        self.ram = label(role='ram')
        self.background = Choice(130)
        for color, _, _ in BACKGROUNDS:
            pix = G.QPixmap(16, 16)
            pix.fill(G.QColor('#383e49' if color == 'grid' else color))
            if color == 'grid':
                painter = G.QPainter(pix)
                for x in range(4):
                    for y in range(x % 2, 4, 2):
                        painter.fillRect(4*x, 4*y, 4, 4, G.QColor('#a0a8b4'))
                painter.end()
            self.background.addItem(G.QIcon(pix), '', color)
        self.background.currentIndexChanged.connect(viewer.change_background)
        self.zoom = Choice(106, ('', '10%', '25%', '50%', '75%', '100%', '150%', '200%', '400%'))
        self.zoom.setEditable(True)
        self.zoom.setInsertPolicy(W.QComboBox.InsertPolicy.NoInsert)
        self.zoom.setCompleter(None)
        self.zoom.lineEdit().setMaxLength(16)
        self.zoom.lineEdit().returnPressed.connect(viewer.apply_manual_zoom)
        self.zoom.activated.connect(viewer.apply_manual_zoom)
        info.addWidget(self.name, 1)
        info.addWidget(self.details)
        info.addWidget(self.ram)
        info.addSpacing(4)
        info.addWidget(self.background)
        info.addWidget(self.zoom)
        main.addLayout(info)
        self.timeline = Timeline()
        self.timeline.seek.connect(viewer.seek_to_frame)
        self.timeline.changed.connect(viewer.range_changed)
        main.addWidget(self.timeline)
        # Equal side columns keep the play button centered at any window width.
        transport = W.QGridLayout()
        transport.setContentsMargins(0, 0, 0, 0)
        transport.setColumnStretch(0, 1)
        transport.setColumnStretch(2, 1)
        main.addLayout(transport)
        readout = row(space=9)
        self.position = Filename('position')
        self.position.setMaximumWidth(108)
        self.elapsed = label(role='mono')
        readout.addWidget(self.position, 1)
        readout.addWidget(self.elapsed)
        readout.addStretch(1)
        transport.addLayout(readout, 0, 0)
        middle = row(space=6)
        self.first = button('first', viewer.jump_in)
        self.prev = button('prev', viewer.prev_frame)
        self.play = button('play', viewer.toggle_playback, 'play', size=38)
        self.next = button('next', viewer.next_frame)
        self.last = button('last', viewer.jump_out)
        for control in (self.first, self.prev, self.play, self.next, self.last):
            middle.addWidget(control)
        transport.addLayout(middle, 0, 1)
        edit = row(space=3)
        edit.addStretch()
        self.mark_in = button('in', viewer.mark_in_point)
        self.mark_out = button('out', viewer.mark_out_point)
        self.reset = button('reset', viewer.reset_range)
        self.fps = Choice(96)
        for value in RATES:
            self.fps.addItem(value + ' fps', value)
        saved = str(viewer.settings.value('last_fps', '25'))
        self.fps.setCurrentIndex(RATES.index(saved if saved in RATES else '25'))
        self.fps.currentIndexChanged.connect(viewer.update_timer_interval)
        for control in (self.mark_in, self.mark_out, self.reset, self.fps):
            edit.addWidget(control)
        transport.addLayout(edit, 0, 2)
        self.grip = W.QSizeGrip(self)
        self.grip.setFixedSize(14, 14)
        self.play_icon, self.pause_icon = icon('play', INK), icon('pause', INK)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.grip.move(self.width() - self.grip.width(), self.height() - self.grip.height())
        self.elapsed.setVisible(self.width() >= 765)
        self.details.setVisible(self.width() >= 730)

    def sync(self, viewer):
        tr = viewer.text
        loaded = bool(viewer.file_list)
        self.keys.setVisible(not loaded)
        self.controls.setVisible(loaded)
        for item, text in zip(self.key_names, (tr('播放 / 暂停', 'Play / pause'), tr('逐帧', 'Step'),
                                              tr('设置入点 / 出点', 'Mark in / out'), tr('纯画面', 'Hide UI'))):
            item.setText(text)
        for i, (_, cn, en) in enumerate(BACKGROUNDS):
            self.background.setItemText(i, tr(cn, en))
        self.zoom.setItemText(0, tr('适应窗口', 'Fit'))
        self.sync_zoom(viewer.view.zoom)
        hint(self.background, tr('透明区域背景', 'Background for transparency'))
        hint(self.zoom, tr('缩放比例，可输入百分比', 'Zoom, type a percentage') + '  F / 1')
        hint(self.fps, tr('播放帧率', 'Playback rate'))
        hint(self.first, tr('跳到入点', 'Go to in') + '  Home')
        hint(self.last, tr('跳到出点', 'Go to out') + '  End')
        hint(self.prev, tr('上一帧', 'Previous frame') + '  ←')
        hint(self.next, tr('下一帧', 'Next frame') + '  →')
        hint(self.mark_in, tr('设为入点', 'Mark in') + '  I')
        hint(self.mark_out, tr('设为出点', 'Mark out') + '  O')
        hint(self.reset, tr('重置范围', 'Reset range') + '  R')
        hint(self.position, tr('源帧号', 'Source frame'))
        hint(self.elapsed, tr('已播放时间', 'Elapsed time'))
        self.sync_play(viewer)
        self.sync_cache(viewer)

    def sync_cache(self, viewer):
        cache = viewer.cache
        count = len(cache.images) - cache.failures
        total = len(viewer.file_list)
        text = f'RAM  {count}/{total}'
        tip = viewer.text('已缓存', 'Cached') + f'  {cache.size / 1024**2:,.1f} MiB'
        if cache.retry.isActive():
            text = viewer.text('内存不足 · 缓存暂停', 'RAM low · paused')
            tip += viewer.text('，内存释放后自动继续', '. Will resume when more RAM is free.')
        elif cache.failures:
            text += '  !'
            tip += viewer.text('，无法读取：', ', unreadable: ') + str(cache.failures)
        self.ram.setText(text)
        self.ram.setToolTip(tip)

    def sync_play(self, viewer):
        self.play.setIcon(self.pause_icon if viewer.is_playing else self.play_icon)
        text = viewer.text('暂停', 'Pause') if viewer.is_playing else viewer.text('播放', 'Play')
        hint(self.play, text + '  Space')

    def sync_zoom(self, zoom):
        if zoom is None:
            self.zoom.setCurrentIndex(0)
            self.zoom.setEditText(self.zoom.itemText(0))
        else:
            self.zoom.setEditText(f'{zoom * 100:.5g}%')

    def sync_frame(self, viewer):
        i = viewer.current_index
        path = viewer.file_list[i]
        self.name.setText(path.name)
        self.name.setToolTip(str(path))
        self.position.setText('#' + self.timeline.labels[i])
        minutes, ms = divmod(round(i * 1000 / viewer.fps), 60000)
        self.elapsed.setText(f'{minutes:02}:{ms // 1000:02}.{ms % 1000:03}')
        size = viewer.view.image.size()
        dimensions = f'{size.width()} × {size.height()}' if size.isValid() and not size.isEmpty() else '—'
        self.details.setText(f'{dimensions}    ·    {len(viewer.file_list)}' + viewer.text(' 帧', ' frames'))
        self.timeline.index = i
        self.timeline.update()
