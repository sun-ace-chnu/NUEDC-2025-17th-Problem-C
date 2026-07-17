# 基于单目视觉的目标物测量装置

> 2025 年全国大学生电子设计竞赛 C 题项目

本项目面向树莓派和竞赛实物装置，通过单目摄像头识别 A4 目标物、估算目标物
距离，并测量圆、等边三角形、正方形或正方形组合的尺寸。代码还包含陶晶驰
串口屏交互、INA219 电压/电流/功率采集、Tesseract OCR 与 TensorFlow Lite
数字识别流程。

仓库保留了正式竞赛代码、算法版本、硬件诊断工具、实验方案和原始调试图。
本次工程化整理重点是明确入口与边界、清理缓存、集中配置、修复确定性缺陷并
补齐复现文档；没有在 Windows 上伪造硬件运行结果，也没有重新标定经验参数。

![单个三角形目标的检测示例](assets/examples/final_frame.jpg)

## 官方赛题

[查看 2025 年全国大学生电子设计竞赛 C 题官方试题](docs/2025年全国大学生电子设计竞赛-C题-基于单目视觉的目标物测量装置.pdf)

PDF 位于 `docs/`，来源为全国大学生电子设计竞赛相关官方题目页面：
<https://nuedc.org/problems/2025_C%E9%A2%98_%E5%9F%BA%E4%BA%8E%E5%8D%95%E7%9B%AE%E8%A7%86%E8%A7%89%E7%9A%84%E7%9B%AE%E6%A0%87%E7%89%A9%E6%B5%8B%E9%87%8F%E8%A3%85%E7%BD%AE.pdf>。

## 已实现功能

- 以摄像头索引 0 采集 1920×1080、5 FPS 图像，并丢弃缓存帧获取较新画面。
- 在固定 ROI 中检测 A4 目标物，进行四点排序、透视变换和毫米/像素标定。
- 识别圆、正方形和三角形，并计算直径或边长。
- 使用 V1、V3 两套算法检测一个或多个正方形，输出最小边长或边长列表。
- 使用 V4 算法裁剪带数字的正方形候选框，先通过 Tesseract 识别，失败时回退
  到量化 TFLite 模型。
- 通过二次经验公式估算目标物距离，并把距离/尺寸写入串口屏。
- 通过 INA219 读取总线电压、电流和功率，记录会话内最大功率并刷新串口屏。

## 系统工作流程

```text
初始化摄像头 → 打开 /dev/ttyAMA0 → 初始化 I2C-1/INA219 → 加载 TFLite 模型
        ↓
等待串口屏按键（等待期间持续刷新电压、电流、功率和最大功率）
        ↓
按 0101FF～0106FF 分派测量模式 → 采集图像 → 在 ROI 检测 A4 参照物
        ↓
透视校正/尺度换算 → 图形、正方形或数字识别 → 距离与尺寸计算
        ↓
写入串口屏 t14/t15/t16，并再次刷新 INA219 数据
```

更完整的静态调用关系见 [架构说明](docs/architecture.md)。

## 项目目录

```text
.
├─ main.py                       # 正式树莓派入口
├─ config/settings.py            # 硬件、路径和共享经验参数
├─ opencvFun.py                  # 摄像头、A4 透视和距离拟合
├─ visionRecognize.py            # A4 校正、单图形识别与尺寸测量
├─ measureFun1.py                # 单个基本图形模式
├─ measureFun2.py                # 最小正方形边长模式
├─ measureFun3.py                # 数字目标匹配模式
├─ measureFun4.py                # 多边长列表模式
├─ multiSquareDectect*.py        # V1/V3/V4 多正方形算法
├─ serialFun.py                  # 陶晶驰串口屏协议封装
├─ I2CFun.py                     # INA219 初始化与采样
├─ fh3tf.py                      # TFLite 与 Tesseract 数字识别
├─ measurement_utils.py          # 可脱离硬件测试的纯函数
├─ models/                       # 必需的 TFLite 模型
├─ third_party/                  # DFRobot INA219 第三方驱动
├─ scripts/diagnostics/          # 摄像头和 INA219 硬件诊断
├─ scripts/experimental/         # 未接入主入口的视觉/OCR 实验
├─ archive/                      # 早期整合原型，仅供对照
├─ assets/examples/              # 整理前保存的实拍与中间处理示例
├─ docs/                         # 官方题目、架构和整理报告
├─ tests/                        # 不访问硬件的纯函数测试
├─ requirements.txt              # 通用 Python 依赖
└─ requirements-rpi.txt          # 树莓派额外依赖说明
```

