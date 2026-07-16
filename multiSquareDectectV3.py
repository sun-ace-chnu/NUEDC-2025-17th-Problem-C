import cv2
import numpy as np
import sys
import os
import numpy as np
import matplotlib.pyplot as plt
from matplotlib import font_manager
import matplotlib as mpl
import math


def detect_squaresV3(frame,roi, debug=False, radio=1):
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
        print(f"无法读取图像: {image_path}")
        return None, None

    # 转换为灰度图
    frame_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    # 定义ROI区域 (x, y, width, height) - 可根据需要调整
    x, y, w, h = roi

    # 提取ROI区域
    frame_gray_roi = frame_gray[y:y + h, x:x + w]
    frame_roi = frame[y:y + h, x:x + w]
    if debug:
        cv2.imshow("ROI", frame_roi)

    # 二值化处理
    _, threshold_roi = cv2.threshold(frame_gray_roi, 40, 255,
                                     cv2.THRESH_BINARY_INV)

    # 形态学操作
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (7, 7))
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
                print(f"检测到正方形正确顶点: {point[0]}")
        else:
            pointList = approx.copy()
            is_convex = cv2.isContourConvex(pointList)  #判断一个图形是不是凸多边形，后面检测用
            allCount = len(pointList)
            contour_edges = []  #这个是轮廓多边形的所有边
            edgesPairs = []
            for i in range(allCount):
                contour_edges.append(
                    (pointList[i][0], pointList[(i + 1) % allCount][0]))
            if debug:
                print(f"多线中发现 {allCount} 个点")
            for index1 in range(allCount):
                for index2 in range(index1 + 1, allCount):
                    isParallel = checkParallel(contour_edges[index1],
                                               contour_edges[index2])
                    if not isParallel:
                        if debug:
                            print(f"线段 {index1 + 1} 和 {index2 + 1} 不平行，跳过")
                        continue
                    distance = calculate_line_distance(contour_edges[index1],
                                                       contour_edges[index2])
                    if distance < 50 * radio:
                        continue  # 跳过过近的线段
                    edgesPairs.append((contour_edges[index1],
                                       contour_edges[index2], distance))
                    if debug:
                        print(
                            f"找到 {(contour_edges[index1], contour_edges[index2], distance)} 平行线段"
                        )
            if debug:
                lineindex = 1
                cv2.line(warped, tuple(edgesPairs[lineindex][0][0]),
                         tuple(edgesPairs[lineindex][0][1]), (0, 255, 0), 2)
                cv2.line(warped, tuple(edgesPairs[lineindex][1][0]),
                         tuple(edgesPairs[lineindex][1][1]), (0, 255, 0), 2)
                print(f"绘制线段距离为 {edgesPairs[lineindex][2]}")
            sorted_edgesPairs = sorted(edgesPairs, key=lambda x: x[2])
            if debug:
                print(f"找到 {len(sorted_edgesPairs)} 对平行线段")
                for pair in sorted_edgesPairs:
                    print(f"平行线段: {pair[0]} 和 {pair[1]}, 距离: {pair[2]}")
            textindex = 0
            for i in range(len(sorted_edgesPairs) - 1):
                for j in range(i + 1, len(sorted_edgesPairs)):
                    if sorted_edgesPairs[j][2] - sorted_edgesPairs[i][
                            2] > 4 * radio:
                        continue
                    isParallel = checkParallel(sorted_edgesPairs[i][0],
                                               sorted_edgesPairs[j][0])
                    if isParallel:
                        continue
                    if debug:
                        print(
                            f"检查线段的交点{(sorted_edgesPairs[i][0], sorted_edgesPairs[i][1],sorted_edgesPairs[j][0], sorted_edgesPairs[j][1])}"
                        )
                    fourPoints = calculate_square_vertices(
                        (sorted_edgesPairs[i][0], sorted_edgesPairs[i][1],
                         sorted_edgesPairs[j][0], sorted_edgesPairs[j][1]))
                    checkPointInApprox = True
                    if debug:
                        print("4个点：", fourPoints)
                    for point in fourPoints:
                        if debug:
                            cv2.circle(warped,
                                       tuple((int(point[0]), int(point[1]))),
                                       6, (0, 255, 0), -1)
                        textindex += 1
                        cv2.putText(warped, str(textindex),
                                    (int(point[0]), int(point[1]) - 10),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.7,
                                    (255, 255, 0), 2)
                        if cv2.pointPolygonTest(pointList, tuple(point),
                                                False) < 0:
                            checkPointInApprox = False
                            break

                    if not checkPointInApprox:
                        if debug:
                            print("计算出的四个点不在轮廓内，跳过")
                        continue
                    if debug:
                        print(f"计算出的四个点: {fourPoints}")
                    if not is_convex:  #不是凸多边形还需要检查中点在不在轮廓中
                        midpoint = getMidpoint(fourPoints[0], fourPoints[1],
                                               fourPoints[2], fourPoints[3])
                        if debug:
                            print(f"计算出的中点: {midpoint}")
                        cv2.circle(warped, tuple(midpoint), 6, (0, 0, 255), -1)
                        insideApprox = cv2.pointPolygonTest(
                            pointList, tuple(midpoint), True)
                        if insideApprox < 0:
                            if debug:
                                print(f"中点 {midpoint} 在轮廓外，跳过")
                            continue
                    averlength = (sorted_edgesPairs[i][2] +sorted_edgesPairs[j][2])/2
                    if isLengthInList(averlength, SideLengthList, radio):
                        if debug:
                            print("边长已存在，跳过")
                        continue
                    else:
                        SideLengthList.append(averlength / radio)
                        if debug:
                            print("找到边长", averlength / radio)
    return SideLengthList, warped


