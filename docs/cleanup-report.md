# 工程化整理报告

整理日期：2026-07-16（Windows 静态整理环境）

## 1. 项目与版本控制概况

- 用户给出的 `D:\code1` 实际不存在；本机唯一匹配目录为 `D:\code01`，且其
  `origin` 为 `https://github.com/sun-ace-chnu/NUEDC-2025-17th-Problem-C.git`，
  因此在该原始工作区继续，没有克隆或创建副本。
- 初始分支：`main`；整理分支：`refactor/project-cleanup`。
- 初始最近提交：`9a8af54`、`ebe0b80`、`ffcbb87`。
- 初始工作区已有改动：暂存新增 `.idea/vcs.xml`（6 行 JetBrains VCS 映射）。
  该文件属于用户明确要求清理的 `.idea` 范围；内容已在整理前审计中记录，随后
  取消暂存并与其他 IDE 文件一起删除。
- 全程未执行 `clone`、`pull`、`fetch`、`push`、历史重写、合并或 commit。

项目使用 Python，核心依赖为 OpenCV、NumPy、PySerial、Tesseract/Pytesseract、
TensorFlow Lite Runtime 和树莓派 `smbus`。目标平台是连接摄像头、串口屏、
I2C-1/INA219 的树莓派；正式入口为 `main.py`。

## 2. 整理前审计结论

### 正式主调用链

`main.py` 按摄像头、串口、INA219、TFLite 顺序初始化，然后读取串口命令并调用
`measureFun1.py`～`measureFun4.py`。核心视觉模块为 `opencvFun.py`、
`visionRecognize.py` 和三套 `multiSquareDectect*.py`；显示与功率模块为
`serialFun.py`、`I2CFun.py` 和 DFRobot 驱动。

### 主要问题

- 65 个初始已跟踪文件中包含 27 个 `.pyc` 和 5 个 JetBrains `.idea` 文件；
  根目录另有未跟踪 `workspace.xml` 与空 `.junie`。
- 正式代码、硬件诊断、算法实验、早期原型、模型和运行时图片全部混在根目录。
- README 只有两行英文，未记录硬件、依赖、命令映射、测量原理和限制。
- 模型、调试图片使用依赖当前工作目录的相对路径；实验文件包含个人
  `/home/pi/anaconda3/...` 路径。
- 正式模块存在重复导入和大量无引用导入；多正方形核心模块因无关的演示代码
  强制依赖 Matplotlib。
- `multiSquareDectectV4.py` 在 `debug=False` 时仍无条件 `cv2.waitKey(0)`，
  正式 `0103FF` 模式会等待按键并可能永久阻塞。
- `measureFun3.measure1` 按旧数据结构使用 V4 返回值；`measureFun3.measure2`
  在无候选框时会访问 `lengthList[0]`。
- `I2CFun.ResetMaxPower()` 无仓库内引用，并引用未定义的 `ser` 与
  `set_max_power`，无法调用。
- 三个多正方形文件的独立演示把文件名字符串直接传入需要 NumPy 帧的函数，
  且依赖仓库中不存在的 `150cm_m.jpg`。
- `visionRecognize.py` 保留了一整段已被活动实现替代的注释代码。
- INA219 示例和早期原型在普通导入时就访问 I2C；第三方与自有代码边界不清晰。
- 未提供依赖文件、根 `.gitignore`、纯函数测试或官方题目 PDF。

## 3. 修改与新增文件

### 正式代码

