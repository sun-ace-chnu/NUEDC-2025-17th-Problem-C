import cv2
import numpy as np
import opencvFun as ofun
import serialFun as sfun
import I2CFun as ifun
import detectBasicObjectFun as dboFun
import time
import math
import visionRecognize as vrFun

def measure1(ser, ina, roi, debug=False,transRatio=1):
    frame=None
    frame = ofun.get_frame()
    cv2.imwrite("frame_temp.jpg", frame)  # 保存调试图像
    mm_px_ratio, final_frame, warped_a4_img = vrFun.detect_and_warp_a4_in_roi_final(
            frame,
            roi,
            visualize=False  # 在最终测试时可以关闭中间窗口
        )
    cv2.imwrite("final_frame.jpg",final_frame) # 保存调试图像
    ratio, warped = ofun.get_pixelLengthRatio(frame, roi, debug=debug,transRatio=transRatio)
    print(f"我要的ratio是{ratio}")
    distance = ofun.getDistance(ratio)
    sfun.set_distance(ser, distance)
    print(f"distance: {distance} mm")
    shape, size, annotated_shape_img = vrFun.detect_and_measure_shape(warped_a4_img, mm_px_ratio)
    cv2.imwrite("annotated_shape_img.jpg",annotated_shape_img) # 保存调试图像
    print(f"Detected shape: {shape}, Size: {size} mm")
    if shape!="Circle" and shape !="Square":
        size=size+2
    sfun.set_edgelength(ser, size/10)
    sfun.set_object_info(ser, shape)
    ifun.handleI2C(ser,ina)


def calculate_average_side_length(approx):
    points = approx.reshape(-1, 2)
    num_points = len(points)
    side_lengths = []
    for i in range(num_points):
        p1 = points[i]
        p2 = points[(i + 1) % num_points]  # 处理首尾相连
        distance = math.sqrt((p2[0]-p1[0])**2 + (p2[1]-p1[1])**2)
        side_lengths.append(distance)
    return sum(side_lengths) / num_points, side_lengths