为降低树莓派启动方式变化的风险，正式入口和主要算法模块继续保留在根目录。

## 核心模块

| 模块 | 作用 | 关键依赖/副作用 |
| --- | --- | --- |
| `main.py` | 初始化硬件、读取串口事件并分派六条命令 | 只应在真实装置上执行 |
| `opencvFun.py` | 摄像头采集、A4 外框透视、距离拟合 | OpenCV；使用全局摄像头句柄 |
| `visionRecognize.py` | A4 四点校正、基本图形分类与毫米尺寸换算 | OpenCV、NumPy |
| `measureFun1.py` | 单个圆/正方形/三角形测量 | 输出运行时示例图 |
| `measureFun2.py` | V1/V3 最小正方形边长 | 使用原 `+3`、`/10` 经验换算 |
| `measureFun3.py` | 带数字目标的编号匹配 | Tesseract 优先，TFLite 回退 |
| `measureFun4.py` | V1/V3 多边长分组和列表输出 | 差值阈值为 5 |
| `serialFun.py` | 串口屏命令封装和接收 | `/dev/ttyAMA0`、115200 baud |
| `I2CFun.py` | INA219 采样和最大功率更新 | I2C-1、0x45；一次刷新约阻塞 1 秒 |
| `fh3tf.py` | 28×28 量化模型推理和 OCR | `tflite-runtime`、系统 Tesseract |

`third_party/DFRobot_INA219.py` 是第三方底层驱动，本次仅移动文件，没有格式化
或修改寄存器逻辑。

## 串口命令与测量模式

代码没有提供正式的模式名称；下表名称仅按调用关系描述，不代表串口屏原界面
文案。所有模式均依赖摄像头、串口屏和 INA219。

| 命令帧 | 入口 | 测量内容与算法 | 模型 | 输出 |
| --- | --- | --- | --- | --- |
| `0101FF` | `measureFun1.measure1` | A4 校正后分类圆/正方形/三角形，测直径或边长 | 否 | `t14` 距离、`t15` 尺寸、`t16` 图形类型 |
| `0102FF` | `measureFun2.measure1` | V1 多正方形检测，取最小边长；固定三倍 A4 透视、检测器 `radio=2` | 否 | `t14`、`t15` |
| `0103FF` | `measureFun3.measure2` | V4 裁剪候选框；等待屏幕输入数字并匹配目标 | Tesseract，失败后 TFLite | `t14`、`t15` |
| `0104FF` | `measureFun4.measure1` | V1 检测全部正方形，按阈值 5 分组取平均 | 否 | `t15` 逗号分隔边长 |
| `0105FF` | `measureFun2.measure2` | V3 多正方形检测，取最小边长 | 否 | `t14`、`t15` |
| `0106FF` | `measureFun4.measure2` | V3 检测全部正方形，分组后输出 | 否 | `t15` 逗号分隔边长 |

`measureFun3.measure1` 是 TFLite 优先的备用实现，当前 `main.py` 没有命令分派
到它，因可能具有竞赛现场备用价值而保留。

## 运行环境

### 目标运行环境

- Raspberry Pi OS 或与原装置兼容的 Linux 环境；仓库未记录具体系统版本。
- Python 3、OpenCV、NumPy、PySerial、Tesseract 和 TensorFlow Lite Runtime。
- 一个 OpenCV 可访问的摄像头、陶晶驰串口屏、I2C 总线及 INA219。
- 串口默认 `/dev/ttyAMA0`；INA219 默认 I2C-1、地址 `0x45`。

