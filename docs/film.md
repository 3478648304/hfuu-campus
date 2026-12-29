# 风从锦绣来 · 影像与机位

[首页](../README.md) · [离线导览](index.html) · [还原依据](reconstruction.md)

## 一镜到底

![从一期南门飞向教学楼](img/fly01.jpg)

从一期南门外起飞，向北飞过广场，沿教学楼右转。越过锦绣大道后，镜头绕过田径场和体育馆，沿活动中心、图书馆水庭和 35 栋飞向湖心岛。游泳馆从树后出现，最后从侧面拉高，回望两处校园。

**100 秒，1920 × 1080，恒定 60 fps，静音。** 全片一台虚拟相机，6,000 帧都按当前时刻的三维视角生成。没有切镜、光流补帧或照片推拉。这条航线用于展示模型，不能用于实际飞行。

| ![水庭和栈桥](img/fly08.jpg) | ![游泳馆前场](img/fly11.jpg) |
|:---|:---|
| 约 48 秒 · 图书馆水庭 | 约 80 秒 · 游泳馆 |

### 在地图上跟随镜头

打开 [离线导览](index.html) 可查看 12 个航拍位置。选择「播放本地成片」后，打开对应的本地 MP4，点击播放。北向上的地图用箭头标出相机位置和方向。镜头在片尾飞到总图以外，箭头停在图边。高度相对模型零平面计算。选取地点或缩略图可跳到对应时刻，选择「返回静帧」即可断开视频。

「分镜集」切换到 64 秒的多机位版本，能看到动物近景和馆内。页面按影片时长识别这两个版本，只在当前标签页读取视频。仓库附渲染图，MP4 留在本地。

### 在 Blender 中打开连续相机

在仓库根目录运行以下命令。脚本在当前进程添加一台有关键帧的相机，调整时间轴并检查取景。按空格预览，关闭时可直接放弃更改，原文件保持不变。动画较复杂，实体视图的实时播放速度取决于硬件。

```sh
blender --disable-autoexec build/HFUU-Campus.blend --python-exit-code 1 -P tools/flight_camera.py
```

相机轨迹见 [flight.py](../src/flight.py)。位置、航向、俯角、焦距与侧倾采用二阶连续的三次样条。帧 1 对应 0 秒，帧 6000 对应 99 秒又 59/60 秒。此命令只添加相机，人物与动物仍沿用模型中的局部动作时序。直接用 Cycles 渲染会得到另一种光照和材质效果。

### 复现航拍版

本片从 Blender 提取实例、网格、材质色和局部动作，使用独立 OpenGL 渲染器绘制。远景树冠采用按整段最近距离选定的简化网格，树干保留原形。湖面倒影在高度 0.044 米的水面重新投影。阴影使用静态深度图。远处细毛、花草、玻璃与灯光有简化。人物和动物的短动作按相机经过的时间安排，其他时间停在起止姿态。

生成和查看普通校园工程无需额外依赖。航拍渲染已用 NumPy 2.3.5、ModernGL 5.13.0 与 OpenCV 5.1.0 验证。下列可选流程还需要外部 Python 环境里的 NumPy、ModernGL 和 OpenCV，以及可创建 OpenGL 3.3 上下文的显卡。先在独立环境中安装依赖。命令中的 `build` 目录可改到空间充足的磁盘。

```sh
python -m pip install numpy moderngl opencv-python
blender -b --factory-startup --disable-autoexec build/HFUU-Campus.blend --python-exit-code 1 -P tools/flight_cache.py -- --out build/flight-cache
python tools/verify_flight.py --cache build/flight-cache
python tools/flight_gl.py --cache build/flight-cache --out build/flight-test --width 960 --shadow 4096 --times 0 8 27 48 60 69 80 99.9
```

抽样正常后生成全片。将每帧以 2560 × 1440、4 倍多重采样渲染，再缩小至 1080p。编码器用 Blender 的视频序列编辑器把连续图像写成 H.264 MP4。保留数 GB 用于渲染帧和缓存。

```sh
python tools/flight_gl.py --cache build/flight-cache --out build/flight-frames --width 2560 --output-width 1920 --samples 4 --shadow 8192
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tools/flight_encode.py -- --frames build/flight-frames --out build/flight.mp4
```

