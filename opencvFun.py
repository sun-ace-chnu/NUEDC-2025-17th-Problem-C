"""摄像头采集、A4 透视校正及距离拟合函数。"""

import time

import cv2
import numpy as np

from config import settings

cap = None

def InitCamera():
    """按原竞赛参数初始化摄像头 0（1920x1080、5 FPS）。"""
    global cap

    cap = cv2.VideoCapture(settings.CAMERA_INDEX)
    if not cap.isOpened():
        print("Error: Could not open camera.")
        return None
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, settings.CAMERA_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, settings.CAMERA_HEIGHT)
    cap.set(cv2.CAP_PROP_FPS, settings.CAMERA_FPS)
    return cap


def get_frame(debug=False):
    """丢弃缓存帧后返回摄像头的最新画面。"""
    global cap
    if cap is None:
        cap = InitCamera()  # 自动初始化
        if cap is None:
            return None
    for _ in range(5):
        cap.read()
    # 关键：丢弃旧帧确保获取最新帧
    cap.grab()  # 更高效的丢弃帧方法
    
    _, frame = cap.retrieve()  # 获取最新帧
    while frame is None:
        print("Error: Frame is None, retrying...")
        time.sleep(0.3)
        _, frame = cap.retrieve()
    if debug:
        # cv2.imshow("Camera Frame", frame)
        # cv2.waitKey(1)  # 等待1毫秒以显示图像
        cv2.imwrite(str(settings.runtime_output_path("frame_2m.jpg")), frame)
    return frame


def get_pixelLengthRatio(frame, roi, debug=False, transRatio=1):
    """
    获取像素与实际尺寸的比例，以及转换后的图像帧
    
    参数:
        frame: 输入图像帧 (BGR格式)
        roi: ROI区域 (x, y, width, height)
        transRatio: A4纸放大比例，默认为1，设置为2则表示放大到A4纸的两倍大小
        
    返回:
        avg_ratio：像素与实际尺寸的比例
        warped: 转换后的图像帧
    """
    # 转换为灰度图
    if frame is None:
        print("Error: Frame is None.")
        return None, None
    if debug:
        print("Start processing frame for pixel length ratio.")
    frame_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    x, y, w, h = roi
    if debug:
        print(f"Processing ROI: x={x}, y={y}, w={w}, h={h}")
    # 定义ROI区域 (x, y, width, height)

    # 提取ROI区域
    frame_gray_roi = frame_gray[y:y + h, x:x + w]
    if debug:
        cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
        cv2.imshow("frame", frame)
        cv2.imshow("ROI Frame", frame_gray_roi)
        cv2.waitKey(1)
    frame_roi = frame[y:y + h, x:x + w]
    # 在原图上绘制ROI区域


    # 二值化处理
    _, threshold_roi = cv2.threshold(frame_gray_roi, 40, 255,
                                     cv2.THRESH_BINARY_INV)

    # 形态学开操作
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
    image_open = cv2.morphologyEx(threshold_roi, cv2.MORPH_OPEN, kernel)

    # 查找轮廓
    contours, _ = cv2.findContours(image_open, cv2.RETR_EXTERNAL,
                                   cv2.CHAIN_APPROX_NONE)
    if debug:
        print(f"Contours found: {len(contours)}")
    max_size = 0
    max_index = -1
    # 寻找最大轮廓
    for idx, contour in enumerate(contours):
        if len(contour) > max_size:
            max_size = len(contour)
            max_index = idx

    if max_size > 0:
        # 获取最小外接矩形
        rect = cv2.minAreaRect(contours[max_index])
        _, (rect_w, rect_h), _ = rect
        if rect_w > rect_h:
            rect_w, rect_h = rect_h, rect_w

        width_ratio = settings.A4_WIDTH_MM / rect_w
        height_ratio = settings.A4_HEIGHT_MM / rect_h
        avg_ratio = (width_ratio + height_ratio) / 2.0
        box = cv2.boxPoints(rect)
        box = np.array(box, dtype=np.float32)
        
        # 对顶点进行排序: [左上, 右上, 右下, 左下]
        # 1. 按y坐标排序
        sorted_y = box[np.argsort(box[:, 1])]
        
        # 2. 获取上边两个点（y值较小的两个点）
        top_points = sorted_y[:2]
        # 按x坐标排序: [左, 右]
        top_points = top_points[np.argsort(top_points[:, 0])]
        top_left, top_right = top_points
        
        # 3. 获取下边两个点（y值较大的两个点）
        bottom_points = sorted_y[2:]
        # 按x坐标排序: [左, 右]
        bottom_points = bottom_points[np.argsort(bottom_points[:, 0])]
        bottom_left, bottom_right = bottom_points
        
        # 4. 组合成有序顶点
        src_points = np.array([top_left, top_right, bottom_right, bottom_left], dtype=np.float32)

        # 输出画布以毫米数乘透视倍率作为像素尺寸，保持原算法换算关系。
        width = int(settings.A4_WIDTH_MM * transRatio)
        height = int(settings.A4_HEIGHT_MM * transRatio)
        dst_pts = np.array([[0, 0], [width - 1, 0],
                            [width - 1, height - 1], [0, height - 1]],
                            dtype=np.float32)
        M = cv2.getPerspectiveTransform(src_points, dst_pts)
        warped = cv2.warpPerspective(frame_roi, M, (width, height))                    

        if debug:
            cv2.imshow("warped", warped)
            cv2.waitKey(1)
        # 绘制最小外接矩形
            box = cv2.boxPoints(rect)
            box = np.int0(box)
            cv2.drawContours(frame, [box], 0, (0, 255, 0), 2)
            cv2.imshow("Detected Rectangle", frame)
            cv2.waitKey(1)
        return avg_ratio, warped
    else:
        print("未找到有效轮廓")
        return None, None


def get_croppedFrame(frame, transRatio=1):
    """
    获取裁剪外边框后的图像
    
    参数:
        frame: 输入图像帧 (BGR格式)
        transRatio: A4纸放大比例，默认为1，设置为2则表示放大到A4纸的两倍大小
        
    返回:
        裁剪后的图像帧
    """
    crop_x, crop_y, crop_w, crop_h = settings.A4_INNER_CROP_MM
    roi = (
        int(crop_x * transRatio),
        int(crop_y * transRatio),
        int(crop_w * transRatio),
        int(crop_h * transRatio),
    )
    x, y, w, h = roi
    frame_roi=frame[y:y + h, x:x + w]
    # 计算裁剪区域的四个顶点
    return frame_roi

def getDistance(ratio):
    """使用原装置经验二次拟合将尺度比例换算为距离（厘米）。"""

    if ratio is None:
        return None
    constant, linear, quadratic = settings.DISTANCE_COEFFICIENTS
    distance = constant + linear * ratio + quadratic * ratio * ratio
    return distance + settings.DISTANCE_OFFSET