def line_from_segment(segment):
    """
    根据线段计算直线方程 Ax + By + C = 0
    :param segment: 线段元组 ((x1, y1), (x2, y2))
    :return: 直线系数 (A, B, C)
    """
    (x1, y1), (x2, y2) = segment

    # 计算方向向量
    dx = x2 - x1
    dy = y2 - y1

    # 计算法向量（垂直方向）
    A = -dy
    B = dx

    # 计算C值
    C = -A * x1 - B * y1

    # 归一化
    norm = np.sqrt(A**2 + B**2)
    if norm > 0:
        A /= norm
        B /= norm
        C /= norm

    return A, B, C

def line_intersection(line1, line2):
    """
    计算两条直线的交点
    :param line1: 第一条直线 (A1, B1, C1)
    :param line2: 第二条直线 (A2, B2, C2)
    :return: 交点坐标 (x, y)
    """
    A1, B1, C1 = line1
    A2, B2, C2 = line2

    # 计算分母
    denominator = A1 * B2 - A2 * B1

    # 检查直线是否平行
    if abs(denominator) < 1e-10:
        return None

    # 计算交点
    x = (B1 * C2 - B2 * C1) / denominator
    y = (A2 * C1 - A1 * C2) / denominator

    return x, y

def calculate_square_vertices(segments):
    """
    根据四个线段计算正方形的四个顶点
    :param segments: 四个线段的列表，前两个为一组平行边，后两个为另一组平行边
    :return: 正方形的四个顶点 [V1, V2, V3, V4]
    """
    if len(segments) != 4:
        raise ValueError("必须提供四个线段")
    print("送进来的参数为：", segments)
    # 获取直线方程
    lines = [line_from_segment(seg) for seg in segments]
    print("计算出的直线方程为：", lines)
    # 计算交点
    V1 = line_intersection(lines[0], lines[2])  # 第一组第一条 & 第二组第一条
    V2 = line_intersection(lines[0], lines[3])  # 第一组第一条 & 第二组第二条
    V3 = line_intersection(lines[1], lines[3])  # 第一组第二条 & 第二组第二条
    V4 = line_intersection(lines[1], lines[2])  # 第一组第二条 & 第二组第一条

    return [V1, V2, V3, V4]


def calculate_line_distance(seg1, seg2, tol=1e-5):
    """
    计算两条平行线段之间的距离（高效简化版）
    :param seg1: 第一条线段，格式为((x1,y1), (x2,y2))
    :param seg2: 第二条线段，格式为((x3,y3), (x4,y4))
    :param tol: 容差阈值，用于浮点数比较
    :return: 两条线段之间的最小距离
    """
    # 解包线段端点坐标
    (x1, y1), (x2, y2) = seg1
    (x3, y3), (x4, y4) = seg2

    # 计算第一条线段的中点
    mid_x = (x1 + x2) / 2.0
    mid_y = (y1 + y2) / 2.0
    mid_point = (mid_x, mid_y)

    # 计算点到线段的距离
    return point_to_line_distance(mid_point, seg2, tol)


def point_to_line_distance(point, line, tol=1e-5):
    """
    计算点到线段的距离
    :param point: 点坐标 (px, py)
    :param line: 线段 ((x1,y1), (x2,y2))
    :param tol: 容差阈值
    :return: 点到线段的最短距离
    """
    px, py = point
    (x1, y1), (x2, y2) = line

    # 计算线段向量
    dx = x2 - x1
    dy = y2 - y1
    line_length_sq = dx*dx + dy*dy

    # 处理退化线段（长度接近零）
    if line_length_sq < tol:
        return math.sqrt((px - x1)**2 + (py - y1)**2)

    # 计算投影比例 t
    # 向量点积: (P - A) · (B - A)
    t = ((px - x1) * dx + (py - y1) * dy) / line_length_sq

    # 限制 t 在 [0, 1] 范围内
    t = max(0.0, min(1.0, t))

    # 计算投影点坐标
    projection_x = x1 + t * dx
    projection_y = y1 + t * dy

    # 计算点到投影点的距离
    return math.sqrt((px - projection_x)**2 + (py - projection_y)**2)


