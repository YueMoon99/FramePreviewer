from media import GIF_MAX_FPS
from updates import VERSION, PROJECT_URL, RELEASES_URL
from qt import G, W, Qt
from style import INK, Choice, button, row, label


class Check(W.QCheckBox):
    def paintEvent(self, event):
        super().paintEvent(event)
        if self.isChecked():
            painter = G.QPainter(self)
            painter.setRenderHint(G.QPainter.RenderHint.Antialiasing)
            painter.setPen(G.QPen(G.QColor(INK), 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            y = self.height() // 2
            painter.drawLine(5, y, 8, y + 3)
            painter.drawLine(8, y + 3, 13, y - 3)
            painter.end()


class ExportDialog(W.QDialog):
    def __init__(self, parent, size, fps, bounds):
        super().__init__(parent)
        tr = parent.text
        self.setMinimumWidth(412)
        self.setWindowTitle(tr('导出序列', 'Export sequence'))
        v = W.QVBoxLayout(self)
        v.setContentsMargins(24, 22, 24, 22)
        v.setSpacing(14)
        v.addWidget(label(self.windowTitle(), 'title'))
        form = W.QFormLayout()
        form.setSpacing(12)
        form.setFieldGrowthPolicy(W.QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        v.addLayout(form)
        self.format = Choice(140, ('MP4', 'MOV', 'GIF'))
        form.addRow(tr('格式', 'Format'), self.format)
        dims = row()
        self.dims = []
        for value in (size.width(), size.height()):
            field = W.QSpinBox()
            field.setRange(1, 16384)
            field.setValue(value)
            field.setButtonSymbols(W.QAbstractSpinBox.ButtonSymbols.NoButtons)
            field.setFixedWidth(65)
            self.dims.append(field)
            dims.addWidget(field)
        dims.insertWidget(1, label('×', 'muted'))
        dims.addWidget(button(None, lambda: self.scale_by(.5), 'subtle', '½'))
        dims.addWidget(button(None, lambda: self.scale_by(2), 'subtle', '2×'))
        form.addRow(tr('尺寸', 'Size'), dims)
        dims.addStretch()
        self.fps = W.QDoubleSpinBox()
        self.fps.setButtonSymbols(W.QAbstractSpinBox.ButtonSymbols.NoButtons)
        self.fps.setDecimals(3)
        self.fps.setRange(0.1, 240)
        self.fps.setValue(fps)
        self.fps.setSuffix(' fps')
        form.addRow(tr('帧率', 'Frame rate'), self.fps)
        self.bitrate = W.QSpinBox()
        self.bitrate.setButtonSymbols(W.QAbstractSpinBox.ButtonSymbols.NoButtons)
        self.bitrate.setRange(1, 999999)
        self.bitrate.setValue(8000)
        self.bitrate.setSuffix(' kb/s')
        form.addRow(tr('码率', 'Bit rate'), self.bitrate)
        self.colors = Choice(100, ['4', '8', '16', '32', '64', '128', '256'])
        self.colors.setCurrentText('128')
        form.addRow(tr('颜色数', 'Colors'), self.colors)
        self.alpha = Check(tr('保留透明通道 · 无损 QTRLE', 'Preserve alpha · Lossless QTRLE'))
        v.addWidget(self.alpha)
        self.selection = Check(tr('仅导出选区', 'In/Out only') + '    ' + bounds)
        self.selection.setChecked(True)
        v.addWidget(self.selection)
        self.size_error = tr('H.264 的宽和高都必须是偶数。', 'H.264 requires even dimensions.')
        self.rate_error = tr(f'GIF 帧率不能超过 {GIF_MAX_FPS} fps。', f'GIF supports up to {GIF_MAX_FPS} fps.')
        self.invalid = label()
        self.invalid.setStyleSheet('color:#ffb09e')
        v.addWidget(self.invalid)
        bottom = row()
        bottom.addStretch()
        bottom.addWidget(button(None, self.reject, '', tr('取消','Cancel')))
        self.save = button('export', self.accept, 'primary', tr('选择位置…', 'Save as…'))
        bottom.addWidget(self.save)
        v.addLayout(bottom)
        self.form = form
        self.format.currentIndexChanged.connect(self.sync)
        self.alpha.toggled.connect(self.sync)
        self.fps.valueChanged.connect(self.sync)
        for dim in self.dims:
            dim.valueChanged.connect(self.sync)
        self.sync()

    def scale_by(self, factor):
        for field in self.dims:
            field.setValue(round(field.value() * factor))

    def sync(self):
        fmt = self.format.currentText()
        self.alpha.setVisible(fmt == 'MOV')
        h264 = fmt == 'MP4' or (fmt == 'MOV' and not self.alpha.isChecked())
        self.form.setRowVisible(self.colors, fmt == 'GIF')
        self.form.setRowVisible(self.bitrate, h264)
        error = ''
        if h264 and any(d.value() % 2 for d in self.dims):
            error = self.size_error
        elif fmt == 'GIF' and self.fps.value() > GIF_MAX_FPS:
            error = self.rate_error
        self.invalid.setText(error)
        self.invalid.setVisible(bool(error))
        self.save.setEnabled(not error)

    def params(self):
        return dict(width=self.dims[0].value(), height=self.dims[1].value(),
                    fps=self.fps.value(), bitrate=self.bitrate.value(), colors=int(self.colors.currentText()),
                    alpha=self.format.currentText() == 'MOV' and self.alpha.isChecked())


def show_help(parent):
    tr = parent.text
    dialog = W.QDialog(parent)
    dialog.setWindowTitle(tr('快捷键与帮助', 'Shortcuts and help'))
    v = W.QVBoxLayout(dialog)
    v.setContentsMargins(24, 22, 24, 22)
    v.setSpacing(12)
    v.addWidget(label(f'FramePreviewer {VERSION}', 'title'))
    for key, cn, en in [
        ('Ctrl+O  /  F5', '打开序列 / 刷新', 'Open sequence / reload'),
        ('Space  /  ← →', '播放或暂停 / 逐帧', 'Play or pause / step'),
        ('I  /  O  /  R', '入点 / 出点 / 重置范围', 'Mark in / out / reset range'),
        ('Home  /  End', '跳转到入点 / 出点', 'Jump to in / out'),
        ('F  /  1', '适应窗口 / 原始大小', 'Fit / actual size'),
        ('H  /  Esc', '纯画面 / 恢复界面', 'Image only / restore UI'),
        ('Ctrl+E  /  Ctrl+Q', '导出 / 完全退出', 'Export / quit'),
    ]:
        line = row()
        line.addWidget(label(key, 'key'))
        line.addStretch()
        line.addWidget(label(tr(cn, en)))
        v.addLayout(line)
    tip = label(tr('单击画面播放，滚轮缩放，拖动平移。拖动时间轴两端调整选区。\n纯画面下拖动可移动窗口，右键或 Esc 恢复界面。',
                   'Click to play, scroll to zoom, drag to pan. Drag the range handles.\nIn image-only mode, drag to move; right-click or Esc to restore.'), 'info')
    v.addWidget(tip)
    v.addWidget(label(tr('左键点击顶部版本号查看发布页，右键检查更新。',
                         'Click the version for releases; right-click to check for updates.'), 'info'))
    about = label()
    about.setTextFormat(Qt.TextFormat.RichText)
    about.setOpenExternalLinks(True)
    links = [(tr('主页','Website'), tr('http://yuemoon.vip/', 'http://yuemoon.vip/en/')),
             (tr('哔哩哔哩','YouTube'), tr('https://space.bilibili.com/223633562', 'https://www.youtube.com/@YueMoon99')),
             ('GitHub', PROJECT_URL)]
    about.setText('舟午YueMoon &nbsp; ' + ' &nbsp; '.join(f'<a style="color:#65e0bb" href="{url}">{name}</a>' for name,url in links))
    v.addWidget(about)
    download = label(role='muted')
    download.setTextFormat(Qt.TextFormat.RichText)
    download.setOpenExternalLinks(True)
    text = tr('从 GitHub 官方发布页免费下载', 'Free download from the official GitHub releases page')
    download.setText(f'<a style="color:#65e0bb" href="{RELEASES_URL}">{text}</a>'
                     f' &nbsp; · &nbsp; <a style="color:#aab5c2" href="{PROJECT_URL}/blob/{VERSION}/LICENSE">GPL-3.0-only</a>')
    v.addWidget(download)
    v.addWidget(button(None, dialog.accept, 'subtle', tr('关闭','Close')))
    dialog.exec()
    dialog.deleteLater()
