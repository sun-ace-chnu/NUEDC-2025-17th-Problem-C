"""树莓派正式主入口：初始化硬件并按串口屏命令分派测量模式。"""

import time

import fh3tf as digit_inference
import I2CFun as i2c
import measureFun1 as measure_mode_1
import measureFun2 as measure_mode_2
import measureFun3 as measure_mode_3
import measureFun4 as measure_mode_4
import opencvFun as vision
import serialFun as display
from config import settings


def handle_data(
    data,
    ser,
    ina,
    roi,
    interpreter,
    transRatio=settings.DEFAULT_TRANSFORM_RATIO,
):
    """根据串口屏按键帧调用对应测量实现。

    串口命令是原竞赛屏幕工程约定的三字节事件帧。为保持兼容性，命令值、
    各模式使用的算法版本和透视倍率均保持整理前的默认值。
    """

    command = data.hex().upper()
    if command == "0101FF":
        # 单个基本图形：A4 校正后识别圆、正方形或三角形。
        measure_mode_1.measure1(ser, ina, roi, debug=False, transRatio=2)
    elif command == "0102FF":
        # 多正方形方案 V1；原代码为此命令固定使用 3 倍透视尺寸。
        measure_mode_2.measure1(ser, ina, roi, transRatio=3)
    elif command == "0103FF":
        # 带数字目标：先用 Tesseract，失败后回退到 TFLite 模型。
        measure_mode_3.measure2(
            ser,
            ina,
            roi,
            interpreter,
            transRatio=transRatio,
        )
    elif command == "0104FF":
        # 多正方形方案 V1，输出分组后的全部边长。
        measure_mode_4.measure1(ser, ina, roi, transRatio=transRatio)
    elif command == "0105FF":
        # 多正方形方案 V3，输出最小边长。
        measure_mode_2.measure2(ser, ina, roi, transRatio=transRatio)
    elif command == "0106FF":
        # 多正方形方案 V3，输出分组后的全部边长。
        measure_mode_4.measure2(ser, ina, roi, transRatio=transRatio)


def main():
    """初始化竞赛硬件并持续处理串口屏事件。

    此函数依赖摄像头、``/dev/ttyAMA0``、I2C-1、INA219 和 TFLite Runtime，
    只应在连接好竞赛装置的树莓派环境执行。
    """

    camera = vision.InitCamera()
    if camera is None:
        raise RuntimeError("摄像头初始化失败，请检查设备索引、连接和访问权限。")

    # 硬件初始化顺序保持原项目不变：摄像头 -> 串口屏 -> INA219 -> 模型。
    ser = display.open_serial_port()
    ina = i2c.InitI2C()
    interpreter = digit_inference.load_model(settings.MODEL_PATH)
    if interpreter is None:
        raise RuntimeError(
            f"TFLite 模型加载失败，请检查运行库和模型文件: {settings.MODEL_PATH}"
        )

    roi = settings.DEFAULT_ROI
    transform_ratio = settings.DEFAULT_TRANSFORM_RATIO
    print("开始主函数")

    while True:
        try:
            message = display.ReadSerialInfo(ser)
            while message is None:
                # 等待按键期间持续刷新电压、电流、功率和最大功率。
                i2c.handleI2C(ser, ina)
                message = display.ReadSerialInfo(ser)
                time.sleep(0.1)
            print(message.hex().upper())
            handle_data(
                message,
                ser,
                ina,
                roi,
                interpreter,
                transform_ratio,
            )
        except Exception as exc:
            # 竞赛现场需要保持主循环存活；异常会打印并等待下一条屏幕事件。
            print(f"处理串口数据时出错: {exc}")


if __name__ == "__main__":
    main()