def checkParallel(seg1, seg2, angle_tolerance_deg=15.0, min_length=1):
    """
    判断两条线段是否平行（考虑视觉误差）
    :param seg1: 第一条线段，格式为((x1,y1), (x2,y2))
    :param seg2: 第二条线段，格式为((x3,y3), (x4,y4))
    :param angle_tolerance_deg: 角度容差（度），默认1度
    :param min_length: 最小有效线段长度，避免过短线段
    :return: True如果线段在容差范围内平行，否则False
    """
    # 解包线段端点坐标
    (x1, y1), (x2, y2) = seg1
    (x3, y3), (x4, y4) = seg2

    # 计算两条线段的向量
    dx1 = x2 - x1
    dy1 = y2 - y1
    dx2 = x4 - x3
    dy2 = y4 - y3

    # 计算向量长度
    len1 = math.sqrt(dx1*dx1 + dy1*dy1)
    len2 = math.sqrt(dx2*dx2 + dy2*dy2)

    # 检查线段是否过短或退化
    if len1 < min_length or len2 < min_length:
        return False

    # 将向量单位化
    ux1, uy1 = dx1/len1, dy1/len1
    ux2, uy2 = dx2/len2, dy2/len2

    # 计算点积（cosθ）和叉积（sinθ）
    dot_product = ux1*ux2 + uy1*uy2  # cosθ
    cross_product = ux1*uy2 - uy1*ux2  # sinθ

    # 计算角度差的正弦绝对值（|sinθ|）
    angle_sin = abs(cross_product)

    # 计算角度差的余弦（考虑方向）
    # 当点积为负时，表示角度接近180度（反向平行）
    angle_cos = abs(dot_product) if dot_product < 0 else dot_product

    # 计算角度差（弧度）
    angle_rad = math.atan2(angle_sin, angle_cos)

    # 将角度转换为度
    angle_deg = math.degrees(angle_rad)

    # 判断是否在容差范围内
    return angle_deg <= angle_tolerance_deg

def do_segments_intersect(seg1, seg2):
    """
    判断两条线段是否相交
    :param seg1: 第一条线段，格式为((x1,y1), (x2,y2))
    :param seg2: 第二条线段，格式为((x3,y3), (x4,y4))
    :return: True如果线段相交，否则False
    """
    (x1, y1), (x2, y2) = seg1
    #print(seg2)
    p1, p2 = seg2
    x3 = p1[0][0]
    y3 = p1[0][1]
    x4 = p2[0][0]
    y4 = p2[0][1]

    #(x3, y3), (x4, y4) = seg2

    # 计算方向
    def direction(a, b, c):
        return (c[1] - a[1]) * (b[0] - a[0]) - (b[1] - a[1]) * (c[0] - a[0])

    d1 = direction((x3, y3), (x4, y4), (x1, y1))
    d2 = direction((x3, y3), (x4, y4), (x2, y2))
    d3 = direction((x1, y1), (x2, y2), (x3, y3))
    d4 = direction((x1, y1), (x2, y2), (x4, y4))

    # 检查一般相交情况
    if ((d1 > 0 and d2 < 0) or (d1 < 0 and d2 > 0)) and ((d3 > 0 and d4 < 0) or
                                                         (d3 < 0 and d4 > 0)):
        return True

    # 检查共线且重叠的情况
    if d1 == 0 and min(x3, x4) <= x1 <= max(x3, x4) and min(
            y3, y4) <= y1 <= max(y3, y4):
        return True
    if d2 == 0 and min(x3, x4) <= x2 <= max(x3, x4) and min(
            y3, y4) <= y2 <= max(y3, y4):
        return True
    if d3 == 0 and min(x1, x2) <= x3 <= max(x1, x2) and min(
            y1, y2) <= y3 <= max(y1, y2):
        return True
    if d4 == 0 and min(x1, x2) <= x4 <= max(x1, x2) and min(
            y1, y2) <= y4 <= max(y1, y2):
        return True

    return False

def getMidpoint(p1, p2, p3, p4):
    """
    计算四个点的中点
    参数：
        p1, p2, p3, p4: 四个点的坐标，格式为 [x, y]
    返回：
        中点坐标 [x, y]
    """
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
    for length in SideLengthList:
        if abs(length - sideLength) < 1*radio:  # 允许5像素的误差
            return True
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
    isDebug = True
    if isDebug:
        set_chinese_font()
    # image_path: 输入图像路径
    # output_prefix: 输出文件前缀（默认"cropped"）
    #detect_squares("120cm_m.jpg")
    SideLengthList, warped = detect_squaresV3("150cm_m.jpg",
                                              debug=isDebug,
                                              radio=3)
    print(f"检测到的正方形边长列表: {SideLengthList}")
    if isDebug:
        cv2.imshow("Detected Squares", warped)
        cv2.waitKey(0)
        cv2.destroyAllWindows()
