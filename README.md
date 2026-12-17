# FramePreviewer v3.0 · 序列帧预览器

把渲染目录里的任意一帧拖进窗口，就能看整段动画，不用先转成视频。支持 PNG、JPG、TIFF、WebP 和 EXR 等图片序列。

[下载 Windows x64 版](https://github.com/YueMoon99/FramePreviewer/releases/tag/v3.0) · [English](#english) · [反馈问题](https://github.com/YueMoon99/FramePreviewer/issues)

![FramePreviewer v3.0：预览 96 帧动画，时间轴显示源帧号、循环选区和 RAM 缓存进度](docs/images/preview.png)

## 预览和导出

- 按 `空格` 播放或暂停，`←` `→` 逐帧查看。按 `I` 和 `O` 标记一段动作，循环检查衔接，`R` 恢复整段。
- 按 `H` 隐藏界面，只保留画面和原图的透明度。拖动可移动窗口，按 `Esc` 或右键恢复。
- 按 `Ctrl+E` 导出选区或完整序列，支持 MP4、MOV 和 GIF。需要透明背景时，选 MOV 并勾选「保留透明通道」。

<details>
<summary>查看透明 MOV 导出设置</summary>

![MOV 导出窗口：保留 Alpha 通道并只导出第 1014 至 1084 帧](docs/images/export-mov.png)

</details>

## 实现

FramePreviewer 用 Python 和 Qt 6 构建。它按文件名末尾的数字排序，跳过缺号，后台并行解码并将整段序列保留在 RAM 中。看到 `RAM 96/96` 就表示这 96 帧都已就绪，循环和拖动时间轴无需重新读盘。重新渲染后按 `F5` 刷新。

OpenCV 和 NumPy 将 EXR 转成 8 位预览图，FFmpeg 按预览顺序编码。内存用量取决于解码后的尺寸，100 帧 4K RGBA 图片约需 3.1 GiB。

## 从源码运行

下载 EXE 可直接运行。若想修改源码，Windows 下用 Python 3.11 在项目目录执行：

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python FramePreviewer.py
```

## English

Drop one frame to preview the whole sequence. FramePreviewer sorts numbered files, skips gaps and decodes the frames into RAM for repeat playback. Press `Space` to play, `I` / `O` to loop a range, or `H` to hide the controls while preserving transparency. `Esc` restores the interface. Export MP4, MOV or GIF with `Ctrl+E`.

[Windows x64 download](https://github.com/YueMoon99/FramePreviewer/releases/tag/v3.0) · [构建与测试 / Build and test](docs/build.md) · [GPL-3.0-only](LICENSE) · [第三方许可](THIRD-PARTY-NOTICES.md)

---

[舟午 YueMoon](https://github.com/YueMoon99) · [哔哩哔哩](https://space.bilibili.com/223633562) · [YouTube](https://www.youtube.com/@YueMoon99) · [支持开发 / Support](https://www.creem.io/payment/prod_1P9jWo3dzuXhPZOzIegw9f)
