"""串口命令 0102FF/0105FF 对应的最小正方形边长测量。"""

import I2CFun as i2c
import multiSquareDectect as square_detector_v1
import multiSquareDectectV3 as square_detector_v3
import opencvFun as vision
import serialFun as display
from config import settings


def _send_smallest_length(ser, side_lengths):
    minimum = min(side_lengths) if side_lengths else 0
    print(f"Detected square side lengths: {side_lengths}")
    print(f"Result: {minimum}")

    # +3 像素和 /10 均为原竞赛装置的经验换算，未在仓库中记录标定来源。
    length_cm = (
        minimum + settings.SIDE_LENGTH_COMPENSATION
    ) / settings.PIXELS_PER_CENTIMETER
    display.set_edgelength(ser, length_cm)


def measure1(ser, ina, roi, debug=False, transRatio=1):
    """使用多正方形检测 V1，回传检测到的最小边长。"""

    frame = vision.get_frame()
    ratio, _warped = vision.get_pixelLengthRatio(
        frame,
        roi,
        debug=debug,
        transRatio=transRatio,
    )
    display.set_distance(ser, vision.getDistance(ratio))

    side_lengths, _detector_warped = square_detector_v1.detect_squares(
        frame,
        roi,
        debug=debug,
        radio=2,
    )
    _send_smallest_length(ser, side_lengths)
    i2c.handleI2C(ser, ina)


def measure2(ser, ina, roi, debug=False, transRatio=1):
    """使用多正方形检测 V3，回传检测到的最小边长。"""

    frame = vision.get_frame()
    ratio, _warped = vision.get_pixelLengthRatio(
        frame,
        roi,
        debug=debug,
        transRatio=transRatio,
    )
    display.set_distance(ser, vision.getDistance(ratio))

    side_lengths, _detector_warped = square_detector_v3.detect_squaresV3(
        frame,
        roi,
        debug=debug,
        radio=2,
    )
    _send_smallest_length(ser, side_lengths)
    i2c.handleI2C(ser, ina)
