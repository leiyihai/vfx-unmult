# VFX UnMult 独立批处理工具开发计划

## 1. 项目目标

开发一个独立运行的 VFX 图片批处理工具。

用户只需要：

1. 新建项目文件夹。
2. 将需要处理的图片放入 `input` 文件夹。
3. 双击运行脚本。
4. 程序自动处理图片。
5. 在 `output` 文件夹获得透明背景图片。

核心功能只有两个：

* 去黑底（UnMult Black）
* 去白底（UnMult White）

主要用于：

* 火焰
* 烟雾
* 粒子
* 爆炸
* 光效
* 魔法特效
* 闪电
* 云雾
* 其他黑底 / 白底 VFX 素材

---

# 2. 最终用户体验

项目目录：

```text
VFX_UnMult/
│
├── input/
│   ├── fire_001.png
│   ├── smoke_001.png
│   ├── particle_001.jpg
│   └── ...
│
├── output/
│
├── unmult.py
│
└── run.bat
```

用户只需要：

```text
把图片放进 input/
        ↓
双击 run.bat
        ↓
自动处理
        ↓
output/
        ↓
获得透明 PNG
```

不需要：

* Photoshop
* After Effects
* 插件
* JSX
* 手工操作

---

# 3. 技术路线

第一版使用：

* Python 3.11+
* NumPy
* Pillow
* OpenCV（如确有需要）

核心图像计算使用 NumPy。

不要使用：

* Photoshop API
* Photoshop Action
* JSX
* UXP
* AE

工具完全独立运行。

---

# 4. 输入格式

第一版支持：

```text
PNG
JPG
JPEG
TIFF
WEBP
```

推荐输入：

```text
PNG
TIFF
EXR
```

如果 EXR 支持需要额外依赖，则在第二阶段加入。

---

# 5. 输出格式

统一输出：

```text
PNG
```

必须包含真正的：

```text
RGBA
```

Alpha 通道。

例如：

```text
input/fire.jpg
        ↓
output/fire.png
```

输出图片必须可以直接拖入：

* Photoshop
* After Effects
* Premiere
* Blender
* Nuke
* DaVinci Resolve

并正确显示透明背景。

---

# 6. 文件命名

保持原文件名。

例如：

```text
input/
    fire01.jpg
    smoke02.png

output/
    fire01.png
    smoke02.png
```

如果输出文件已经存在：

默认覆盖。

后续可以增加：

```text
--no-overwrite
```

选项。

---

# 7. 去黑底算法

核心目标：

将黑色背景转换为 Alpha，同时尽可能恢复原始颜色。

不能简单使用：

```text
Screen
```

因为 Screen 只是混合模式，并不会生成真正 Alpha。

也不能简单：

```text
灰度 → Alpha
```

因为这样容易产生：

* 黑边
* 灰边
* 颜色变暗
* 火焰边缘脏
* 烟雾细节丢失

---

# 8. Black UnMult

第一版实现：

```text
RGB
↓
估算 Alpha
↓
Recover Color
↓
输出 RGBA
```

基本数学模型：

```text
C_premult = C_straight × Alpha
```

因此：

```text
C_straight = C_premult / Alpha
```

但是 Agent **不要直接假设 Alpha = max(R,G,B)**。

需要对以下情况进行测试：

* 火焰
* 烟雾
* 粒子
* 发光
* 低亮度烟雾
* 彩色粒子
* 接近黑色的特效

最终选择视觉效果最佳、稳定性最高的 Alpha 推导算法。

---

# 9. 去白底算法

实现：

```text
White UnMult
```

典型情况：

```text
白底烟雾
白底云
白底光效
白底粒子
```

基本思想：

```text
白色背景
↓
估算 Alpha
↓
恢复前景颜色
↓
输出 RGBA
```

同样不要简单：

```text
Alpha = 1 - grayscale
```

需要考虑彩色 VFX 和半透明边缘。

---

# 10. Black / White 模式

脚本运行时允许指定模式。

例如：

```bash
python unmult.py --mode black
```

或者：

```bash
python unmult.py --mode white
```

同时提供一个最简单的：

```text
run_black.bat
run_white.bat
```

