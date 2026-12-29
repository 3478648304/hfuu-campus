# 合肥大学 · 三维校园

**HFUU Campus**　[打开工程](#打开工程)　/　[一镜到底](docs/film.md#一镜到底)　/　[影像与机位](docs/film.md)　/　[还原依据](docs/reconstruction.md)　/　[参与完善](CONTRIBUTING.md)

![连续航拍的一帧，回望锦绣大道两侧校园。](docs/img/fly12.jpg)

沿锦绣大道走进合肥大学。从一期南门望向校训广场，穿过善思楼连廊，再到二、三期的图书馆水庭、运动场和游泳馆。到了门廊，记得往花盆旁边看。

这是一个非官方的 Blender 重建项目。两处校园、建筑、绿化、人物和动物放在同一场景里。仓库保留可编辑的模型数据和构建程序，支持离线生成一份完整的 `HFUU-Campus.blend`。项目使用原创几何和程序材质，原始照片、实拍视频和人员资料不随仓库发布。

| ![一期的连廊](docs/img/bridge.jpg) | ![游泳馆门廊的小黑猫](docs/img/cat.jpg) |
|:---|:---|
| **一期** · 善思楼连廊 | **52 栋** · 门前的小黑猫 |
| ![图书馆水庭](docs/img/library.jpg) | ![游泳馆内部](docs/img/pool.jpg) |
| **31 栋** · 图书馆水庭 | **52 栋** · 泳池与波浪顶 |

## 打开工程

已在 **Blender 5.3.1** 验证。生成场景只需要 Blender 自带的 Python 和 NumPy，无需安装插件、下载贴图或连接地图服务。

### Windows

1. 下载整个仓库并解压，保留 `src`、`data` 和 `tools` 的相对位置。
2. 双击 `build.cmd`。脚本优先找 Blender 5.3 的默认安装目录，也可以使用 PATH 中的 `blender.exe`。
3. 看到 `Ready to open in Blender` 后打开 `build/HFUU-Campus.blend`。再次运行会检查已有文件，保留你做的修改。

如果 Blender 装在其他位置，或希望指定输出盘，在仓库目录打开 PowerShell，按需改下面的路径。

```powershell
$env:HFUU_BLENDER = "D:\Blender\blender.exe"
$env:HFUU_BUILD_DIR = "D:\Projects\HFUU"
.\build.cmd
```

`build.cmd` 为本次子进程在输出目录设置临时目录与缓存。检查现有文件时还可以把 `HFUU_VERIFY_FILE` 指向它。

### 命令行 · Windows / macOS / Linux

在仓库根目录运行。下方的 `blender` 可替换为可执行文件的完整路径。命令中的双连字符分隔 Blender 和脚本参数。

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tools/verify_data.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P src/build.py -- --out build/HFUU-Campus.blend
blender -b --factory-startup --disable-autoexec build/HFUU-Campus.blend --python-exit-code 1 -P tools/verify_scene.py
```

已分别测试完整版和无细毛版。需要减少毛发开销时，可在**构建命令**末尾加 `--light`，略去猫和松鼠的细毛。构建器默认拒绝覆盖文件。显式使用 `--replace` 会覆盖指定的构建结果，请先保留自己的修改。构建只允许在新后台进程中执行。

## 从哪里看

- 在 Blender 大纲中展开 `91　机位`。选中相机，鼠标移到 3D 视图，按 `Ctrl + 小键盘 0`，再按 `F12` 渲染。无小键盘可以用“视图 → 摄像机 → 将活动物体设为摄像机”。
- `25｜总平面` 俯看完整布局。`17｜善思楼连廊`、`20｜图书馆水庭` 和 `22｜操场与体育馆` 适合查看地标。`07｜泳池北向` 看馆内，`09｜小黑猫 · 全身` 看门前的小猫。`35–37` 号固定机位可以近看[校门与游泳馆题字](docs/reconstruction.md#题字近景)。
- 在 `1–144` 帧播放人物和动物的局部动作。实体视图使用材质色，毛发、眼睛反光与水面以 Cycles 渲染为准。完整宣传片使用单独编排的镜头路径。
- 双击 [docs/index.html](docs/index.html) 离线浏览《风从锦绣来》。默认展示 **100 秒连续航拍** 的 12 个位置，切换「分镜集」可看 64 秒版的 24 个镜头。点击「播放本地成片」选择对应的本地 MP4，地图会跟随画面。仓库不含视频文件。
- 运行 `blender --disable-autoexec build/HFUU-Campus.blend --python-exit-code 1 -P tools/flight_camera.py` 可载入 [60 fps 航拍相机](docs/film.md#在-blender-中打开连续相机)，不会自动写入工程。

![校园平面图，北向上，左上为一期，右下为二、三期](docs/img/plan.jpg)

## 项目结构

| 路径 | 内容 |
| --- | --- |
| [data/](data/) | 校区网格、落位、铭牌、植被和人物的源数据，详见[数据说明](docs/data.md) |
| [src/](src/) | 校园搭建、建筑、材质、动植物、人物、机位、分镜与剪辑 |
| [tools/](tools/) | 输入检查、场景复核、定点渲染、连续航拍和片名字版 |
| [docs/](docs/) | 离线导览、实渲图、复现说明与建模取舍 |

地标的相对位置和主要立面经过目视核对。室内、侧后立面、树木和周边建筑含推测。模型适合创作和教学，不适合工程测量或实地导航。欢迎在 [Issues](https://github.com/3478648304/hfuu-campus/issues) 留下机位、遮挡问题或可以公开的校正线索。

## 授权与署名

代码和随附文字按 [MIT](LICENSE) 授权。原创模型、动作数据和渲染图使用 [CC BY 4.0](LICENSES/CC-BY-4.0.md)，使用这些资产时请署名 **HFUU Campus Contributors**，附来源和协议链接，改编时说明改动。许可仅涵盖贡献者有权授权的内容。学校名称、标识和原题字的相关权利归各自权利人。

> 《合肥大学三维校园》 · [HFUU Campus Contributors](https://github.com/3478648304/hfuu-campus) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

[English quick start](docs/english.md)
