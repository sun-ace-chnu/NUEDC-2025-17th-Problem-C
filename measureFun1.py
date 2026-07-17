"""串口命令 0101FF 对应的单个基本图形测量。"""

import cv2

import I2CFun as i2c
import opencvFun as vision
import serialFun as display
import visionRecognize as shape_recognition
from config import settings


def measure1(ser, ina, roi, debug=False, transRatio=1):
    """检测 A4 参照物内的圆、正方形或三角形并回传尺寸。

    返回给串口屏的距离和边长单位均为厘米；内部图形识别以毫米计算，发送前
    除以 10。三角形等非圆/非正方形目标继续使用原项目的 2 mm 经验补偿。
    """

    frame = vision.get_frame()
    if frame is None:
        raise RuntimeError("未获取到摄像头画面")
    cv2.imwrite(str(settings.runtime_output_path("frame_temp.jpg")), frame)

    mm_per_px, annotated_frame, warped_a4 = (
        shape_recognition.detect_and_warp_a4_in_roi_final(
            frame,
            roi,
            visualize=False,
        )
    )
    cv2.imwrite(
        str(settings.runtime_output_path("final_frame.jpg")),
        annotated_frame,
    )
    if mm_per_px is None or warped_a4 is None:
        raise RuntimeError("未在 ROI 中检测到有效 A4 纸四边形")

    ratio, _warped = vision.get_pixelLengthRatio(
        frame,
        roi,
        debug=debug,
        transRatio=transRatio,
    )
    distance_cm = vision.getDistance(ratio)
    display.set_distance(ser, distance_cm)
    print(f"distance: {distance_cm} cm")

    shape, size_mm, annotated_shape = shape_recognition.detect_and_measure_shape(
        warped_a4,
        mm_per_px,
    )
    cv2.imwrite(
        str(settings.runtime_output_path("annotated_shape_img.jpg")),
        annotated_shape,
    )
    print(f"Detected shape: {shape}, Size: {size_mm} mm")

    # 原竞赛现场经验补偿；参数来源未在仓库中记录。
    if shape not in {"Circle", "Square"}:
        size_mm += 2
    display.set_edgelength(ser, size_mm / 10)
    display.set_object_info(ser, shape)
    i2c.handleI2C(ser, ina)
