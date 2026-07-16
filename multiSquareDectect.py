import cv2
import numpy as np
import sys
import os
import numpy as np
import matplotlib.pyplot as plt
from matplotlib import font_manager
import matplotlib as mpl
import math


def detect_squares(frame,roi,debug=False, radio=1):
    """
    检测图像中的正方形并获取其长度（以像素为单位）
    
    参数:
        image_path: 输入图像路径
        debug: 是否启用调试模式（显示中间结果）
        radio: 将原始图像映射为radio*A4纸的比例因子，不影响最终结果
        
    返回:
        SideLengthList: 检测到的正方形边长列表（以像素为单位）
        warped: 透视变换后的A4纸图像（用于调试）
    """
    # 读取图像
    if frame is None:
        print(f"无法读取图像:")
        return None, None
    #cv2.imwrite("test.jpg",frame)
    # 转换为灰度图
    frame_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    # 定义ROI区域 (x, y, width, height) - 可根据需要调整
    if roi is not None:
        x, y, w, h = roi
        frame_gray_roi = frame_gray[y:y + h, x:x + w]
        frame_roi = frame[y:y + h, x:x + w]
    else:
        frame_gray_roi=frame_gray
        frame_roi=frame

    if debug:
        cv2.imshow("ROI", frame_roi)

    # 二值化处理
    _, threshold_roi = cv2.threshold(frame_gray_roi, 40, 255,
                                     cv2.THRESH_BINARY_INV)

    # 形态学操作
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
    closed = cv2.morphologyEx(threshold_roi, cv2.MORPH_CLOSE, kernel)
    image_open = cv2.morphologyEx(closed, cv2.MORPH_OPEN, kernel)

    # 查找轮廓
    contours, _ = cv2.findContours(image_open, cv2.RETR_EXTERNAL,
                                   cv2.CHAIN_APPROX_NONE)
    if debug:
        print(f"检测到轮廓数量: {len(contours)}")

    # 寻找最大轮廓（A4纸外边缘）
    max_size = 0
    max_index = -1

    for idx, contour in enumerate(contours):
        if len(contour) > max_size:
            max_size = len(contour)
            max_index = idx

    if max_index == -1:
        if debug:
            print("未找到有效轮廓")
        return None, None

    # 获取A4纸轮廓并进行多边形近似
    contour = contours[max_index]
    epsilon = 0.02 * cv2.arcLength(contour, True)
    approx = cv2.approxPolyDP(contour, epsilon, True)

    if len(approx) != 4:
        if debug:
            print("未能找到四边形轮廓")
        return None, None

    # ========== 透视变换 ==========
    # 对四个点进行排序: [左上, 右上, 右下, 左下]
    points = approx.reshape(4, 2)
    rect = np.zeros((4, 2), dtype="float32")

    # 计算中心点
    center = np.mean(points, axis=0)

    # 区分左上、右上、右下、左下
    diff = points - center
    angles = np.arctan2(diff[:, 1], diff[:, 0])
    sorted_indices = np.argsort(angles)

    # 确保顺时针顺序
    rect[0] = points[sorted_indices[0]]  # 左上
    rect[1] = points[sorted_indices[1]]  # 右上
    rect[2] = points[sorted_indices[2]]  # 右下
    rect[3] = points[sorted_indices[3]]  # 左下

    # 定义目标点
    width, height = 210 * radio, 297 * radio  # A4纸尺寸 (mm)
    dst = np.array(
        [[0, 0], [width - 1, 0], [width - 1, height - 1], [0, height - 1]],
        dtype=np.float32)

    # 计算透视变换矩阵并应用
    M = cv2.getPerspectiveTransform(rect, dst)
    warped = cv2.warpPerspective(frame_roi, M, (width, height))

    # ========== 检测内部正方形 ==========
    # 转换为灰度图
    warped_gray = cv2.cvtColor(warped, cv2.COLOR_BGR2GRAY)

    # 二值化处理（注意反转，使正方形为前景）
    _, thresh = cv2.threshold(warped_gray, 50, 255, cv2.THRESH_BINARY_INV)

    # 形态学操作增强正方形特征
    kernel_sq = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    morph = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel_sq)

    # 查找轮廓（注意使用RETR_LIST获取所有轮廓）
    square_contours, _ = cv2.findContours(morph, cv2.RETR_LIST,
                                          cv2.CHAIN_APPROX_SIMPLE)
    SideLengthList = []
    # 筛选正方形轮廓
    for cnt in square_contours:
        # 计算轮廓面积，过滤小噪点

        area = cv2.contourArea(cnt)
        if area < 3000 * radio * radio or area > 40000 * radio * radio:  # 根据实际情况调整阈值
            continue

        # 多边形近似
        peri = cv2.arcLength(cnt, True)
        approx = cv2.approxPolyDP(cnt, 0.01 * peri, True)

        # 检测四边形
        if len(approx) == 4:
            # 计算最小外接矩形
            rect = cv2.minAreaRect(cnt)
            (_, _), (width, height), _ = rect

            # 计算长宽比，过滤非正方形
            aspect_ratio = min(width, height) / max(width, height)
            if aspect_ratio < 0.80:  # 长宽比阈值（1.0为完美正方形）
                continue

            # 计算边长（取平均值）
            side_length = (width + height) / 2
            SideLengthList.append(side_length / radio)
            if debug:
                print("直接找到", side_length)
                for point in approx:
                    cv2.circle(warped, tuple(point[0]), 6, (255, 0, 0), -1)
        else:
            pointList = approx.copy()
            allCount = len(pointList)
            if debug:
                print(f"多线中发现 {allCount} 个点")
            for index in range(allCount):
                if debug:
                    print(f"正确点 {index + 1}: {pointList[index][0]}")
                    cv2.circle(warped, tuple(pointList[index][0]), 6,
                               (255, 0, 0), -1)
                n1 = (index - 1 + allCount) % allCount
                n2 = index
                n3 = (index + 1 + allCount) % allCount
                n4 = (index + 2 + allCount) % allCount
                angle1 = calculate_angle(pointList[n1], pointList[n2],
                                         pointList[n3])
                angle2 = calculate_angle(pointList[n2], pointList[n3],
                                         pointList[n4])
                if debug:
                    print(f"角度1: {angle1}, 角度2: {angle2}")
                if abs(angle1) > 80 and abs(angle1) < 100 and abs(
                        angle2) > 80 and abs(
                            angle2) < 100 and angle1 * angle2 > 0:
                    midpoint = getMidpoint(pointList[n1], pointList[n2],
                                           pointList[n3], pointList[n4])
                    if debug:
                        print(f"错误点 {index + 1}: {tuple(midpoint)}")
                    cv2.circle(warped, tuple(midpoint), 6, (0, 0, 255), -1)
                    insideApprox = cv2.pointPolygonTest(
                        pointList, tuple(midpoint), True)
                    if debug:
                        print(f"中点 {midpoint} 在轮廓内: {insideApprox}")
                    if insideApprox >= 0:
                        sideLength = calculate_distance(
                            pointList[n2], pointList[n3])
                        if debug:
                            print("多线中发现边长", sideLength)
                        if not isLengthInList(sideLength/radio, SideLengthList,radio):
                            SideLengthList.append(sideLength / radio)

    # 显示结果（调试用）
    #debug_img = warped.copy()
    if debug:
        cv2.drawContours(warped, square_contours, -1, (0, 255, 0), 2)
    #cv2.imshow("Detected Squares", debug_img)
    # 存储正方形边长
    return SideLengthList, warped


