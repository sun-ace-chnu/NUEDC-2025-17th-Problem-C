"""集中保存与硬件、资源路径和原竞赛标定相关的默认参数。

这些数值均来自整理前的代码。本次整理只集中管理，没有重新标定或调整。
更换摄像头、安装位置、串口屏或 INA219 地址后，应在真实树莓派装置上复核。
"""

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = PROJECT_ROOT / "models" / "mnist_cnn_quant.tflite"
RUNTIME_OUTPUT_DIR = PROJECT_ROOT / "runtime_output"

# 摄像头参数：原项目使用索引 0、1920x1080、5 FPS。
CAMERA_INDEX = 0
CAMERA_WIDTH = 1920
CAMERA_HEIGHT = 1080
CAMERA_FPS = 5

# ROI 坐标顺序为 (x, y, width, height)，基于 1920x1080 画面。
DEFAULT_ROI = (730, 240, 500, 490)
DEFAULT_TRANSFORM_RATIO = 2

# A4 纸作为尺度基准；尺寸单位为毫米。
A4_WIDTH_MM = 210.0
A4_HEIGHT_MM = 297.0
A4_INNER_CROP_MM = (22, 22, 166, 253)

# 原竞赛装置的距离拟合参数：y = c0 + c1*x + c2*x^2 + offset。
# 参数来源未在仓库中记录，与相机和安装结构绑定，更换硬件后需要重新标定。
DISTANCE_COEFFICIENTS = (6.2119, 99.4911, 2.3503)
DISTANCE_OFFSET = 1.0

# 陶晶驰串口屏默认连接参数及文本控件编号。
SERIAL_PORT = "/dev/ttyAMA0"
SERIAL_BAUD_RATE = 115200
SERIAL_TIMEOUT_SECONDS = 1
DISPLAY_COMPONENTS = {
    "current": "t2",
    "voltage": "t4",
    "power": "t6",
    "max_power": "t8",
    "distance": "t14",
    "edge_length": "t15",
    "object_info": "t16",
}

# INA219 使用树莓派 I2C-1，总线地址为 DFRobot 驱动中的 ADDRESS4 (0x45)。
I2C_BUS = 1
INA219_I2C_ADDRESS = 0x45
INA219_CALIBRATION_READING_MA = 1000
INA219_CALIBRATION_REFERENCE_MA = 1000

# 多目标边长后处理中的原现场经验参数，单位仍沿用原算法的像素/厘米约定。
SIDE_LENGTH_GROUP_THRESHOLD = 5
SIDE_LENGTH_COMPENSATION = 3
PIXELS_PER_CENTIMETER = 10


def runtime_output_path(filename: str) -> Path:
    """返回运行时输出路径，并按需创建本地输出目录。"""

    RUNTIME_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    return RUNTIME_OUTPUT_DIR / filename