最终用户可以直接双击：

```text
run_black.bat
```

或者：

```text
run_white.bat
```

---

# 11. 推荐增加 Auto 模式

虽然 MVP 只有：

* Black
* White

但建议同时提供：

```bash
python unmult.py --mode auto
```

Auto 模式根据图片四角和边缘像素判断：

```text
背景接近黑色
        ↓
Black

背景接近白色
        ↓
White
```

如果无法可靠判断：

输出：

```text
无法自动判断背景颜色，请使用 --mode black 或 --mode white
```

---

# 12. Alpha 质量要求

这是整个项目最重要的部分。

必须尽量保留：

* 烟雾半透明
* 火焰透明边缘
* 粒子透明度
* 发光区域
* 微小粒子
* 柔软边缘

不能出现明显：

```text
黑色描边
白色描边
灰色描边
锯齿
透明度断层
```

---

# 13. 颜色恢复

去黑以后不能只是得到一个 Alpha。

必须尽可能恢复前景颜色。

例如输入：

```text
黑底 + 橙色火焰
```

不能输出：

```text
透明 + 灰色火焰
```

应该尽量得到：

```text
透明 + 原本的橙色火焰
```

所以需要独立实现：

```text
Alpha Estimation
+
Color Recovery
```

---

# 14. 边缘处理

针对 VFX 特有问题：

```text
黑底火焰
```

容易产生：

```text
黑色边缘
```

因此增加：

```text
Defringe
```

但第一版不需要复杂 UI。

可以设计参数：

```text
defringe_strength = 0.0 ~ 1.0
```

默认：

```text
0.0
```

只有检测到明显黑边时再启用。

---

# 15. 图片处理流程

完整流程：

```text
读取图片
    ↓
转换为 RGB / RGBA Float
    ↓
检测输入 Alpha
    ↓
确定 Black / White 模式
    ↓
估算 Alpha
    ↓
Recover Color
    ↓
Defringe
    ↓
Clamp
    ↓
转换回 8bit RGBA
    ↓
保存 PNG
```

---

# 16. 已经存在 Alpha 的图片

如果输入本身已经有 Alpha：

默认：

```text
保留原 Alpha
```

然后根据模式处理 RGB。

如果用户希望重新计算 Alpha，可以增加：

```bash
--rebuild-alpha
```

---

# 17. 批处理

input 文件夹中有：

```text
fire01.png
fire02.png
smoke01.jpg
smoke02.tif
particle.png
```

运行一次：

```text
run_black.bat
```

自动处理全部文件。

终端显示：

```text
[1/5] fire01.png    OK
[2/5] fire02.png    OK
[3/5] smoke01.jpg   OK
[4/5] smoke02.tif   OK
[5/5] particle.png  OK

Done.

5 files processed.
Output: ./output/
```

---

# 18. 错误处理

某一张图片失败：

不能导致整个程序停止。

例如：

```text
[1/5] fire01.png    OK
[2/5] fire02.png    OK
[3/5] broken.png    ERROR
[4/5] smoke01.png   OK
[5/5] smoke02.png   OK
```

最后：

```text
4 succeeded
1 failed
```

并显示失败原因。

---

# 19. 日志

生成：

```text
output/process.log
```

记录：

```text
filename
mode
processing time
success / error
```

---

# 20. 性能

第一版目标：

普通 1920×1080：

```text
< 1 秒 / 张
```

4000×4000：

```text
尽可能 < 2 秒 / 张
```

使用：

* NumPy Vectorization
* 多线程 / 多进程（根据测试决定）

不要一开始就过度优化。

先保证算法正确。

---

# 21. 项目结构

最终：

```text
VFX_UnMult/
│
├── input/
│
├── output/
│
├── src/
│   ├── main.py
│   ├── processor.py
│   ├── black_unmult.py
│   ├── white_unmult.py
│   ├── alpha.py
│   ├── color_recovery.py
│   └── utils.py
│
├── tests/
│   ├── test_black.py
│   ├── test_white.py
│   └── test_alpha.py
│
├── requirements.txt
├── run_black.bat
├── run_white.bat
├── run_auto.bat
└── README.md
```

