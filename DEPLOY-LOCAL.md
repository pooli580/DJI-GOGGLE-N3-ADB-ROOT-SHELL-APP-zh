# N3 ROOT 本机部署记录

日期：2026-12-09　设备：DJI Goggles N3，固件 `01.00.09.00`（build 29024，项目标注 **0900 supported**）
仓库：`Rhys-liuliu/DJI-GOGGLE-N3-ADB-ROOT-SHELL-APP`（上游 E420Z，AGPL-3.0）
位置：`C:\Users\lkwang\Desktop\dsh\DJI-GOGGLE-N3-ADB-ROOT-SHELL-APP`

## 当前状态

| 项 | 结果 |
|---|---|
| pywebview 控制台 | 运行中（管理员），窗口 `N3 ROOT — DJI Goggles N3` |
| USB | Connected（VID_2CA3&PID_0020，7 个接口，MI03–MI07 已绑 libusb-win32） |
| ROOT | 运行中，`192.168.60.2:4444`，`uid=0 context=u:r:dji_services:s0` |
| ADB | 在线，`987654321ABCDEF  device  e3t_zv300`，`uid=0 context=u:r:su:s0` |
| USB 组成 | `rndis,mass_storage,bulk,acm,adb`，`init.svc.adbd=running` |
| ffmpeg | `tools\ffmpeg.exe` 9.1，NVENC h264/hevc/av1 可用 |
| 固件读取 | `getprop dji.prop.external_version` = `01.00.09.00` |

## 环境

- Python **3.12.16**：仓库内 conda 环境 `.venv312`（不污染系统 Python 3.11/3.13）
- 依赖：`pywebview 6.2.1`、`pythonnet 3.2.1`、`clr_loader`、`Pillow 13`、`customtkinter 6.0`、`bottle`、**`numpy 2.5.5`**
- WebView2 Runtime：`158.0.4370.61`（系统已有）
- adb：`C:\Users\lkwang\AppData\Local\CJS701-AndroidToolchain\platform-tools\adb.exe`（1.0.41 / 37.0.3）
- ffmpeg：下载 gyan.dev essentials 静态版，只取 `ffmpeg.exe`+`ffprobe.exe` 到 `tools\`

## 启动方式

双击仓库根目录的 **`启动 N3 ROOT.cmd`**（或 `start-n3root.ps1`）。会弹 UAC，必须允许：

- 静态 RNDIS 地址 `192.168.60.1/24` 需要管理员；
- `dji_blackbox` 的 libusb payload 也按管理员环境验证过。

原版 `Start N3 ROOT.cmd` / `run.ps1` 依赖 `py -3.12`，本机没有 py 启动器，会直接报找不到 Python，所以另加了上面的入口。

## 连接流程（眼镜重启后需重做）

1. USB-C **数据线**接眼镜并开机；关闭 DJI Assistant 2（窗口/托盘/后台服务都会占 USB 接口）。
2. 启动 `启动 N3 ROOT.cmd`。
3. Connection → **Start root**：走 `dji_blackbox` 起 `:4444` 的 uid 0 shell（session-only，重启即失效）。
4. Connection → **Enable ADB**：切 USB 组成为 `...,adb` 并拉起 root adbd。
5. E420Z / Goggles Stream / Mods 按需使用。

`192.168.60.1` 是用 `netsh` 加的持久地址，重启 Windows 后仍在；但眼镜重启后 root/ADB 都要重新点。

## 实测踩到的坑（已在本机绕过，未改上游核心逻辑）

1. **`/data/local/tmp` 不存在**：`/data/local` 整个没有，`n3ctl.push_file()` 的落点直接失败，日志只显示 `Pushing usb_adb.sh...` 后无下文。先 `mkdir -p /data/local/tmp; chmod 777`。
2. **`busybox nc -l` 后台收不到**：`push_file()` 用 `(setsid nc -l -p 9010 &)` 做接收端，实测端口不监听（`netstat` 无 9010，PC 侧 `10061` 拒绝），因为 4444 的 shell 是 `nc` 派生的、子进程会被回收。改为 **base64 分段写入**（shell 本身是 root，`base64 -d` 可用）。
3. **CRLF 破坏 shebang**：仓库 checkout 出来的 `usb_adb.sh` 是 CRLF，`#!/system/bin/sh\r` 无法执行。写入前 `tr -d '\r'` 归一化后 MD5 与本地一致才能跑。
4. **非管理员时静默失败**：`try_static_link()` 加地址失败只报一句，payload 实际已写入 237 字节但无人监听。必须提权。

这些步骤已固化到 `deploy_root_elevated.py`，可重复执行（幂等：已起 root / 已有 adb 时跳过）。

## 未做 / 注意

- **未安装任何 mod**：`n3mods.so`、`n3live`、`n3h264live`、菜单注入都要写 `/vendor`（临时 remount rw）。属于改设备分区，留给你在 Mods & UI 里自行点。
- **绝不写 `/system`**：dm-verity mode 2 + `restart_on_corruption`，写坏无解砖。项目本身也只用 `/vendor` 和 `/data`。
- Goggles Stream 60 Mbps 需要眼镜内部录制/即时回放关闭，否则会被 preflight 拦下并给出提示。
- 无 O4 飞机时 UI、root shell、PC→Goggles 都可用；Goggles Stream 需要眼镜编码器有画面源。
- 主题/背景功能需要本地放一份官方 `libew_gls_stock.so`（仓库不附带，smoke 测试报 `stock lib: missing`）。
