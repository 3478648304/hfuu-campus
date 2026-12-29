# 数据、坐标与检查

[首页](../README.md) · [还原依据](reconstruction.md) · [参与完善](../CONTRIBUTING.md)

## 编辑入口

如果只需要改镜头或建筑外观，直接操作生成的 `.blend` 最快。若希望其他人能重建相同结果，请同步改源数据或脚本。构建程序从空场景读取仓库文件，不会从已有的 `.blend` 反向同步。

| 任务 | 入口 |
| --- | --- |
| 修改游泳馆的总位置、开间、门厅或顶面 | [hall.py](../src/hall.py)，入口偏移见 `C`，整体位置见 `LOCATION` |
| 调整内池、浮标、顶棚、侧门外场与停放车辆 | [natatorium.py](../src/natatorium.py)、[forecourt.py](../src/forecourt.py) |
| 调整猫、松鼠、花境、蝴蝶和鸟群 | [kitten.py](../src/kitten.py)、[squirrel.py](../src/squirrel.py)、[garden.py](../src/garden.py)、[birds.py](../src/birds.py) |
| 静态校区、植被、街道、背景建筑及光照 | [campus.py](../src/campus.py)、[groves.py](../src/groves.py)、[streets.py](../src/streets.py)、[skyline.py](../src/skyline.py)、[surfaces.py](../src/surfaces.py) |
| 行走、跑步、骑车 | [students.py](../src/students.py)、[students.json](../data/students.json) |
| 固定机位与漫游镜头 | [shots.py](../src/shots.py)、[tour.py](../src/tour.py) |

**坐标。** 1 个 Blender 单位等于 1 米。以锦绣大道 99 号北侧入口一带为局部原点，X 向东，Y 向北，Z 向上。一期在左上方，二、三期在右下方。52 栋子物体采用以场馆为中心的局部坐标。镜头库的正投影取景与地理坐标没有换算关系。

## 基础几何

[layout.json](../data/layout.json) 以 `id` 连接物件名称、分组、区域、材质、局部原点、世界包围盒和多边形数。基础场景分为 `west`（一期）、`east`（二、三期）、`context`（街区）与 `life`（静态配景）。同名 NPZ 文件是压缩的 NumPy 数组，可用 `np.load(path, allow_pickle=False)` 读取。

| 键的后缀 | 含义 |
| --- | --- |
| `_v` | N × 3 的局部顶点，以米计。加上 `origin` 得世界位置 |
| `_i` | 依次连接的多边形顶点索引，从 0 开始 |
| `_n` | 每面的顶点数，累加后决定上行的分段位置 |
| `_m` | 各面的材质序号，对应本行 `materials` |
| `_s` | 各面是否使用平滑法线 |

每个基础物件都写有自定义属性 `campus_id`。360 组包含路面、构件和陈设，合计 2,063,594 个基础多边形。场馆、部分细部、树木、人物和新动物会在构建时另外生成。组数不能当作楼栋数量。

在仓库根目录用 Python 查看一处局部网格。

```python
import json
from pathlib import Path
import numpy as np

root = Path("data")
rows = json.loads((root / "layout.json").read_text(encoding="utf-8"))
row = next(x for x in rows if x["id"] == "a270")
key = row["id"]
with np.load(root / (row["district"] + ".npz"), allow_pickle=False) as data:
    world = data[key + "_v"] + row["origin"]
    n = data[key + "_n"]
    i = data[key + "_i"]
    print(row["name"], world.min(0), world.max(0))
    print("第一面的顶点", world[i[:n[0]]])
```

编辑完顶点要同步更新 `extent`。改变拓扑也需同步 `faces`、索引、平滑与材质序号。`inscriptions.npz` 保存 24 组成品题字，`_v` 为字牌局部顶点，`_f` 为三角形索引。字牌用几何朝向定位，不依赖本机安装的字体。

`south`、`north`、`side` 和 `art` 分别来自原校园工程的南门竖匾、北二门校名石、东门与艺术楼。`canopy` 是依据游泳馆门头正面照重新描绘的三个蓝字。修改时保留字内镂空、左右次序与字距。可以用 35、36、37 号相机查看细节，见[题字对照](reconstruction.md#题字近景)。

`tools/verify_data.py` 检查字牌三角面、闭合边与体积。`tools/verify_scene.py` 会沿五组字牌的阅读方向，从已经保存的 Blender 场景取出顶点，同源数据比较形状、朝向、字高与厚度。测试可以检查构建时的替换或镜像，无法判断源数据与实景的相似度。

## 植被与动作

- `groves.csv` 有 12,681 条分布记录。`type` 决定原型，`x,y,z` 是栽植点，`crown_x,crown_y,height` 是三个方向的尺寸参数，`angle_rad` 为绕 Z 的弧度。程序补入场馆附近与校外林带。树木共享原型，单改一棵时请先使网格成为单用户。
- `flowers.csv` 收录 820 处花草的落位、尺寸与配色编号。摄影机附近另有细分的花瓣、草叶和触角。
- `students.json` 列出 22 套造型和 58 条基本路线。`center` 是路径中点，`yaw` 为相对正 X 的角度（度），`speed` 的单位是米每秒。程序添加 3 位馆前行人和 2 位骑行者。
- `walks.npz` 的造型键以 `v/f/p/m` 结尾，依次是顶点、展开的三角形索引、8 位 RGB 色表和逐面色号。每段动作按部件保存 121 个姿态，末维为局部位置 XYZ 与旋转四元数 WXYZ。最终在 Blender 生成可编辑的关键帧。
- 种植点、路人、车辆和动物来自模型设计。人员使用程序造型和编排的轨迹，不包含人脸照片或真实个人的定位。

## 核验方法

1. `tools/verify_data.py` 检查数据表之间的对应关系、面数、索引范围、坐标与包围盒、动作四元数和植被尺寸。它能直接用 Blender 自带的 NumPy 运行。
2. `tools/verify_scene.py` 在独立进程重新打开构建结果。检查米制单位、资源完整性、网格与材质、场馆父子关系、动画和机位。运动抽样时刻是第 1、36、73、108、144 帧。
3. 用 [tools/stations.py](../tools/stations.py) 渲染变更前后的同一个角度。检查正立面和背面是否漂浮、玻璃边缘是否闪烁、树干是否落在路口，必要时同时检查俯视图。自动检查只能覆盖写出的条件。

切换到[分镜与渲染说明](film.md)查看命令。
