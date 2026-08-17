# VFX UnMult — 独立批处理工具

把 VFX 素材（火焰、烟雾、粒子、爆炸、光效、魔法特效、闪电、云雾等）的黑底 / 白底去掉，
输出带真实 Alpha 通道的透明 PNG。

```text
把图片放进 input/
        ↓
双击 run_black.bat（或 run_white.bat / run_auto.bat）
        ↓
output/ 里得到透明 PNG
```

无需 Photoshop、After Effects 或任何插件。

## 快速开始

```bash
pip install -r requirements.txt

# 去黑底
python unmult.py --mode black

# 去白底
python unmult.py --mode white

# 自动判断背景（四角 + 边缘像素）
python unmult.py --mode auto
```

Windows 用户也可以直接双击：

- `run_black.bat` — 去黑底批处理
- `run_white.bat` — 去白底批处理
- `run_auto.bat` — 自动判断背景批处理

## 命令行参数

| 参数 | 说明 | 默认 |
| --- | --- | --- |
| `--mode black\|white\|auto` | 处理模式 | `auto` |
| `--defringe 0.0-1.0` | 边缘黑/白描边清理强度 | `0.0`（关闭） |
| `--rebuild-alpha` | 忽略输入自带 Alpha，重新计算 | 关闭 |
| `--no-overwrite` | 输出已存在时跳过 | 关闭（默认覆盖） |
| `--input DIR` | 输入文件夹 | `./input` |
| `--output DIR` | 输出文件夹 | `./output` |

## 输入 / 输出

- 支持：`PNG`、`JPG/JPEG`、`TIFF`、`WEBP`
- 统一输出：8bit RGBA PNG（保持原文件名）
- 输出图片可直接拖入 Photoshop / After Effects / Premiere / Blender / Nuke / DaVinci Resolve，
  以 Normal 模式叠加到任意背景，效果与 AE UnMult 处理后的素材一致
- 批处理记录写入 `output/process.log`

## 算法说明

### 去黑底（Black UnMult）

```text
Alpha        = max(R, G, B)          # 越亮越不透明
Straight RGB = Premult RGB / Alpha   # 除以 Alpha 恢复直通颜色
```

这是 AE UnMult（Video Copilot Unmult 的经典算法）的标准做法。
对黑底火焰、烟雾、粒子、发光素材，能同时得到正确的 Alpha 轮廓与直通颜色。
前景最亮通道越接近纯色，颜色恢复越精确（火焰橙色即属此类）。

### 去白底（White UnMult）

```text
Alpha        = 1 - min(R, G, B)      # 越暗越不透明
Straight RGB = (Premult RGB + Alpha - 1) / Alpha
```

与黑底完全对称。对白底光效、粒子、含纯色通道的彩色 VFX 可精确恢复；
对纯灰度前景（如白烟、白云），Alpha 轮廓正确，但颜色恢复受数学限制会偏暗——
灰度前景的 Alpha 与颜色信息在白底上不可分（欠定问题），这是所有白底 UnMult 的固有特性。

### 边缘处理（Defringe）

黑底火焰常出现黑边。默认关闭；遇到明显黑边/白边时用
`--defringe 0.5`（0~1）清理：半透明边缘的颜色会向邻域内更实（Alpha 更高）的像素靠拢。

### Auto 模式

采样四角与四边 5px 像素的平均亮度判断背景：

- 平均亮度 < 32/255 → 按 Black 处理
- 平均亮度 > 223/255 → 按 White 处理
- 无法可靠判断 → 该文件报错，提示使用 `--mode black` 或 `--mode white`

## 已有 Alpha 的输入图片

输入自带 Alpha 通道（且存在透明像素）时，默认保留原 Alpha，仅按模式恢复颜色；
需要重新计算 Alpha 时加 `--rebuild-alpha`。

## 项目结构

```text
VFX_UnMult/
├── input/               # 放入待处理图片
├── output/              # 输出透明 PNG + process.log（自动创建）
├── src/
│   ├── unmult.py        # 去底算法：Alpha 估计 / 颜色恢复 / Black / White / Defringe
│   ├── processor.py     # 批处理编排 + 日志
│   └── utils.py         # 图片读写 / 背景判断
├── tests/               # 单元测试
├── unmult.py            # 命令行入口
├── run_black.bat
├── run_white.bat
├── run_auto.bat
└── requirements.txt
```

## 测试

```bash
python -m unittest discover -s tests -v
```

## 性能

全程 NumPy 向量化，无逐像素 Python 循环。普通 1920×1080 单张处理远小于 1 秒。

## 后续规划（第二阶段）

- EXR（16/32-bit float、premultiplied / straight Alpha）支持
- PyInstaller 打包为免 Python 环境的可执行文件