- 核验工具将相机与场景包围盒比较。大范围网格按三角形细分检查，低于 10 米的部分按 10 米估算。结果只适用于这份模型。
- 输出从 `00000.jpg` 至 `05999.jpg`。中断后用相同参数重跑可跳过已完成帧。修改了模型、分辨率或航线时，请使用新的缓存和输出目录。地图航线见 [flight.js](flight.js)，每半秒一个采样点，`start` 从 1 计，`still` 为从 0 计的静帧编号。
- 显卡内存有限时可把渲染宽度降至 1920，使用 `--samples 2 --shadow 4096`。若显卡无法创建所需上下文，仍可用上面的 Blender 相机查看航线。
- 只想测试编码时，可在编码命令后指定 `--count 120` 并选用独立输出名。在同一次 `flight_gl.py` 渲染接近结束时，可以在第二个终端给编码命令加 `--follow`，让编码器逐帧等待剩余画面。此选项要求首帧已经写入，单帧等待上限 90 秒。确认成片后可移除自行生成的临时帧和缓存。

## 64 秒分镜集

![树下捧着橡实的松鼠](img/squirrel.jpg)

从两处校区的远景切到一期门口，沿校训广场、连廊与树荫前行。二、三期的镜头沿建筑轴线走向图书馆，贴近水面的燕子接到湖上的天鹅。自行车经过泳馆外场，最后在门廊下遇见小黑猫。

### 边看影片边找机位

在电脑上打开 [导览页](index.html)，点击地图下方的「播放本地成片」，选取按下方镜头表剪辑的 64 秒横屏 MP4，再按播放键。地点、机位和缩略图会随影片切换。点击地图上的同一地点，可在附近的镜头之间轮换。点击「返回静帧」会关闭影片并保留当前位置。

页面直接播放你选取的本地文件，不会复制、上传或记住路径。若视频不在手边，仍可浏览全部 24 张镜头图。重新剪辑过的影片如改变时长或镜头顺序，需要同步调整 `route.js` 中的帧号和时长。

## 固定机位

所有机位都在同一份校园文件内。`tools/stations.py` 不带参数运行会列出 37 个机位、键名与世界位置。下方示例可渲染总平面、门廊近景和小猫的眼睛，输出文件已存在时会停止。

要对照入口题字，可以在命令中将机位列表替换为 `--shots southplate northstone letters`，对应 35 至 37 号固定相机。

```sh
blender -b --factory-startup --disable-autoexec build/HFUU-Campus.blend --python-exit-code 1 -P tools/stations.py
blender -b --factory-startup --disable-autoexec build/HFUU-Campus.blend --python-exit-code 1 -P tools/stations.py -- --shots plan porch eyes --frame 73 --width 1280 --samples 8 --out build/stills
```

机位的基础参数见 [shots.py](../src/shots.py)。下表列出影片使用的对应机位。镜头的运动路径、取样时间与光照见 [tour.py](../src/tour.py)，因此固定机位与影片中某一帧不一定完全相同。

| 序号 | 起点（秒） | 画面 | 机位 | 分镜键 | 帧数 |
| ---: | ---: | --- | ---: | --- | ---: |
| 1 | 0.00 | 两处校园 | 12 | `wide` | 120 |
| 2 | 4.00 | 一期南门 | 15 | `south` | 75 |
| 3 | 6.50 | 一期中轴 | 13 | `phase1` | 75 |
| 4 | 9.00 | 广场上的鸽子 | 26 | `doves` | 75 |
| 5 | 11.50 | 离地 | 27 | `takeoff` | 60 |
| 6 | 13.50 | 善思楼连廊 | 17 | `bridge` | 90 |
| 7 | 16.50 | 树下的松鼠 | 31 | `squirrel` | 75 |
| 8 | 19.00 | 二、三期校区 | 14 | `phase23` | 75 |
| 9 | 21.50 | 北二门 | 18 | `north` | 75 |
| 10 | 24.00 | 林荫道 | 23 | `avenue` | 75 |
| 11 | 26.50 | 花间 | 33 | `wings` | 75 |
| 12 | 29.00 | 35 栋教学楼 | 19 | `tower` | 75 |
| 13 | 31.50 | 体育馆与田径场 | 22 | `track` | 75 |
| 14 | 34.00 | 大学生活动中心 | 21 | `activity` | 75 |
| 15 | 36.50 | 图书馆水庭 | 20 | `library` | 90 |
| 16 | 39.50 | 燕过水庭 | 30 | `swallows` | 75 |
| 17 | 42.00 | 黑天鹅 | 29 | `pair` | 98 |
| 18 | 45.27 | 沿湖骑行 | 24 | `bike` | 82 |
| 19 | 48.00 | 游泳馆 | 04 | `aerial` | 75 |
| 20 | 50.50 | 雨棚下 | 01 | `entry` | 83 |
| 21 | 53.27 | 泳池与波浪顶 | 07 | `pool` | 105 |
| 22 | 56.77 | 门廊一角 | 11 | `landing` | 52 |
| 23 | 58.50 | 小黑猫 | 09 | `cat` | 83 |
| 24 | 61.27 | 暮色 | 34 | `last` | 82 |

