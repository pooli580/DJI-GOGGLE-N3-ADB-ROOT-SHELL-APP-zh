# Goggles Stream 实测记录

日期：2026-12-09
设备：DJI Goggles N3，固件 01.00.09.00（build 29024），ADB root 已开
主机：Windows，Python 3.12（`.venv312`），ffmpeg 9.1-essentials（`tools\ffmpeg.exe`）
结论：**能出画面**，走 lcd 直连 VENC 通道。

## 一、最终结果

```
state=live  1080p H.264 High@5.2  ~11-12 fps  1.4-2.0 MB / 12 s
HTTP http://127.0.0.1:8771/stream.mp4 -> 分片 MP4（每帧一个 moof+mdat）
```

抓下来的分片 MP4 用 ffprobe 验证：`codec=h264 profile=High level=52 1920x1080 yuv420p`，
整段可解码 93 帧。抽帧见 `docs/gstream-frame.png`：眼镜当前屏幕全屏画面，
含十字准星、`NO Storage`、"连接 DJI O4 Air Unit 中…"、电压 0.0V、电量 90%。

`start → stop → start` 连续两轮回归通过：两轮均 live，每次 stop 后眼镜画面自动恢复。

## 二、两条通道，为什么必须用 lcd

| 模式 | 机制 | 实测 |
| --- | --- | --- |
| omx（默认） | 第二个 vc8000e 编码器 + `n3encstream.so` | **被拦**：内部 Graph1 编码器在跑，开第二个会崩 UI |
| lcd | LCDC writeback → `n3lcdcfeed.so` → `e3t_venc_test` → FIFO → nc | **可用**，输出整屏 1080p |

omx 被拦的证据（`logcat -d -s OMXVC8000Enc`）：

```
[Graph1] processBuffer:1399 input count 72540 → 72600
resolution:1920*1080  FPS: 50000/1000
```

即内部录制/编码图 Graph1 每秒稳定 +60 帧，第二个 OMX 编码器没有空位。
想走 omx 必须在眼镜里关掉录制/即时回放，让 Graph1 停下来。

## 三、设备侧流格式（干净）

直接抓 TCP 5573 的原始字节：

```
head: 00 00 00 01 67 64 00 34 ... 00 00 00 01 68 ... 00 00 00 01 65 ...
NAL:  [7 (SPS), 8 (PPS), 5 (IDR), 1 (slice), ...]
20 s / 2.84 MB ≈ 1.1 Mbps（静态 UI 画面）
```

标准 Annex-B，SPS（profile 0x64 高配、level 0x34=52）+ PPS + IDR 齐全，
所以 PC 端只需要转封装，不需要重编码。

## 四、修掉的三个坑

### 1. NVENC 探测误判（致命，直接导致无输出）

`_probe_nvenc()` 原来只看 `ffmpeg -encoders` 里有没有 `h264_nvenc`，有就当作可用。
本机驱动是 nvenc API 12.2，而 ffmpeg 9.1 要求 13.1：

```
[h264_nvenc] Driver does not support the required nvenc API version. Required: 13.1 Found: 12.2
[h264_nvenc] The minimum required Nvidia driver for nvenc is 610.00 or newer
```

结果 ffmpeg 一开编码就退出，前端表现为 `ffmpeg exited; no MP4 output.`。
现在改成**实编几帧**来判断：

```python
ffmpeg -f lavfi -i nullsrc=s=256x256:d=0.05 -c:v h264_nvenc -f null -
return out.returncode == 0
```

同时让 lcd 模式固定走 `-c copy`（lcd 出来的已是 1080p，重编码只会加延迟）。

### 2. 停止串流会拖崩眼镜 UI

tombstone 栈（`/data/tombstones/tombstone_02`）：

```
#03 libOmxDuss.so  dji::MdcSrcCompAllocator::release(void*)+220
#04 libOmxCore.so  dji::DjiPortBase::freeBuffer(OMX_BUFFERHEADERTYPE*)+456
#05 libOmxCore.so  OMXFreeBuffer+432
#06 n3lcdcfeed.so  omx_stop+164
#07 n3lcdcfeed.so  worker+500
#02 libc.so        je_free+108  →  #00 abort+112
```

`n3lcdcfeed.so` 在 `omx_stop` 里**重复释放 OMX buffer**，abort 把整个 `dji_glasses`
一起带走，眼镜黑屏。流运行时正常，只在停止时炸。
处理：`_cleanup()` 在 lcd 分支收尾后自动 `start_ui()` 拉回 stock UI（约 10 秒），
实测 stop 后 UI 必然恢复。

### 3. 第二次 Start 会黑屏

`StreamBuffer.close()` 把 `closed=True` 写死且不重置，HTTP server 又一直复用同一个
buffer 实例，于是 stop→start 之后 MSE 拿不到新的 init segment。
处理：`_cleanup()` 里 `shutdown()` + `server_close()` 并置 `httpd=None`，
下次 `start()` 新建 buffer 和 server。

## 五、复现

```powershell
cd C:\Users\lkwang\Desktop\dsh\DJI-GOGGLE-N3-ADB-ROOT-SHELL-APP
# GUI 里 Goggles Stream 页把模式切到 lcd，再点 Start；或：
$env:N3_GSTREAM_MODE='lcd'
& .\.venv312\python.exe app\webapp.py
```

页面里 `http://127.0.0.1:8771/stream.mp4` 直接播放；界面需以管理员运行（root shell 走 USB 通道）。

## 六、尚未覆盖

- **omx 模式未跑通**：需要先在眼镜里关闭录制/即时回放，本次未验证。
- **帧率约 11-12 fps**：`e3t_venc_test` 的 `late_cnt` 全中，HAL 层每帧约 85 ms；
  `frame_rate` 配的 60 与实测不符，日志另有 `Failed to parse venc::frame_rate_num`
  的告警，说明该字段名不是这个版本认的。想上更高帧率要改 JSON 字段名（`frame_rate_num` /
  `frame_rate_den`）再试。
- **停止必崩 UI**：属于 mod 自身的 double free，当前靠自动恢复兜底，没有从根上消除。
- 眼镜显示"连接 DJI O4 Air Unit 中…"，说明当前没有飞机关联，画面是眼镜自己的 UI，
  不是飞机图传画面。