| 文件 | 修改内容 |
| --- | --- |
| `main.py` | 清理导入；补充主流程/命令注释；使用集中配置和模型绝对路径；保留硬件初始化顺序；增加摄像头/模型失败提示 |
| `config/settings.py` | 集中摄像头、ROI、A4、串口、控件、I2C、模型、距离拟合与经验换算默认值 |
| `opencvFun.py` | 使用集中参数和运行输出目录；补充距离单位/公式说明；清理未使用局部变量 |
| `serialFun.py` | 提取统一文本控件写入；保持原控件、格式、波特率和三个 `0xFF` 结束符 |
| `I2CFun.py` | 更新第三方导入路径；补充采样/阻塞说明；集中 I2C 和校准参数；删除损坏且无引用的复位函数 |
| `measureFun1.py` | 删除无效导入和无引用边长辅助函数；补充 A4/图形/单位说明；输出移至 `runtime_output`；检测失败给出明确异常 |
| `measureFun2.py` | 删除无效导入和大段失效注释；合并重复的最小边长发送逻辑；默认经验值不变 |
| `measureFun3.py` | 删除无效导入；提取纯十六进制转换；修复备用流程的 V4 返回结构；为空候选增加安全返回；保留 OCR→TFLite→首候选兜底顺序 |
| `measureFun4.py` | 删除重复/注释实现；提取分组与格式化逻辑；V1/V3 外部接口和阈值保持不变 |
| `fh3tf.py` | 修正 `orc` 拼写并保留兼容别名；准确记录三元返回值；移除未使用 PIL；TFLite 缺失时给出平台提示；修复独立诊断入口 |
| `visionRecognize.py` | 移除重复导入和被替代的注释实现；运行图片改用配置路径；`np.int0` 改为 `np.intp` 兼容写法 |
| `multiSquareDectect.py` | 移除无关 sys/os/重复 NumPy/Matplotlib 导入和已损坏演示入口，算法阈值未改 |
| `multiSquareDectectV3.py` | 同上；修复空帧错误信息中未定义的 `image_path`；清理未使用局部变量 |
| `multiSquareDectectV4.py` | 同上；无条件 `waitKey(0)` 改为仅调试时等待；修复空帧提示；清理未使用局部变量 |
| `measurement_utils.py` | 新增无硬件依赖的分组平均和十六进制 ASCII 数字转换 |

### 文档、配置与测试

| 文件 | 说明 |
| --- | --- |
| `.gitignore` | 忽略 Python/IDE/虚拟环境/检查缓存、日志和运行时图片；不忽略模型、PDF、示例图和配置 |
| `.gitattributes` | Python/Markdown 等文本统一 LF，JPG/PDF/TFLite 明确按二进制处理，便于树莓派复现 |
| `README.md` | 完整中文项目文档、模式表、依赖、硬件、原理、限制、FAQ、第三方与许可证说明 |
| `requirements.txt` | 仅记录实际通用导入所需依赖，不编造版本 |
| `requirements-rpi.txt` | 引用通用依赖并增加 `tflite-runtime`；说明 `smbus` 通常来自系统包 |
| `docs/architecture.md` | 静态调用图、入口副作用和资源路径 |
| `docs/cleanup-report.md` | 本报告 |
| `tests/test_pure_functions.py` | 5 个不访问硬件的 `unittest` 用例 |
| `archive/README.md` | 历史原型用途、导入副作用和维护建议 |
| `scripts/diagnostics/README.md` | 摄像头/INA219 诊断脚本说明 |
| `scripts/experimental/README.md` | 每个实验方案的用途、依赖、主入口关系和建议 |
| `third_party/README.md` | DFRobot 来源、版本和 MIT 许可边界 |
| `scripts/experimental/square_detector_demo.py` | 替代三个核心模块中损坏的静态图片演示入口 |

`config/__init__.py` 与 `third_party/__init__.py` 用于明确包边界。

## 4. 删除文件与依据

### Python 缓存（27 个，全部已跟踪）

删除 `__pycache__/` 中以下文件；依据是它们都是可由源码重新生成、与 Python
3.8/3.11 解释器绑定的运行缓存：

