# 构建与测试 · Build and test

推荐使用 64 位 Python 3.11，在项目根目录执行以下 PowerShell 命令。普通图片预览使用 PyQt6；`requirements.txt` 还包括 EXR 解码和视频导出依赖。

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m unittest discover -s tests -v
.\.venv\Scripts\python FramePreviewer.py
```

## Windows 单文件版

```powershell
.\.venv\Scripts\python -m pip install pyinstaller
.\.venv\Scripts\python -m PyInstaller --onefile --windowed --name FramePreviewer --icon FramePreviewer.ico --version-file windows-version.txt --add-data "LICENSE:." --add-data "ZZBox-LICENSE.md:." --add-data "THIRD-PARTY-NOTICES.md:." --add-data "licenses:licenses" --collect-data imageio_ffmpeg --exclude-module PySide6 FramePreviewer.py
```

输出为 `dist/FramePreviewer.exe`。发布时按版本重命名，例：`FramePreviewer_v3.0.exe`。版本号位于 `updates.py`，Windows 文件属性来自 `windows-version.txt`。

## 使用说明

- 文件夹内同前缀、相同扩展名的图片组成序列。`shot_0001.png`、`shot_0002.png`、`shot_0004.png` 会连续播放三帧，不会补出第 3 帧。
- 时间轴上方的 RAM 计数表示已解码帧数。切换序列、成功刷新、清空或退出时释放缓存。Windows 可用内存不足时会暂停预载并在内存释放后继续。`!` 表示有图片无法解码。
- 导出读取磁盘上的源文件，请保留素材。H.264 输出要求宽高为偶数；透明 MOV 使用 QTRLE，GIF 的时间精度为 0.01 秒。EXR 的预览与导出均使用 Gamma 2.2 的 8 位转换，不是原始 HDR 数据。
- 右键点击版本号可手动检查更新或关闭启动检查。默认从 GitHub 获取最新正式版信息，无需登录，不上传图片，不自动安装。更新入口改编自 [ZZBox](https://github.com/YueMoon99/ZZBox)，见 [MIT 许可](../ZZBox-LICENSE.md)。
- 支持系统托盘时，关闭窗口会暂停播放并收到托盘。双击托盘图标恢复，按 `Ctrl+Q` 完全退出。
