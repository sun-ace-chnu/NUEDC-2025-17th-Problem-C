"""串口命令 0104FF/0106FF 对应的多边长列表测量。"""

import I2CFun as i2c
import multiSquareDectect as square_detector_v1
import multiSquareDectectV3 as square_detector_v3
import opencvFun as vision
import serialFun as display
from config import settings
from measurement_utils import group_and_average


def _format_grouped_lengths(side_lengths):
    sorted_lengths = sorted(side_lengths or [])
    averaged_lengths = group_and_average(
        sorted_lengths,
        settings.SIDE_LENGTH_GROUP_THRESHOLD,
    )
    values = [
        (
            length + settings.SIDE_LENGTH_COMPENSATION
        )
        / settings.PIXELS_PER_CENTIMETER
        for length in averaged_lengths
    ]
    result = ",".join(f"{value:.1f}".rstrip("0").rstrip(".") for value in values)
    return sorted_lengths, result


def measure1(ser, ina, roi, debug=False, transRatio=1):
    """使用多正方形检测 V1，回传分组去重后的全部边长。"""

    frame = vision.get_frame()
    side_lengths, _warped = square_detector_v1.detect_squares(
        frame,
        roi,
        debug=debug,
        radio=transRatio,
    )
    sorted_lengths, result = _format_grouped_lengths(side_lengths)
    print(f"m4.m1 (Original Sorted): {sorted_lengths}")
    print(f"m4.m1 (Averaged Result): {result}")
    display.set_edgelengthString(ser, result)
    i2c.handleI2C(ser, ina)


def measure2(ser, ina, roi, debug=False, transRatio=1):
    """使用多正方形检测 V3，回传分组去重后的全部边长。"""

    frame = vision.get_frame()
    side_lengths, _warped = square_detector_v3.detect_squaresV3(
        frame,
        roi,
        debug=debug,
        radio=transRatio,
    )
    sorted_lengths, result = _format_grouped_lengths(side_lengths)
    print(f"m4.m2 (Original Sorted): {sorted_lengths}")
    print(f"m4.m2 (Averaged Result): {result}")
    display.set_edgelengthString(ser, result)
    i2c.handleI2C(ser, ina)