- `DFRobot_INA219.cpython-311.pyc`、`DFRobot_INA219.cpython-38.pyc`
- `I2CFun.cpython-311.pyc`、`I2CFun.cpython-38.pyc`
- `detectBasicObjectFun.cpython-311.pyc`、`detectBasicObjectFun.cpython-38.pyc`
- `fh3tf.cpython-38.pyc`
- `measureFun1.cpython-311.pyc`、`measureFun1.cpython-38.pyc`
- `measureFun2.cpython-311.pyc`、`measureFun2.cpython-38.pyc`
- `measureFun3.cpython-38.pyc`
- `measureFun4.cpython-311.pyc`、`measureFun4.cpython-38.pyc`
- `multiSquareDectect.cpython-311.pyc`、`multiSquareDectect.cpython-38.pyc`
- `multiSquareDectectV3.cpython-311.pyc`、`multiSquareDectectV3.cpython-38.pyc`
- `multiSquareDectectV4.cpython-38.pyc`
- `opencvFun.cpython-311.pyc`、`opencvFun.cpython-38.pyc`
- `persTransFun.cpython-311.pyc`、`persTransFun.cpython-38.pyc`
- `serialFun.cpython-311.pyc`、`serialFun.cpython-38.pyc`
- `visionRecognize.cpython-311.pyc`、`visionRecognize.cpython-38.pyc`

### IDE/空目录

- 删除已跟踪 `.idea/.gitignore`、`code01.iml`、`inspectionProfiles/profiles_settings.xml`、
  `misc.xml`、`modules.xml`：均为本机 JetBrains 项目配置。
- 删除未跟踪 `.idea/workspace.xml`：本地工作区状态。
- 删除初始已暂存 `.idea/vcs.xml`：用户既有改动，但属于明确要求清理的 IDE
  配置；已在修改前记录其 6 行内容和状态。
- 删除空 `.junie/plans/`：无文件、无项目用途。

没有删除 `.tflite`、标定/经验参数、第三方驱动、官方 PDF 或无法确认用途的算法。

## 5. 移动与归档文件

| 原路径 | 新路径 | 用途与原因 | 主程序 |
| --- | --- | --- | --- |
| `mnist_cnn_quant.tflite` | `models/mnist_cnn_quant.tflite` | 必需数字模型，资源归类 | 是 |
| `DFRobot_INA219.py` | `third_party/DFRobot_INA219.py` | 明确 DFRobot/MIT 第三方边界 | 是 |
| `frame_temp.jpg` | `assets/examples/frame_temp.jpg` | 原始实拍调试帧，保留文档价值 | 否 |
| `final_frame.jpg` | `assets/examples/final_frame.jpg` | ROI/A4 标注示例 | 否 |
| `annotated_shape_img.jpg` | `assets/examples/annotated_shape_img.jpg` | 三角形尺寸标注示例 | 否 |
| `threshold_roi.jpg` | `assets/examples/threshold_roi.jpg` | A4 ROI 二值化示例 | 否 |
| `image_open.jpg` | `assets/examples/image_open.jpg` | 形态学开运算示例 | 否 |
| `blurred.jpg` | `assets/examples/blurred.jpg` | 旧图形预处理示例 | 否 |
| `thresh.jpg` | `assets/examples/thresh.jpg` | 旧阈值处理示例 | 否 |
| `sun_test.py` | `scripts/diagnostics/sun_test.py` | V4L2 摄像头诊断 | 否 |
| `set_config.py` | `scripts/diagnostics/set_config.py` | DFRobot INA219 示例/诊断 | 否 |
| `border_recognition.py` | `scripts/experimental/border_recognition.py` | 未接入主流程的外框方案 | 否 |
| `detectBasicObjectFun.py` | `scripts/experimental/detectBasicObjectFun.py` | 早期基础图形算法，主流程只存在无效导入 | 否 |
| `fahui3.py` | `scripts/experimental/fahui3.py` | 早期 A4 数字方框/TFLite 方案 | 否 |
| `figure.py` | `scripts/experimental/figure.py` | Tesseract 实时相机实验 | 否 |
| `persTransFun.py` | `scripts/experimental/persTransFun.py` | 旋转 A4 透视实验，主流程仅有无效导入 | 否 |
| `together01.py` | `archive/together01.py` | 固定占位结果的早期整合原型 | 否 |

核心 `main.py` 和测量模块保持根目录，`python3 main.py` 启动方式不变。所有正式
导入、第三方导入、模型路径和实验脚本项目根定位均已同步更新。