## 渲染与剪辑

影片共 1,920 帧，64 秒，画幅 16∶9。局部动作在 24 fps 的时间轴上制作，每个镜头都有自己的起始时刻。合成时统一输出 1920 × 1080、30 fps 的静音影片。

**本页剧照来自本地成片所用的镜头。** 全景、两段分区航拍、鸽群、连廊、松鼠、蝴蝶和小猫等镜头采用原生 1080p 逐帧渲染。其余镜头先以 1088 × 612 渲染，每像素采样 3 至 4 次。燕子掠水保留全部 75 张实渲画面。部分建筑镜头按相机路径把相邻采样投射到三维模型上，水面和骑行等局部运动也用到了双向光流。放大后，细线、反射和快速运动的边缘可能略软。

**仓库提供完整的逐帧渲染方式。** `capture.py` 将动作时间映射到每秒 30 帧，启用快门模糊，在本地直接渲染每个时刻。镜头路径和时长与本页一致。代码不依赖制作时的缓存与补帧工具，输出的细节、题字远景和运动模糊会有差异。

**先试拍。** 下方只为选定的三个镜头生成首、中、尾预览图。`--fast` 适合多机位检查，会跳过按镜头隐藏远物的步骤。

```sh
blender -b --factory-startup --disable-autoexec build/HFUU-Campus.blend --python-exit-code 1 -P src/capture.py -- --shots wide entry cat --out build/boards --width 640 --samples 3 --fast --stills 0 0.5 1
```

**完整渲染。** 逐镜直接写入 MP4，避免保存 1,920 张高分辨率图片。完整渲染可能耗时数小时以上。每个分镜完成后才会得到类似 `entry.mp4` 的短文件名。

```sh
blender -b --factory-startup --disable-autoexec build/HFUU-Campus.blend --python-exit-code 1 -P src/capture.py -- --out build/tour
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P src/assemble.py -- --clips build/tour --out build/campus.mp4
```

- 只补拍某个镜头，在渲染命令末尾加 `--shots entry` 并改用另一个空目录，如 `--out build/retake`。合成时追加 `--overrides build/retake` 即可优先选取补拍结果。提供多个补拍目录时，排在最后的目录优先。
- 断点续作时用 `--shots` 只列出尚未完成的分镜。若有中断产生的同名带帧号文件，请将它移到别的目录，避免被误当成完整片段。`--limit` 只用于编码测试，请使用单独的输出目录。
- 最终合成需要 24 段足长、尺寸 1920 × 1080、帧率 30 fps 的视频。占位静帧只允许用于 `--frames` 预览。若不提供声音和字版，合成输出为无字幕的静音版。
- 仅需要检查字幕时，将合成的 `--out` 改为目录并追加 `--frames 51 602 1485 1880`。示例依次对应片名、二三期、场馆外景和片尾。

**可选字版。** 使用带有 Pillow 和 NumPy 的本机 Python。准备本地可变字体 `NotoSerifSC-VF.ttf` 和 `NotoSansSC-VF.ttf`。字体只用于排字，不影响模型中的立体标牌。

```sh
python tools/cards.py --fonts /path/to/local/fonts --out build/titles
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P src/assemble.py -- --clips build/tour --titles build/titles --out build/titled.mp4
```

需要声音时，在合成命令末尾追加 `--audio /path/to/your-file.wav`。请使用获授权且至少 64 秒的音频，推荐 48 kHz 立体声。`--gain` 为线性增益，默认 1。合成会在片头和片尾淡入淡出。本仓库不含配乐与参考视频。

## 画面抽查

| ![广场鸽群](img/doves.jpg) | ![草地上的蝶翼](img/wings.jpg) |
|:---|:---|
| 校训广场 · 26 | 林荫道花境 · 33 |
| ![燕子掠水](img/swallows.jpg) | ![天鹅与水纹](img/pair.jpg) |
| 图书馆水庭 · 30 | 黑天鹅 · 29 |
