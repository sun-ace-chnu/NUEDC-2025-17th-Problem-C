import cv2
import numpy as np
import math

def detect_circles(frame, debug=False):
    """检测图像中的黑色圆形并绘制结果
    
    参数:
        frame: 输入图像 (BGR格式)
        
    返回:
        frame: 绘制了检测结果的图像
        circle_info: 检测到的圆形信息列表 [(center_x, center_y, radius)]
        diameters: 检测到的圆形直径列表 [直径1, 直径2, ...] (单位:像素)
    """
    # ================ 参数配置 ================
    BLACK_LOWER = np.array([0, 0, 0])  # 黑色HSV下限
    BLACK_UPPER = np.array([180, 255, 65])  # 黑色HSV上限
    MIN_AREA = 1000  # 最小识别面积
    SOLIDITY_THRESH = 0.90  # 实心度阈值
    CIRCLE_CIRCULARITY_THRESH = 0.8  # 圆形圆度阈值
    MIN_RADIUS = 10  # 最小半径
    MAX_RADIUS = 1000  # 最大半径
    X_MIN, X_MAX = 800, 1300  # X坐标范围
    Y_MIN, Y_MAX = 300, 700  # Y坐标范围

    # 显示设置
    CIRCLE_COLOR = (255, 0, 0)  # 圆形 - 蓝色
    CENTER_COLOR = (0, 255, 0)  # 中心点 - 绿色
    TEXT_COLOR = (255, 255, 255)  # 文字颜色 - 白色

    # 存储结果
    circle_info = []
    diameters = []  # 新增：存储直径的列表

    # ================ 检测逻辑 ================
    # 转换为HSV颜色空间
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    # 创建黑色掩膜
    mask = cv2.inRange(hsv, BLACK_LOWER, BLACK_UPPER)

    # 形态学操作
    kernel = np.ones((1, 1), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)  # 填充内部空洞
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)  # 去除外部噪点

    # 高斯模糊减少噪声
    mask = cv2.GaussianBlur(mask, (1, 1), 0)

    # 查找所有层级的轮廓
    contours, _ = cv2.findContours(mask, cv2.RETR_TREE,
                                   cv2.CHAIN_APPROX_SIMPLE)

    # 遍历所有轮廓
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < MIN_AREA:
            continue

        # 实心度检测
        hull = cv2.convexHull(cnt)
        hull_area = cv2.contourArea(hull)
        if hull_area == 0:
            continue

        solidity = float(area) / hull_area
        if solidity < SOLIDITY_THRESH:
            continue

        # 计算轮廓中心
        M = cv2.moments(cnt)
        if M["m00"] == 0:
            continue
        cx = int(M["m10"] / M["m00"])
        cy = int(M["m01"] / M["m00"])

        # 检查坐标范围
        if not (X_MIN <= cx <= X_MAX and Y_MIN <= cy <= Y_MAX):
            continue

        # 圆形度检测
        perimeter = cv2.arcLength(cnt, True)
        circularity = (4 * np.pi *
                       area) / (perimeter**2) if perimeter > 0 else 0

        # 外接圆检查
        (x, y), radius = cv2.minEnclosingCircle(cnt)
        radius = int(radius)

        # 计算轮廓点到中心的距离标准差
        distances = [
            np.linalg.norm(point[0] - np.array([cx, cy])) for point in cnt
        ]
        std_dev = np.std(distances) if distances else 0

        # 圆形度阈值和半径检查
        if (circularity > CIRCLE_CIRCULARITY_THRESH
                and MIN_RADIUS < radius < MAX_RADIUS
                and std_dev < radius * 0.25):
            circle_info.append((cx, cy, radius))
            diameters.append(radius * 2)  # 新增：计算并存储直径

    # ================ 绘制结果 ================
    if debug:
        for cx, cy, radius in circle_info:
            # 绘制圆形轮廓
            cv2.circle(frame, (cx, cy), radius, CIRCLE_COLOR, 2)

            # 绘制圆心
            cv2.drawMarker(frame, (cx, cy), CENTER_COLOR, cv2.MARKER_CROSS, 20,
                           2)

            # 显示半径和坐标信息
            cv2.putText(frame, f"R: {radius}px",
                        (cx - radius, cy - radius - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, TEXT_COLOR, 1)
            cv2.putText(frame, f"({cx},{cy})", (cx - radius, cy - radius - 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, TEXT_COLOR, 1)
            cv2.imshow("Detected Circles", frame)
            cv2.waitKey(0)
            cv2.destroyAllWindows()
    return circle_info, diameters  # 修改：返回三个值


def detect_triangles(frame, debug=False):
    """检测图像中的黑色三角形并绘制结果"""


    # 存储检测到的三角形
    detected_triangles = [
    ]  # 存储三角形的顶点和中心 [(vertices, centroid, area, equilateral_ratio)]

    # 复制图像用于绘制
    result_frame = frame.copy()

    # 转换为HSV颜色空间
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    # 创建黑色掩膜
    mask = cv2.inRange(hsv, black_lower, black_upper)

    # 形态学操作
    kernel = np.ones((3, 3), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)  # 填充内部空洞
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)  # 去除外部噪点

    # 高斯模糊减少噪声
    mask = cv2.GaussianBlur(mask, (3, 3), 0)

    # 查找所有层级的轮廓
    contours, _ = cv2.findContours(mask, cv2.RETR_TREE,
                                   cv2.CHAIN_APPROX_SIMPLE)

    # 遍历所有轮廓
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < min_area:
            continue

        # 实心度检测
        hull = cv2.convexHull(cnt)
        hull_area = cv2.contourArea(hull)
        if hull_area == 0:
            continue

        solidity = float(area) / hull_area
        if solidity < solidity_thresh:
            continue

        # 多边形近似
        perimeter = cv2.arcLength(cnt, True)
        approx = cv2.approxPolyDP(cnt, 0.03 * perimeter, True)

        # 检查是否为三角形
        if len(approx) != 3:
            continue

        # 计算三角形中心
        M = cv2.moments(cnt)
        if M["m00"] == 0:
            continue

        cx = int(M["m10"] / M["m00"])
        cy = int(M["m01"] / M["m00"])

        # 检查是否在坐标范围内
        if not (x_min <= cx <= x_max and y_min <= cy <= y_max):
            continue

        # 获取三角形顶点
        vertices = []
        for point in approx:
            vertices.append(tuple(point[0]))

        # 计算边长
        side1 = np.linalg.norm(np.array(vertices[0]) - np.array(vertices[1]))
        side2 = np.linalg.norm(np.array(vertices[1]) - np.array(vertices[2]))
        side3 = np.linalg.norm(np.array(vertices[2]) - np.array(vertices[0]))

        # 检查边长范围
        if (side1 < min_side_length or side1 > max_side_length
                or side2 < min_side_length or side2 > max_side_length
                or side3 < min_side_length or side3 > max_side_length):
            continue

        # 计算等边相似度 (最长边与最短边的比例)
        max_side = max(side1, side2, side3)
        min_side = min(side1, side2, side3)
        equilateral_ratio = min_side / max_side

        # 检查是否接近等边三角形
        if equilateral_ratio < equilateral_thresh:
            continue

        # 计算角度
        angles = []
        for i in range(3):
            a = np.array(vertices[i])
            b = np.array(vertices[(i + 1) % 3])
            c = np.array(vertices[(i + 2) % 3])

            ba = a - b
            bc = c - b

            cosine_angle = np.dot(
                ba, bc) / (np.linalg.norm(ba) * np.linalg.norm(bc))
            angle = np.degrees(np.arccos(np.clip(cosine_angle, -1,
                                                 1)))  # 添加clip防止数值错误
            angles.append(angle)

        # 检查角度是否接近60度
        min_angle = min(angles)
        max_angle = max(angles)
        if max_angle - min_angle > 30:  # 最大角度差不超过30度
            continue

        # 保存检测到的三角形
        detected_triangles.append(
            (vertices, (cx, cy), area, equilateral_ratio))

    # 在图像上绘制结果
    if debug:
        # 绘制坐标范围框架
        cv2.rectangle(result_frame, (x_min, y_min), (x_max, y_max),
                    FRAME_COLOR, 1)

        # 在框架四个角标注坐标
        font = cv2.FONT_HERSHEY_SIMPLEX
        scale = 0.4
        thickness = 1
        cv2.putText(result_frame, f"({x_min},{y_min})",
                    (x_min + 5, y_min + 15), font, scale, FRAME_COLOR,
                    thickness)
        cv2.putText(result_frame, f"({x_max},{y_min})",
                    (x_max - 60, y_min + 15), font, scale, FRAME_COLOR,
                    thickness)
        cv2.putText(result_frame, f"({x_min},{y_max})", (x_min + 5, y_max - 5),
                    font, scale, FRAME_COLOR, thickness)
        cv2.putText(result_frame, f"({x_max},{y_max})",
                    (x_max - 60, y_max - 5), font, scale, FRAME_COLOR,
                    thickness)
        cv2.imshow("Detected triangles", frame)
        cv2.waitKey(0)
        cv2.destroyAllWindows()
        # 绘制检测到的三角形
        for vertices, centroid, area, equilateral_ratio in detected_triangles:
            # 绘制三角形
            pts = np.array(vertices, np.int32)
            pts = pts.reshape((-1, 1, 2))
            cv2.polylines(result_frame, [pts],
                        isClosed=True,
                        color=TRIANGLE_COLOR,
                        thickness=1)

            # 绘制顶点
            for vertex in vertices:
                cv2.circle(result_frame, vertex, 5, VERTEX_COLOR, -1)

            # 绘制中心点
            cv2.circle(result_frame, centroid, 4, (0, 255, 255), -1)

            # 显示坐标信息
            cv2.putText(result_frame,
                        f"Triangle ({centroid[0]},{centroid[1]})",
                        (centroid[0] - 50, centroid[1] - 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, TEXT_COLOR, 1)

            # 显示等边相似度
            cv2.putText(result_frame, f"Equilateral: {equilateral_ratio:.2f}",
                        (centroid[0] - 50, centroid[1] + 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, TEXT_COLOR, 1)

            # 显示面积
            cv2.putText(result_frame, f"Area: {area:.0f} px",
                        (centroid[0] - 50, centroid[1] + 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, TEXT_COLOR, 1)

        # 在画面底部绘制参数信息
            info_y = result_frame.shape[0] - 10
            cv2.rectangle(result_frame, (0, info_y - 80),
                        (result_frame.shape[1], info_y + 10), INFO_BG_COLOR,
                        -1)

            param_text = [
                f"Resolution: {result_frame.shape[1]}×{result_frame.shape[0]}",
                f"HSV: {black_lower}-{black_upper}",
                f"Min Area: >{min_area}px",
                f"Equilateral Threshold: >{equilateral_thresh}",
                f"Solidity: >{solidity_thresh}",
                f"Side Length: {min_side_length}-{max_side_length}px",
                f"X: {x_min}-{x_max}  Y: {y_min}-{y_max}"
            ]

            for i, text in enumerate(param_text):
                cv2.putText(result_frame, text, (10, info_y - 70 + i * 15),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.4, TEXT_COLOR, 1)

    return detected_triangles

def detect_squares(frame, debug=False):
    """检测图像中的黑色正方形并绘制结果
    
    参数:
        frame: 输入图像 (BGR格式)
        
    返回:
        frame: 绘制了检测结果的图像
        square_rectangles: 检测到的正方形信息列表 [(box, side_length)]
        square_lengths: 检测到的正方形边长列表 [side_length, ...]
    """
    frame_gray_roi = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    # 二值化处理
    _, threshold_roi = cv2.threshold(frame_gray_roi, 40, 255,
                                        cv2.THRESH_BINARY_INV)

    # 形态学开操作
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
    image_open = cv2.morphologyEx(threshold_roi, cv2.MORPH_OPEN, kernel)

    # 查找轮廓
    contours, _ = cv2.findContours(image_open, cv2.RETR_EXTERNAL,
                                    cv2.CHAIN_APPROX_NONE)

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
        center, size, angle = rect
        width, height = size

        # 确保高度大于宽度
        if width > height:
            width, height = height, width

        # 计算A4纸比例 (297mm x 210mm)
        length_ratio = 297.0 / height
        width_ratio = 210.0 / width
        avg_ratio = (length_ratio + width_ratio) / 2.0

        print(f"{avg_ratio:.2f},", end="")
        radioList.append(avg_ratio)
        # 在ROI区域绘制最大轮廓
        cv2.drawContours(frame_roi, contours, max_index, (0, 0, 255), 2)

    
    if debug:
        for box, side_length in square_rectangles:
            # 绘制黄色边框
            cv2.drawContours(frame, [box], 0, SQUARE_RECT_COLOR, 2)
            
            # 计算中心点
            center_x = int(np.mean(box[:, 0]))
            center_y = int(np.mean(box[:, 1]))
            
            # 绘制中心标记
            cv2.drawMarker(frame, (center_x, center_y), (0, 255, 0), cv2.MARKER_CROSS, 20, 2)
            
            # 显示边长和坐标信息
            cv2.putText(frame, f"Side: {side_length}px", 
                    (box[0][0], box[0][1] - 10), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, TEXT_COLOR, 1)
            cv2.putText(frame, f"({center_x},{center_y})", 
                    (box[0][0], box[0][1] - 30), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, TEXT_COLOR, 1)
    
    # 提取所有检测到的正方形边长
    square_lengths = [side_length for (box, side_length) in square_rectangles]
    
    return square_rectangles, square_lengths