## 6. 删除的代码

- 删除 `I2CFun.ResetMaxPower()`：全仓库无引用，且引用未定义名称，无法工作。
- 删除 `measureFun1.calculate_average_side_length()`：全仓库无调用，正式算法使用
  `visionRecognize.detect_and_measure_shape()`。
- 删除 `visionRecognize.py` 中被当前 6.1 实现完全替代的 137 行注释函数。
- 删除 `measureFun4.py` 的旧注释实现和两个未使用的 `newList`。
- 删除 V1/V3/V4 三个模块中的 `set_chinese_font()`、Matplotlib 依赖和错误的
  `__main__` 示例；用一个可读取真实图片的实验入口替代。
- 删除核心代码中已由 AST 和名称引用确认无用的 `cv2`、`numpy`、`math`、
  `time`、`sys`、`os`、`PIL.Image`、`pytesseract`、实验模块别名等导入。
- 第三方驱动中未使用的 `time` 导入未删除，避免对上游文件产生无意义差异。
- 清理 `opencvFun.py`、V3、V4 中确定未使用的局部解包变量。

多版本正方形辅助函数没有合并：V1/V3/V4 均被正式模式调用，算法细节和阈值
存在差异，强行共用会提高硬件回归风险。

## 7. 疑似无用但保留的内容

- `measureFun3.measure1()`：主入口未调用，但代表 TFLite 优先的现场备用流程。
- `visionRecognize.clean_digits()`：仓库内无调用，可能供离线数字预处理复用。
- V1/V3/V4 中部分几何辅助函数：存在跨函数调用或算法版本对照价值。
- `scripts/experimental/` 全部算法：不参与主入口，但用途可辨、可能需要离线复现。
- `archive/together01.py`：只作历史开发对照，不能误认为正式功能。
- 7 张 JPG：可确认是运行/调试输出，但展示了同一实拍流程的原图、阈值、形态学
  和标注结果，已移至示例目录而非删除。
- TFLite 模型：正式 `0103FF` 模式必需；来源/许可证不明不等于无用。
- 距离拟合、ROI、轮廓、面积、长宽比和误差补偿参数：来源记录不足，但均影响
  原装置行为，全部保留原值。

## 8. 注释、配置和依赖整理

新增中文模块说明和 docstring，重点覆盖：正式主循环、六条串口命令、摄像头
参数、ROI 顺序、A4 尺度、透视点顺序、毫米/厘米换算、二次距离拟合、数字模型
输入输出、OCR 回退、INA219 地址/采样、串口控件和可能阻塞的循环。

集中配置包括摄像头、主 ROI、A4 尺寸、串口路径/波特率/超时、控件编号、
I2C bus/address、INA219 校准、模型路径、运行输出目录、距离系数及共享经验换算。
默认值未调整。算法版本特有的二值化、形态学、轮廓面积和几何判定阈值仍留在
对应模块，避免大范围移动造成风险。

通用依赖与树莓派专用依赖已分开说明。没有执行 `pip freeze`，没有安装 Ruff，
没有编造精确版本或把完整 TensorFlow 设为必选依赖。

## 9. README 覆盖内容

根 README 已包含项目介绍、官方题目、已实现功能、正式工作流、目录树、核心
模块、六条命令与模式、树莓派/Windows 边界、依赖安装、硬件配置、启动前置、
测量原理、距离公式、TFLite 输入输出、诊断/实验/历史代码、静态检查、已知限制、
常见问题、第三方代码与 GPLv3/MIT/模型来源说明。

## 10. 官方赛题 PDF

- 来源：用户提供的全国大学生电子设计竞赛官方地址。
- 保存路径：`docs/2025年全国大学生电子设计竞赛-C题-基于单目视觉的目标物测量装置.pdf`。
- 文件大小：796,463 字节。
- 文件头：`%PDF-1.7`；SHA-256：
  `388c204bf489abc6f15976e9526cbaeccb8e4eb678250cb28d0ac46edaa3e722`。
