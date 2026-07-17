# 硬件诊断脚本

这些脚本不参与 `main.py` 的正式入口，需要在连接相应硬件的树莓派上单独运行。

| 文件 | 用途 | 硬件/环境要求 | 维护建议 |
| --- | --- | --- | --- |
| `sun_test.py` | 通过 OpenCV V4L2 打开指定摄像头并保存一帧 | Linux/V4L2 摄像头 | 保留，用于装置部署排障 |
| `set_config.py` | 配置并连续读取 DFRobot INA219 | I2C-1、地址 0x45、`smbus` | 保留，来源为第三方示例；参数变更需硬件确认 |

示例：

```bash
python3 scripts/diagnostics/sun_test.py 0
python3 scripts/diagnostics/set_config.py
```

两个脚本都可能长时间占用硬件；`set_config.py` 会持续循环，使用 `Ctrl+C` 结束。