具体树莓派型号、摄像头型号及串口屏型号未在仓库中完整记录，需要结合原竞赛
装置确认。

### Windows 环境

Windows 可用于阅读代码、Git 管理、语法/AST 检查、README 维护和部分静态图片
算法测试。由于缺少树莓派专用接口和竞赛硬件，Windows 环境无法直接完整运行
主程序；不要把 `/dev/ttyAMA0` 永久改为某个 COM 口来证明程序可运行。

## 安装依赖

仓库没有保留竞赛时的精确包版本，因此依赖文件不编造版本锁定。建议先创建
项目虚拟环境，再选择与目标平台相符的安装方式。

通用 pip 方式：

```bash
python3 -m pip install -r requirements.txt
```

树莓派额外依赖：

```bash
python3 -m pip install -r requirements-rpi.txt
```

`tflite-runtime` 的 wheel 必须匹配树莓派 CPU 架构、操作系统和 Python 版本；
某些组合无法直接从 PyPI 安装。不要为了方便把完整 TensorFlow 当作必选依赖，
当前代码只调用 TFLite Interpreter。

Raspberry Pi OS 也可以通过系统包提供 OpenCV、NumPy、串口、I2C 和 Tesseract，
例如可用包通常包括 `python3-opencv`、`python3-numpy`、`python3-serial`、
`python3-smbus`、`i2c-tools`、`tesseract-ocr`。具体包名和 pip/apt 混用规则会随
系统版本变化，应以目标系统仓库为准，不保证一条命令适用于所有树莓派镜像。

## 硬件与参数配置

共享参数集中在 [`config/settings.py`](config/settings.py)，默认值全部沿用原代码：

| 配置 | 默认值 | 说明 |
| --- | --- | --- |
| 摄像头 | index `0`，1920×1080，5 FPS | `CAMERA_*` |
| 主 ROI | `(730, 240, 500, 490)` | 顺序为 `(x, y, width, height)` |
| A4 尺寸 | 210×297 mm | 透视和尺度基准 |
| 默认透视倍率 | `2` | 个别命令在 `main.py` 中覆盖为 2 或 3 |
| 串口 | `/dev/ttyAMA0`，115200，timeout 1 s | 陶晶驰串口屏 |
| I2C/INA219 | bus 1，地址 `0x45` | DFRobot `ADDRESS4` |
| INA219 线性校准 | `1000, 1000` | 来源未记录，保持原值 |
| 模型 | `models/mnist_cnn_quant.tflite` | 基于项目根目录定位 |
| 运行时图像 | `runtime_output/` | 自动创建且不纳入 Git |

串口屏文本控件映射：`t2` 电流、`t4` 电压、`t6` 功率、`t8` 最大功率、
`t14` 距离、`t15` 边长、`t16` 目标类型。串口结束符为三个 `0xFF`，不得与
屏幕工程协议分开修改。

算法专用阈值仍保留在对应算法文件中，避免一次性重构改变行为，例如：

- `visionRecognize.py`：A4 二值化阈值 40、5×5 开运算、2 cm 内边框。
- `multiSquareDectect.py`：V1 的轮廓面积、四边形和长宽比阈值。
- `multiSquareDectectV3.py`：V3 的 7×7 形态学核及线段组合逻辑。
- `multiSquareDectectV4.py`：数字候选面积范围与 0.70 长宽比阈值。

这些都是与原摄像头、安装高度、视角和现场光照相关的经验值，更换硬件后应
重新采样和标定，不应盲目调整。

## 启动方式

在树莓派项目根目录执行：

```bash
python3 main.py
```

启动前必须确认：

1. 摄像头已连接，索引 0 可用，并允许当前用户访问。
2. 串口屏已连接，串口已启用，`/dev/ttyAMA0` 存在且权限正确。
3. I2C 已启用，INA219 位于 I2C-1 地址 `0x45`。
4. `models/mnist_cnn_quant.tflite` 完整存在。
5. 已安装匹配平台的 `tflite-runtime` 和系统 Tesseract。