- Poppler 识别为 4 页 A4、PDF 1.7、未加密；四页均渲染并目视检查，标题、正文、
  图示和评分表清晰，无 HTML 错误页、缺页或裁切。
- README 相对链接已指向该文件，`.gitignore` 未排除 PDF。

## 11. 静态检查

已执行或计划在最终状态再次执行：

```powershell
python -m compileall .
python -m unittest discover -s tests -v
git diff --check
git status --short
git diff --stat
```

结果：Python 全量编译通过；5 个纯函数测试通过；AST 解析无语法错误、无重复
顶层定义，除保持原样的第三方驱动 `time` 外无未使用导入；本地模块导入路径
全部可解析，未发现循环依赖。当前环境没有 Ruff，按要求未修改全局 Python 环境，
因此跳过 `ruff check .`。

这些检查均为静态或纯函数验证，不是硬件运行测试。未执行 `python main.py`。

## 12. 无法验证的内容

由于当前 Windows 环境没有竞赛装置，以下均未验证：摄像头 1920×1080/5 FPS
实际采集、`/dev/ttyAMA0` 串口屏协议、I2C-1、INA219 0x45 与校准、树莓派设备
权限、Tesseract 系统调用、TFLite Runtime 在目标树莓派的安装与推理、六个模式
整机流程、实际距离/尺寸精度、功耗测量准确度和长时间稳定性。

## 13. 行为风险与回归重点

低风险修改包括缓存/IDE 清理、文档、依赖说明、无用导入、纯函数提取、资源路径
和调试输出目录。串口命令、控件、结束符、硬件默认值、距离公式、阈值和初始化
顺序均未改变。

需要树莓派回归的修改：

1. 模型和驱动移动后新路径能否在实际启动脚本/服务中正确解析。
2. `main.py` 在摄像头或模型失败时现在给出明确异常，而非继续进入后续循环。
3. V4 的 `waitKey(0)` 只在 `debug=True` 时调用；这是为解除正式模式确定性阻塞
   的行为修复，应重点验证 `0103FF` 处理时序。
4. 数字候选为空时现在安全返回，不再抛出列表越界；屏幕在失败场景下的期望提示
   尚未定义。
5. 串口文本发送代码做了内部复用，需用真实屏幕确认六个控件显示格式完全一致。
6. `runtime_output/` 替代根目录写图，不影响计算，但外部脚本若依赖旧图片位置需更新。

## 14. 需要人工确认

- 具体树莓派、摄像头、串口屏型号，摄像头安装高度/焦距和完整接线图。
- 串口屏工程文件、六个按钮的用户界面名称，以及数字输入帧是否始终为单字节 ASCII。
- ROI、距离拟合、`+2 mm`、`+3`、`/10`、分组阈值 5 和 INA219 `1000,1000`
  的原始标定记录。
- `mnist_cnn_quant.tflite` 的作者、训练数据、准确率和许可证。
- 竞赛时实际 Python/OpenCV/TFLite/PySerial/Pytesseract 版本。
- `measureFun3.measure1`、`visionRecognize.clean_digits` 和各实验算法是否还需长期维护。
- 示例图片含现场环境和人物局部，公开发布前是否需要隐私审查或替换。
- 历史原型 `together01.py` 是否在完成回归后可以从后续版本移除。

## 15. 最终 Git 工作区统计

- 分支：`refactor/project-cleanup`。
- 暂存区：0 项；所有内容修改均未暂存。新增文件仅设置 intent-to-add，以便
  普通 `git diff` 显示内容。
- `git status --short`：82 个状态条目，其中修改 14、添加 19、删除 34、
  Git 识别的重命名 15。
- 逻辑口径：17 个真正新增文件、32 个真正删除文件、17 个移动/归档文件；
  两个诊断脚本因移动后修改较多，被 Git 显示为“删除 + 添加”。
- `git diff --shortstat`：82 files changed，1987 insertions(+)，1168 deletions(-)。
- 未解决静态错误：无。未解决事项均为需要真实树莓派装置或原开发记录确认的
  硬件、标定、模型来源和依赖版本问题。
