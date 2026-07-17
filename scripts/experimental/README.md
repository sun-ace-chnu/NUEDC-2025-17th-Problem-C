# 算法实验代码

本目录保存未接入当前 `main.py` 或已被正式实现替代的视觉/OCR 方案。它们不是
自动化测试，部分脚本需要图片、摄像头、Tesseract 或 TFLite Runtime。

| 文件 | 用途 | 是否参与主程序 | 运行条件/维护建议 |
| --- | --- | --- | --- |
| `border_recognition.py` | 在 ROI 中提取最大外边框 | 否 | 可离线调用；保留作轮廓方案对照 |
| `detectBasicObjectFun.py` | 圆、三角形、正方形的早期检测函数 | 否 | 可离线调用；正式单图形模式使用 `visionRecognize.py` |
| `fahui3.py` | A4 内数字方框提取和 TFLite 推理实验 | 否 | 需要输入图片、模型和 TFLite Runtime |
| `figure.py` | Tesseract 实时摄像头数字识别实验 | 否 | 需要摄像头和系统 Tesseract |
| `persTransFun.py` | 旋转 A4 纸透视校正实验 | 否 | 可对静态图片运行；需提供正确 ROI |
| `square_detector_demo.py` | V1/V3 多正方形检测器的离线入口 | 否（调用正式算法模块） | 可对静态图片运行；默认 ROI 来自配置 |

脚本中的阈值来自竞赛调试过程，仓库没有完整标定记录；更换样例、光照或相机后
结果可能不同。不要仅因这些文件未被主入口导入就删除，它们仍有算法对照价值。