def getMidpoint(p1, p2, p3, p4):
    """
    计算四个点的中点
    参数：
        p1, p2, p3, p4: 四个点的坐标，格式为 [x, y]
    返回：
        中点坐标 [x, y]
    """
    p1 = p1[0]
    p2 = p2[0]
    p3 = p3[0]
    p4 = p4[0]
    mid_x = (p1[0] + p2[0] + p3[0] + p4[0]) / 4
    mid_y = (p1[1] + p2[1] + p3[1] + p4[1]) / 4
    return [int(mid_x), int(mid_y)]


def isLengthInList(sideLength,SideLengthList,radio):
    """
    检查边长是否在列表中
    参数：
        sideLength: 要检查的边长
        SideLengthList: 边长列表
    返回：
        如果边长在列表中，返回True；否则返回False
    """
    for i in range(len(SideLengthList)):
        if abs(SideLengthList[i] - sideLength) < 0.5:  # 允许5像素的误差
            return True
    #for length in SideLengthList:
    #    if abs(length - sideLength) < 1*radio:  # 允许5像素的误差
    #        return True
    return False

def calculate_distance(point1, point2):
    """
    计算两点之间的欧氏距离
    参数：
        point1, point2: 两个点的坐标，格式为 [x, y]
    返回：
        两点之间的距离
    """
    return np.linalg.norm(np.array(point1) - np.array(point2))


