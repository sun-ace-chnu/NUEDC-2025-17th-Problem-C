"""带数字标记目标的识别与边长回传。"""

import time

import fh3tf as digit_inference
import I2CFun as i2c
import multiSquareDectectV4 as numbered_square_detector
import opencvFun as vision
import serialFun as display
from measurement_utils import hex_ascii_to_number


def _read_target_digit(ser, ina):
    """等待串口屏输入一个 ASCII 数字；等待期间持续刷新功率信息。"""

    message = display.ReadSerialInfo(ser)
    while message is None:
        i2c.handleI2C(ser, ina)
        message = display.ReadSerialInfo(ser)
        time.sleep(0.1)

    hex_string = message.hex().upper()
    print(f"hex_str: {hex_string}")
    target = hex_ascii_to_number(hex_string)
    print(f"num: {target}")
    return target


def measure1(ser, ina, roi, interpreter, debug=False, transRatio=1):
    """备用方案：先用 TFLite 识别全部候选框，再匹配屏幕输入数字。

    当前 ``main.py`` 未分派到此函数，但它保留了与正式模式相同的数据结构和
    硬件接口，作为竞赛现场备用识别流程。
    """

    frame = vision.get_frame()
    ratio, _warped = vision.get_pixelLengthRatio(
        frame,
        roi,
        debug=debug,
        transRatio=transRatio,
    )
    display.set_distance(ser, vision.getDistance(ratio))

    frames, lengths = numbered_square_detector.get_multi_frame_with_length(
        frame,
        roi,
    )
    if not frames:
        print("未检测到带数字的候选目标")
        i2c.handleI2C(ser, ina)
        return

    predictions = []
    for candidate in frames:
        digit, _confidence, _raw_output = digit_inference.predict_digit(
            interpreter,
            candidate,
        )
        predictions.append(digit)
        print(f"获得预测数字 {digit}")

    target = _read_target_digit(ser, ina)
    result = 0
    for digit, length in zip(predictions, lengths):
        if digit == target:
            result = length
            break
    print(f"result={result}")
    display.set_edgelength(ser, result)
    i2c.handleI2C(ser, ina)


def measure2(ser, ina, roi, interpreter, debug=False, transRatio=1):
    """先用 Tesseract OCR 匹配数字，失败时回退到 TFLite 模型。"""

    frame = vision.get_frame()
    ratio, _warped = vision.get_pixelLengthRatio(
        frame,
        roi,
        debug=debug,
        transRatio=transRatio,
    )
    distance_cm = vision.getDistance(ratio)
    display.set_distance(ser, distance_cm)

    frames, lengths = numbered_square_detector.get_multi_frame_with_length(
        frame,
        roi,
    )
    if not frames:
        print("未检测到带数字的候选目标")
        i2c.handleI2C(ser, ina)
        return

    target = _read_target_digit(ser, ina)
    found = False

    for index, candidate in enumerate(frames):
        digit = digit_inference.ocr_digit(candidate)
        print(f"方法1找到数字 {digit}")
        if digit == target:
            display.set_edgelength(ser, lengths[index])
            print(f"result={lengths[index]}")
            found = True
            break

    if not found:
        print("OCR 未匹配，切换 TFLite 识别")
        for index, candidate in enumerate(frames):
            digit, _confidence, _raw_output = digit_inference.predict_digit(
                interpreter,
                candidate,
            )
            print(f"方法2找到数字 {digit}")
            if digit == target:
                display.set_edgelength(ser, lengths[index])
                print(f"result={lengths[index]}")
                found = True
                break

    if not found:
        # 保留原项目的兜底行为：无法匹配数字时发送第一个候选框的边长。
        display.set_edgelength(ser, lengths[0])
        print(f"未匹配数字，回退到第一个候选结果={lengths[0]}")

    display.set_distance(ser, distance_cm)
    i2c.handleI2C(ser, ina)