如果为了方便用户，也可以最终打包成：

```text
VFX_UnMult/
├── input/
├── output/
├── run_black.bat
├── run_white.bat
└── ...
```

用户无需安装 Python。

---

# 22. 最终打包版本

开发完成后使用：

```text
PyInstaller
```

打包。

目标：

用户拿到整个文件夹以后：

```text
放图片
↓
双击 BAT
↓
完成
```

不需要：

* 安装 Python
* pip install
* 配置环境变量

---

# 23. 第二阶段：EXR

MVP 完成以后再支持：

```text
EXR
```

尤其是：

* 16-bit
* 32-bit Float
* Premultiplied Alpha
* Straight Alpha

EXR 处理必须保持：

```text
Float Precision
```

不要直接转换成 8bit。

---

# 24. 测试标准

必须建立测试素材：

## Black

* 黑底火焰
* 黑底烟雾
* 黑底爆炸
* 黑底粒子
* 黑底闪电
* 黑底光效
* 黑底魔法

## White

* 白底烟雾
* 白底云
* 白底爆炸
* 白底光效

每类至少：

```text
10 张
```

总计：

```text
≥ 100 张
```

---

# 25. 重点对比 AE UnMult

准备同一批素材：

```text
Original
    ↓
AE UnMult
    ↓
Reference

Original
    ↓
Python UnMult
    ↓
Result
```

然后进行：

```text
Alpha 对比
RGB 对比
边缘对比
最终合成效果对比
```

最终目标：

```text
视觉效果 ≈ AE UnMult
```

而不是单纯追求某一个数学公式。

---

# 26. Agent 开发原则

Agent 必须遵守：

### 1.

先建立最小可运行版本。

### 2.

先实现 Black。

### 3.

验证 Black 效果以后再实现 White。

### 4.

不要一开始加入复杂功能。

### 5.

不要加入 GUI。

### 6.

不要加入 AI。

### 7.

不要加入 GPU。

### 8.

不要加入复杂参数面板。

先把核心算法做正确。

---

# 27. MVP 最终功能

第一版最终只需要：

```text
input/
    ↓
run_black.bat
    ↓
output/
```

以及：

```text
input/
    ↓
run_white.bat
    ↓
output/
```

功能：

* 批量读取
* 去黑
* 去白
* Alpha
* 颜色恢复
* PNG 输出
* 自动创建 output
* 错误日志

除此之外全部暂缓。

---

# 28. 最终目标

打造一个极其简单的本地 VFX UnMult 工具：

```text
                VFX_UnMult
                    │
          ┌─────────┴─────────┐
          │                   │
       input/              scripts
          │                   │
       图片素材          run_black.bat
          │              run_white.bat
          │                   │
          └─────────┬─────────┘
                    ↓
               UnMult Engine
                    ↓
                 output/
                    ↓
             透明 PNG 素材
```

用户不需要理解 Alpha、Premultiplied、Straight Alpha，也不需要打开 Photoshop。

**把图片扔进 input → 双击 → output 拿结果。**

---

# 29. 第一阶段 Agent 执行顺序

Agent 不要一次性生成全部代码。

严格按照：

```text
Step 1
建立项目结构

↓

Step 2
实现图片读取 / 输出

↓

Step 3
实现 Black UnMult

↓

Step 4
用测试图片验证

↓

Step 5
修复黑边 / Alpha 问题

↓

Step 6
实现 White UnMult

↓

Step 7
批处理

↓

Step 8
日志

↓

Step 9
BAT 一键运行

↓

Step 10
PyInstaller 打包
```

每完成一个阶段先测试，再进入下一阶段。

---

# 30. 重要技术要求

不要把：

```text
Screen
```

当作 UnMult。

Screen 只是视觉上的去黑：

```text
Result = Screen(Foreground, Background)
```

本项目需要真正输出：

```text
RGBA PNG
```

并尽可能恢复：

```text
Straight RGB
+
Alpha
```

最终目标是：

> **让输出图片在 Photoshop / AE 中使用 Normal 模式放置到任意背景时，看起来和 AE UnMult 后的素材一致。**