def calculate_angle(a, b, c):
    """
    计算线段BA与BC之间的夹角（单位：度）
    参数：
        a, b, c: 三个点的坐标，格式为 [x, y]
    返回：
        线段BA与BC之间的夹角（0到180度）
    """
    # 计算向量BA和BC
    a = a[0]
    b = b[0]
    c = c[0]
    # 计算向量BA和BC
    ba = [a[0] - b[0], a[1] - b[1]]  # 向量 BA = A - B
    bc = [c[0] - b[0], c[1] - b[1]]  # 向量 BC = C - B

    # 计算叉积（z分量）和点积
    cross_product = ba[0] * bc[1] - ba[1] * bc[0]  # BA x BC 的z分量
    dot_product = ba[0] * bc[0] + ba[1] * bc[1]    # BA · BC

    # 处理零向量情况
    if math.isclose(cross_product, 0) and math.isclose(dot_product, 0):
        return 0

    # 计算有向角度（弧度），范围[-π, π]
    angle_rad = math.atan2(cross_product, dot_product)

    # 转换为角度并返回
    return math.degrees(angle_rad)



def set_chinese_font():
    """设置中文字体支持"""
    # 尝试使用系统支持中文的字体
    font_list = [
        'Microsoft YaHei', 'SimHei', 'KaiTi', 'STSong', 'SimSun',
        'WenQuanYi Zen Hei', 'Arial Unicode MS', 'sans-serif'
    ]

    # 查找系统中存在的第一个支持中文的字体
    for font in font_list:
        if any(f.name == font for f in font_manager.fontManager.ttflist):
            plt.rcParams['font.sans-serif'] = [font]
            plt.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题
            print(f"已设置字体为: {font}")
            return True

    # 如果找不到合适的字体，尝试使用默认字体
    print("警告: 未找到合适的中文字体，尝试使用默认字体")
    plt.rcParams['font.sans-serif'] = ['sans-serif']
    plt.rcParams['axes.unicode_minus'] = False
    return False

# 使用示例
if __name__ == "__main__":
    # 参数说明：
    os.chdir(sys.path[0])
    isDebug = False
    if isDebug:
        set_chinese_font()
    # image_path: 输入图像路径
    # output_prefix: 输出文件前缀（默认"cropped"）
    #detect_squares("120cm_m.jpg")
    SideLengthList, warped = detect_squares("150cm_m.jpg", debug=isDebug, radio=1)
    print(f"检测到的正方形边长列表: {SideLengthList}")
    if isDebug:
        cv2.imshow("Detected Squares", warped)
        cv2.waitKey(0)
        cv2.destroyAllWindows()
