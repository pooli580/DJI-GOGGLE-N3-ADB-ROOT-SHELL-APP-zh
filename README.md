# N3 ROOT · 中文汉化版（Apple 风格界面重设计）

> **本仓库是 [Rhys-liuliu/DJI-GOGGLE-N3-ADB-ROOT-SHELL-APP](https://github.com/Rhys-liuliu/DJI-GOGGLE-N3-ADB-ROOT-SHELL-APP) 的中文汉化分支**，并在汉化基础上把整个 Web 控制台重做成浅色、Apple 风格的界面。
> 设备侧的 root 注入、mod 安装、视频隧道等能力**完全沿用上游**，没有改动任何业务逻辑。

<p align="center">
  <img src="docs/zh/connect.png" width="880" alt="N3 ROOT 中文汉化版 — 连接页">
</p>

<p align="center">
  <a href="https://github.com/pooli580/DJI-GOGGLE-N3-ADB-ROOT-SHELL-APP-zh/releases/latest"><img alt="release" src="https://img.shields.io/github/v/release/pooli580/DJI-GOGGLE-N3-ADB-ROOT-SHELL-APP-zh?label=release&color=0a84ff"></a>
  <img alt="license" src="https://img.shields.io/badge/license-AGPL--3.0-22c55e">
  <img alt="upstream" src="https://img.shields.io/badge/upstream-v1.7.0-7c3aed">
  <img alt="language" src="https://img.shields.io/badge/%E7%95%8C%E9%9D%A2-%E4%B8%AD%E6%96%87-0a84ff">
  <img alt="platform" src="https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-1f2937">
</p>

---

## 一、和原版的区别

| 维度 | 原版（upstream） | 本仓库（汉化 + 重设计） |
| --- | --- | --- |
| **界面语言** | 英文 | **全中文**：导航、标题、按钮、状态、提示、错误信息 |
| **视觉风格** | 深色霓虹 / 终端感 | 浅色 Apple 风格：材质分层、柔和投影、11–26px 圆角、低饱和配色 |
| **动效** | 常规 CSS 过渡 | 弹簧式过渡、导航指示块滑动、页面淡入、可中断动画 |
| **下拉控件** | 浏览器原生 `<select>` | 自绘浅色下拉面板（原生 `<select>` 仍是数据源） |
| **排版** | 系统默认字阶 | 统一字阶与行高，标题/正文/等宽数字分级 |
| **设备能力** | root 注入、mod、视频隧道 | **完全一致，零改动** |

一句话：**换的是皮和语言，动的是文案和样式，不碰设备侧逻辑。**

## 二、文件级改动

新增：

- `app/web/apple.css` — 设计系统底座（令牌、材质、排版、导航、卡片、动效）
- `app/web/apple-light.css` — 浅色主题覆盖层
- `app/web/apple-select.js` — 自绘下拉（拦截原生弹层，选值后照常派发 `change`）

修改：

- `app/web/index.html` — 新增 2 个 `<link>`、1 个 `<script>`，以及全站中文文案
- `app/web/pc-goggles.html`、`app/web/goggles-stream.html` — 中文化

**没有改动**：`app/web/app.js` 的交互逻辑、`n3ctl.py`、`gstream.py`、`mods.py`、`theme_builder.py`、`exploit/`、`mods/*.c` 等所有设备侧代码。

> 也就是说：把这三张 CSS/JS 文件删掉、`index.html` 回退到上游版本，程序行为与上游完全一致。

## 三、汉化范围

- 全部页面文案：连接、E420Z、Sparrow2、PC → 眼镜、Goggles Stream、Root 终端、Mods 与界面、日志、设置
- 所有按钮、状态胶囊（USB / ROOT / ADB）、提示条、确认弹窗、错误信息
- 首次运行检查清单、危险操作警告
- 本文档

英文原版 README 保留在 [`README.en.md`](README.en.md)，方便与上游对照。

## 四、界面预览

| 连接 | PC → 眼镜 |
| --- | --- |
| ![连接](docs/zh/connect.png) | ![PC 串流](docs/zh/pc.png) |

| 设置 | 命令面板 |
| --- | --- |
| ![设置](docs/zh/settings.png) | ![命令面板](docs/zh/palette.png) |

## 五、运行

**环境**：Windows 10/11、Python 3.12、ffmpeg（`tools/ffmpeg.exe`、`tools/ffprobe.exe`，约 210 MB，未随仓库分发）

> 也可以直接下载 [Releases](https://github.com/pooli580/DJI-GOGGLE-N3-ADB-ROOT-SHELL-APP-zh/releases/latest) 里打包好的源码压缩包，解压后同样需要自备 ffmpeg 和 Python 环境。

```powershell
python -m venv .venv312
.venv312\Scripts\pip install -r requirements.txt
```

然后双击 `启动 N3 ROOT.cmd`，或：

```powershell
.venv312\Scripts\python.exe app\webapp.py
```

首次运行会弹出环境检查清单，确认后进入主界面。

## 六、使用前提

- 眼镜需通过 USB 连接，且系统已启动（能枚举出 RNDIS 网卡）
- 首次 root 需要管理员权限
- 具体固件版本、风险与免责说明，见上游 [`README.en.md`](README.en.md) 与 `docs/`

## 七、许可

AGPL-3.0，见 [LICENSE](LICENSE)。原始版权归上游作者所有；本仓库的汉化与界面重设计同样以 AGPL-3.0 发布。

## 八、致谢

- 上游项目：[Rhys-liuliu/DJI-GOGGLE-N3-ADB-ROOT-SHELL-APP](https://github.com/Rhys-liuliu/DJI-GOGGLE-N3-ADB-ROOT-SHELL-APP)
- 设计参考：Apple Human Interface Guidelines 与 WWDC《Designing Fluid Interfaces》的 Web 落地实践
