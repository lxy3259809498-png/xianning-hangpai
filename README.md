# 咸宁航拍｜湖北商贸学院咸宁校区 3D 模拟器与《咸宁散步》

![咸宁校区航拍封面](previews/drone_cover.jpg)

基于 **Blender 4.5.9 LTS** 与 **Godot 4.6** 打造的**湖北商贸学院咸宁校区**三维实景建模、无人机视角 4K 校园航拍宣传片及第一人称离线开放世界漫游项目《咸宁散步》。

> **大体积成品下载（离线可玩游戏包 / 航拍 Blender 工程 / 4K 无人机航拍成片）**：请前往 **[Releases（v1.2.0）](https://github.com/lxy3259809498-png/xianning-hangpai/releases/latest)** 直接下载。

---

## 一、核心亮点

1. **米制实景三维校园建模（Blender Cycles）**
   - 依据公开规划总图、卫星影像配准与校方实拍按实际比例建模，涵盖贺胜路正门、校训石、天鹅湖与临水亭、金牛广场与坡道、教学楼与图书馆、学生食堂与朝文体中心商铺街（蜜雪冰城、港仔烧腊、塔斯汀等）、文体中心、田径场、1–5/7/8 栋宿舍区、五栋早餐街（可多便利店、临榆炸鸡腿）与充电区。
   - 航拍版工程（`咸宁校区_航拍版.blend`）内置 **33 台动画无人机相机 + 24 台宿舍区静帧相机**，全部外部贴图打包内嵌。
2. **60 秒横屏 4K 无人机航拍宣传片**
   - 3840 × 2160 / 24 fps / Cycles 原生逐帧渲染（1,332 帧正片 + 108 帧开场，无补帧），包含 33 组无人机运镜与片尾 10.6 秒连续拉升至夜景全校亮灯。
   - 提供 **原版自制混音 4K**、**换 BGM 版 4K** 以及 **1080p 带声预览**三版成品下载。
3. **《咸宁散步》1.2 开放世界版（Godot 4.6 Windows 离线漫游）**
   - 支持第一人称自由步行、实景碰撞、30 处校园打卡点、全校地图选点与自动步行导航、到场盖章集章册、4K 拍照与相册、本机双槽轮换存档（`%APPDATA%\XianningWalk`）。

---

## 二、实景与分镜预览

### 无人机航拍 4K 宣传片分镜一览
![校园航拍版分镜](previews/drone_storyboard.jpg)

### 开放世界 1.2 实机漫游（五栋早餐街 / 30 站地图 / 集章册）
| 五栋早餐街实机 | 全校 30 站地图 | 30 枚集章册 |
| :---: | :---: | :---: |
| ![五栋到早餐街](previews/game_breakfast_street.png) | ![全校地图](previews/game_map.png) | ![集章册](previews/game_stamps.png) |

### 实景精修对比（临榆炸鸡腿 / 贺胜路正门与临水亭）
| 临榆炸鸡腿精修对比 | 贺胜路正门与临水亭对比 |
| :---: | :---: |
| ![临榆炸鸡腿对比](previews/model_compare_chicken.jpg) | ![正门与临水亭对比](previews/model_compare_gate.jpg) |

---

## 三、仓库目录结构

```text
xianning-hangpai/
├── game/                   # 《咸宁散步》1.2 Godot 4.6 完整可打开工程源码与场景资源
│   ├── project.godot       # Godot 4.6 工程入口
│   ├── main.tscn / main.gd # 主场景与漫游控制逻辑
│   ├── paths.gd / places.gd# 碰撞寻路与 30 个校园打卡点
│   ├── hud.gd / journal.gd # 地图、集章册、4K 拍照与双槽存档
│   ├── campus.scn          # 烘焙后的校园三维场景
│   └── assets/             # 天空 HDR、材质贴图与环境音效
├── scripts/                # Blender 建模、游戏转换与电影级航拍自动化脚本
│   ├── 白模.py             # 全校初始米制白模程序化建模脚本
│   ├── explore/            # 开放世界 1.2 建模修订、场景导出、烘焙与验收脚本
│   └── cinema/             # 校园光影版与 33 机位无人机航拍版运镜/渲染/封装/验收脚本
├── docs/                   # 项目进度、玩法说明、引擎素材许可与航拍/光影版验收报告
└── previews/               # 航拍封面、分镜总览、实机截图与模型精修对比图
```

---

## 四、Release 大文件成品清单（[前往下载](https://github.com/lxy3259809498-png/xianning-hangpai/releases/latest)）

> 超过 100 MB 的成品已全部上传至 GitHub Release `v1.2.0`：

| Release 文件名 | 原始中文文件名 | 大小 | 内容说明 |
| :--- | :--- | ---: | :--- |
| `XianningWalk-v1.2-OpenWorld-Windows-x64.zip` | `咸宁散步_开放世界版_Windows_x64.zip` | 204.1 MB | Windows 64 位离线免安装游戏包（解压双击 `咸宁散步.exe` 即可游玩） |
| `XianningCampus-DroneEdition.blend` | `咸宁校区_航拍版.blend` | 129.4 MB | Blender 4.5.9 航拍版主工程（含 33 台动画相机、24 台宿舍静帧相机、贴图已打包） |
| `XianningCampus-Drone-4K-OriginalAudio.mp4` | `湖北商贸学院咸宁校区_无人机视角_横屏4K.mp4` | 452.2 MB | 60 秒 3840×2160 24fps Cycles 原生 4K 航拍正片（原版校园混音） |
| `XianningCampus-Drone-4K-NewBGM.mp4` | `湖北商贸学院咸宁校区_无人机视角_横屏4K_换BGM版.mp4` | 452.2 MB | 60 秒 3840×2160 24fps 航拍正片（换 BGM 版） |
| `XianningCampus-Drone-1080p-Preview.mp4` | `校园航拍版_带声预览.mp4` | 103.3 MB | 60 秒 1920×1080 24fps 轻量带声预览版 |

---

## 五、快速运行

- **直接试玩《咸宁散步》1.2**：在 Releases 下载 `XianningWalk-v1.2-OpenWorld-Windows-x64.zip`，解压后双击 `咸宁散步.exe`（`WASD` 步行、`M` 地图选点与导航、`E` 打卡盖章、`P` 4K 拍照、`B` 集章册；详见 [`docs/怎么玩.txt`](docs/怎么玩.txt)）。
- **用 Godot 打开源码**：安装 **Godot 4.6**，导入本仓库中的 `game/project.godot`。
- **用 Blender 打开 3D 校园模型**：安装 **Blender 4.5 LTS**（或更高版本），打开 Releases 中的 `XianningCampus-DroneEdition.blend`。

---

## 说明与许可

- 本项目为基于公开总图、卫星影像与校园实拍制作的三维虚拟场景与漫游作品；部分坡度、校外远景楼高与商铺细节为估算，实际情况以现实校园为准。
- 第三方引擎与材质素材许可详见 [`docs/引擎及素材许可.txt`](docs/引擎及素材许可.txt)。
