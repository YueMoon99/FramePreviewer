# FramePreviewer v3.0 · 许可与源码

Copyright (c) 2026 舟午YueMoon。FramePreviewer v3.0 采用 [GNU GPL 第 3 版](LICENSE)（`GPL-3.0-only`），不提供担保。[本版源码](https://github.com/YueMoon99/FramePreviewer/tree/v3.0) · [构建与测试](docs/build.md)

以下列出 Windows x64 单文件版使用的组件及其源码来源。各组件保留各自的版权与许可，许可文本随源码及 EXE 一同提供。

| 组件与源码 | 许可说明 |
| --- | --- |
| [CPython 3.11.7](https://www.python.org/downloads/release/python-3117/) | [Python 许可及附带组件](licenses/Python.txt) |
| [PyQt6 6.12.1](https://pypi.org/project/PyQt6/6.12.1/#files) · [PyQt6-sip 13.13.1](https://pypi.org/project/PyQt6-sip/13.13.1/#files) | [GPLv3](LICENSE) · [SIP 许可](licenses/PyQt6-sip.txt) |
| [Qt 6.12.1](https://download.qt.io/archive/qt/6.12/6.12.1/) | 未修改的 Qt 动态库，见 [LGPLv3](licenses/Qt-LGPL-3.0.txt) 和 [GPLv3](LICENSE)。可在 Python 环境中替换兼容库后重新构建。 |
| [NumPy 2.4.6](https://github.com/numpy/numpy/tree/v2.4.6) | [NumPy 及其依赖](licenses/NumPy.txt) |
| [OpenCV 4.14.0](https://github.com/opencv/opencv/tree/4.14.0) · [opencv-python-headless 4.14.0.94](https://pypi.org/project/opencv-python-headless/4.14.0.94/#files) | [Python 打包许可](licenses/OpenCV-Python.txt) · [OpenCV 和第三方组件](licenses/OpenCV-components.txt) |
| [imageio-ffmpeg 0.8.2](https://pypi.org/project/imageio-ffmpeg/0.8.2/#files) | [BSD 2-Clause](licenses/imageio-ffmpeg.txt) |
| [FFmpeg 9.0.2](https://ffmpeg.org/releases/ffmpeg-9.0.2.tar.xz) | [GPLv3 或更高版本](LICENSE)。由 imageio-ffmpeg 提供的 [Gyan Windows essentials 构建](https://www.gyan.dev/ffmpeg/builds/)，未经修改，作为独立进程调用。可用 `ffmpeg -buildconf` 查看编译选项。 |
| [PyInstaller 6.22.3](https://github.com/pyinstaller/pyinstaller/tree/v6.22.3) | [打包工具及引导程序例外条款](licenses/PyInstaller.txt) |
| [ZZBox](https://github.com/YueMoon99/ZZBox) | 标题栏链接、版本检查与部分样式改编自 ZZBox，见 [MIT 许可](ZZBox-LICENSE.md)。 |