`I2CFun.InitI2C()` 在找不到 INA219 时每两秒重试，因此缺少硬件时启动会持续
等待。不要在当前 Windows 环境运行 `main.py` 作为完整验证。

## 测量原理

### A4 参照物与透视校正

代码在固定 ROI 内把图像转为灰度，以阈值 40 反向二值化并进行形态学处理，
选择主要外轮廓近似四边形或使用最小外接矩形。四个点按左上、右上、右下、
左下排序，再映射到 210×297 比例的正视画布。

`visionRecognize.detect_and_warp_a4_in_roi_final()` 用校正后 A4 长边像素数计算
`mm_per_px = 297 / warped_height`。多正方形算法则把 A4 映射为
`210×radio`、`297×radio` 像素，使像素边长可按 `radio` 还原到近似毫米尺度。

### 基本图形尺寸

透视后的 A4 图像先排除四周 20 mm 黑边，再自适应二值化和闭运算。最大内部
轮廓按顶点数和圆度分类：

- 三角形：按轮廓面积拟合等边三角形边长。
- 正方形：对最小外接矩形的宽、高取平均。
- 圆形：圆度大于 0.85 时取最小外接圆直径。

内部结果以毫米计算；串口屏边长使用厘米。非圆/非正方形继续应用原代码的
`+2 mm` 现场补偿，来源未记录。

### 距离拟合

`opencvFun.getDistance()` 使用原项目二次经验公式：

```text
distance = 6.2119 + 99.4911 × ratio + 2.3503 × ratio² + 1
```

代码把结果作为厘米发送到 `t14`。该公式和参数与原竞赛装置的摄像头、安装
高度、视角及标定环境相关；更换硬件后需要重新标定。仓库没有原始标定数据，
因此本次整理没有修改系数。

### 正方形组合与数字目标

V1/V3 在 A4 透视图中筛选面积、四边形、长宽比和边线关系，得到一个或多个
正方形边长。列表模式把差值不超过 5 的相邻结果分组取平均，再应用原 `+3`、
`/10` 经验换算。V4 还裁剪每个正方形内部作为数字候选；屏幕输入目标编号后，
代码先用 Tesseract 匹配，未命中再调用 TFLite 模型。

## TFLite 模型

- 文件：`models/mnist_cnn_quant.tflite`，必须保留。
- 加载模块：`fh3tf.load_model()`；正式入口只加载一次并复用解释器。
- 输入处理：转灰度、缩放到 28×28、除以 255，再按输入张量的 scale 和
  zero-point 量化，并补 batch/channel 维度。
- 输出解释：对输出张量取 argmax 作为数字类别，并按输出量化参数反量化最大值。

模型 FlatBuffer 标识为 `TFL3`。模型来源、训练数据、网络结构和准确率未在仓库
中记录，不能据此编造；这些信息需要原开发者补充。当前 Windows 整理环境没有
完成模型推理验证，也没有验证树莓派上的 `tflite-runtime` wheel。

## 调试、实验与历史代码

- `scripts/diagnostics/`：摄像头 V4L2 快照与 INA219 连续读取，均需真实硬件。
- `scripts/experimental/`：外边框、基础图形、旋转 A4、Tesseract 摄像头和早期
  TFLite 方案；不参与主入口，部分可对静态图片离线运行。
- `archive/together01.py`：早期串口/INA219 整合原型，测量结果是固定占位值；
  导入时会访问 I2C，只作历史对照。
- `assets/examples/`：整理前由正式/实验代码保存的原始画面、中间二值图和标注
  结果；它们有文档与复现价值，不是自动化测试基准。

各目录内 README 记录了文件用途、硬件要求、是否参与主程序和维护建议。

## 静态检查与测试

在不接触真实硬件的环境可执行：

