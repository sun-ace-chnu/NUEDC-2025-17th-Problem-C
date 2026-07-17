# 静态架构与调用关系

本文按 2026-07-16 整理后的本地代码记录，不代表真实硬件回归测试结果。

```mermaid
flowchart TD
    Main["main.py\n正式入口"] --> Camera["opencvFun.InitCamera"]
    Main --> Serial["serialFun.open_serial_port"]
    Main --> INA["I2CFun.InitI2C\nDFRobot INA219"]
    Main --> Model["fh3tf.load_model\nTFLite"]
    Serial --> Dispatch["handle_data\n0101FF～0106FF"]
    Dispatch --> M1["measureFun1\n基本图形"]
    Dispatch --> M2["measureFun2\n最小正方形"]
    Dispatch --> M3["measureFun3\n数字目标"]
    Dispatch --> M4["measureFun4\n多边长列表"]
    M1 --> Vision["visionRecognize\nA4/圆/三角形/正方形"]
    M2 --> V1["multiSquareDectect V1"]
    M2 --> V3["multiSquareDectectV3"]
    M3 --> V4["multiSquareDectectV4\n候选框裁剪"]
    M3 --> OCR["Tesseract 优先"]
    M3 --> Model
    M4 --> V1
    M4 --> V3
    M1 --> INA
    M2 --> INA
    M3 --> INA
    M4 --> INA
    INA --> Serial
```

## 入口与副作用

- `main.py` 是唯一正式整机入口；启动即按摄像头、串口、I2C、模型顺序初始化。
- `fh3tf.py` 也提供静态图片模型诊断入口，但不连接摄像头或串口。
- `scripts/diagnostics/` 中脚本需要显式执行，普通导入不再初始化硬件。
- `archive/together01.py` 是例外：它保留早期原型的导入时 I2C 初始化，只能作
  历史对照，不应被正式程序或测试导入。
- `scripts/experimental/` 不参与主调用图，详见目录内 README。

## 资源路径

- 模型路径：`config.settings.MODEL_PATH`。
- 正式/诊断运行输出：`config.settings.RUNTIME_OUTPUT_DIR`，默认 `runtime_output/`。
- 文档示例图：`assets/examples/`，由整理前根目录中的运行输出移动而来。
- 官方赛题：`docs/2025年全国大学生电子设计竞赛-C题-基于单目视觉的目标物测量装置.pdf`。

正式代码不再依赖个人用户目录或当前命令行目录定位模型。