```bash
python3 -m compileall .
python3 -m unittest discover -s tests -v
```

`compileall` 成功只代表 Python 源码可编译，不代表摄像头、串口、I2C、INA219、
Tesseract 或 TFLite 能在树莓派装置上正常工作。

## 已知限制

- 强依赖原竞赛装置，缺少完整的硬件型号、接线图、串口屏工程和系统镜像说明。
- ROI、距离拟合和轮廓阈值与原相机位置、焦距、光照和安装结构绑定。
- A4/参照物检测失败会使后续距离或尺寸测量无法继续。
- 光照、目标倾角、遮挡、打印质量和相机畸变都会影响轮廓与数字识别。
- 数字模式在 OCR 与 TFLite 均未匹配时，会沿用原行为返回第一个候选边长。
- Windows 无法完整运行主程序；仓库没有自动化硬件测试和实测精度数据。
- 最大功率在当前进程内累积，代码没有接入串口屏的复位命令。

## 常见问题

### 摄像头无法打开

检查索引 0、设备连接、V4L2/权限和是否被其他进程占用。可在树莓派运行
`python3 scripts/diagnostics/sun_test.py 0`；该脚本的 640×480 只用于快速诊断，
不代表主程序参数。

### `/dev/ttyAMA0` 不存在或串口权限不足

确认树莓派串口已启用、没有被系统控制台占用、接线和设备树配置正确，并检查
当前用户的串口权限（常见为 `dialout` 组）。不同树莓派型号的设备名可能不同；
确认真实装置后再改 `config/settings.py`，不要提交 Windows COM 口作为默认值。

### INA219 初始化失败或程序一直等待

确认 I2C 已启用，用系统 I2C 工具检查 bus 1 的 `0x45`，核对供电、地址拨码和
接线。驱动依赖 `smbus`；Raspberry Pi OS 通常由 `python3-smbus` 提供。

### 模型文件找不到

模型应位于 `models/mnist_cnn_quant.tflite`。路径由 `Path(__file__)` 推导，不依赖
命令行工作目录；不要把模型加入 `.gitignore`。

### OpenCV 无法导入

确认虚拟环境和 Python 解释器一致。树莓派可选择系统 `python3-opencv` 或 pip
`opencv-python`，但二者混用可能产生 ABI/路径冲突。

### `tflite-runtime` 安装失败

通常是当前 Python 版本或 CPU 架构没有对应 wheel。选择与树莓派系统、Python
和架构匹配的官方/可信发行包；不要用 Windows 安装成功与否推断树莓派状态。

### Tesseract 找不到

`pytesseract` 是 Python 封装，仍需要系统安装 Tesseract 可执行程序。确保命令在
`PATH` 中；实验代码不再写死某个个人 Python 目录。

### 测量误差较大或更换摄像头后参数失效

重新确认 ROI、A4 实际尺寸、相机位置与角度，并采集多距离标定数据重拟合。
不要只调一个轮廓阈值掩盖安装或透视问题。

### Windows 无法运行或工作目录不同导致资源找不到

Windows 缺少 `/dev/ttyAMA0`、I2C 和竞赛硬件是预期现象。模型和正式运行时输出
已按项目根目录定位；旧实验脚本所需输入图片需通过命令行显式提供。

## 第三方代码与许可证

- 项目根目录 `LICENSE` 为 GNU General Public License v3.0，本次未修改。
- `third_party/DFRobot_INA219.py` 文件头声明 Copyright (c) 2010 DFRobot
  Co.Ltd、MIT License，并给出上游仓库链接；原声明完整保留。
- `scripts/diagnostics/set_config.py` 源自同一 DFRobot 示例，保留原文件头；仅把
  导入即访问硬件的代码移入显式入口。
- `models/mnist_cnn_quant.tflite` 的作者、训练数据和许可证未在仓库中记录，发布
  或再分发前需要人工补充来源与授权信息。
- 其他实验代码未发现独立版权头；如来自外部资料，应由原作者补充出处。
