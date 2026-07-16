import cv2
import numpy as np
import sys
import os


# -------------------------------------------------------------------
# 模块说明:
# 本模块包含一系列用于图像处理的函数，核心功能是在一个指定的
# 感兴趣区域（ROI）中稳定地检测A4纸，并通过透视变换将其校正，
# 最终计算出精确的“像素/毫米”比例尺，为后续的物理尺寸测量奠定基础。
# -------------------------------------------------------------------


def order_points(pts):
    """
    对一个包含四个点的列表进行排序，确保顺序始终为：左上、右上、右下、左下。

    这个函数是透视变换前至关重要的一步，因为它保证了源点和目标点之间的正确映射关系。
    它利用了点的几何特性：
    - 左上角的点 (x+y) 值最小。
    - 右下角的点 (x+y) 值最大。
    - 右上角的点 (y-x) 值最小。
    - 左下角的点 (y-x) 值最大。

    Args:
        pts (np.ndarray): 一个形状为 (4, 2) 的Numpy数组，包含四个角点的(x, y)坐标。

    Returns:
        np.ndarray: 一个形状为 (4, 2) 的Numpy数组，其中的点已按[左上, 右上, 右下, 左下]的顺序排好。
    """
    # 初始化一个(4, 2)的零矩阵，用于存放排序后的结果
    rect = np.zeros((4, 2), dtype="float32")

    # --- 基于坐标和(x+y)来寻找左上角和右下角 ---
    s = pts.sum(axis=1)
    rect[0] = pts[np.argmin(s)]  # 左上角的点，其x+y值最小
    rect[2] = pts[np.argmax(s)]  # 右下角的点，其x+y值最大

    # --- 基于坐标差(y-x)来寻找右上角和左下角 ---
    diff = np.diff(pts, axis=1)
    rect[1] = pts[np.argmin(diff)]  # 右上角的点，其y-x值最小
    rect[3] = pts[np.argmax(diff)]  # 左下角的点，其y-x值最大

    # 返回排序好的坐标数组
    return rect


def perspective_transform(image, pts):
    """
    根据给定的四个角点，对图像中的一个四边形区域进行透视变换，生成一个“正视”的矩形图像。

    Args:
        image (np.ndarray): 原始的、包含待变换区域的图像。
        pts (np.ndarray): 定义了四边形区域的四个角点，形状为 (4, 2)。

    Returns:
        np.ndarray: 经过透视变换校正后的、矩形的、“正视”的图像。
    """
    # 首先，确保传入的四个点是按固定顺序排列的
    rect = order_points(pts)
    (tl, tr, br, bl) = rect

    # --- 计算输出图像的尺寸 ---
    # 计算变换后图像的“宽度”，取上下两条边的长度的最大值，以保证信息不丢失
    widthA = np.sqrt(((br[0] - bl[0]) ** 2) + ((br[1] - bl[1]) ** 2))
    widthB = np.sqrt(((tr[0] - tl[0]) ** 2) + ((tr[1] - tl[1]) ** 2))
    maxWidth = max(int(widthA), int(widthB))

    # 计算变换后图像的“高度”，取左右两条边的长度的最大值
    heightA = np.sqrt(((tr[0] - br[0]) ** 2) + ((tr[1] - br[1]) ** 2))
    heightB = np.sqrt(((tl[0] - bl[0]) ** 2) + ((tl[1] - bl[1]) ** 2))
    maxHeight = max(int(heightA), int(heightB))

    # --- 定义变换的目标 ---
    # 创建目标图像的四个角点坐标，我们将其映射到一个标准的水平矩形上
    dst = np.array([
        [0, 0],  # 目标图像的左上角
        [maxWidth - 1, 0],  # 目标图像的右上角
        [maxWidth - 1, maxHeight - 1],  # 目标图像的右下角
        [0, maxHeight - 1]],  # 目标图像的左下角
        dtype="float32")

    # --- 执行变换 ---
    # 根据源坐标(rect)和目标坐标(dst)计算透视变换矩阵 M
    M = cv2.getPerspectiveTransform(rect, dst)
    # 应用变换矩阵 M，将原始图像中的四边形区域“拉伸”成目标矩形
    warped = cv2.warpPerspective(image, M, (maxWidth, maxHeight))

    return warped


def detect_and_warp_a4_in_roi_final(frame, roi_rect, threshold_value=40, visualize=False):
    """
    在一个指定的感兴趣区域(ROI)内检测A4纸，基于轮廓本身的角点进行精确的透视变换，
    并最终计算出物理尺寸与像素之间的比例尺。

    Args:
        frame (np.ndarray): 输入的原始图像（必须是彩色图像）。
        roi_rect (tuple): 一个包含(x, y, w, h)的元组，定义了进行检测的矩形区域。
        threshold_value (int, optional): 二值化时使用的全局阈值。默认为 40。
        visualize (bool, optional): 是否通过cv2.imshow()显示中间处理过程的图像窗口。默认为 False。

    Returns:
        tuple: 一个包含三个元素的元组 (px_per_mm, annotated_frame, warped_a4):
               - px_per_mm (float or None): 计算出的每毫米对应的像素数量。如果检测失败，则为None。
               - annotated_frame (np.ndarray): 一个原始图像的副本，上面绘制了检测过程的标记。
               - warped_a4 (np.ndarray or None): 经过透视变换校正后的A4纸图像。如果检测失败，则为None。
    """
    # 1. --- 图像和ROI预处理 ---
    annotated_frame = frame.copy()  # 创建副本，避免在原图上操作
    frame_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    x, y, w, h = roi_rect

    # 边界检查，防止ROI超出图像范围
    if x < 0 or y < 0 or x + w > frame.shape[1] or y + h > frame.shape[0]:
        print("错误：ROI区域超出图像边界。")
        return None, frame, None

    # 提取感兴趣区域
    frame_gray_roi = frame_gray[y:y + h, x:x + w]
    # 在标注图像上画出绿色的ROI框，以便观察
    cv2.rectangle(annotated_frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

    # 2. --- 图像二值化与形态学净化 ---
    # 使用全局阈值进行反向二值化，使A4纸（暗色）变为白色
    _, threshold_roi = cv2.threshold(frame_gray_roi, threshold_value, 255, cv2.THRESH_BINARY_INV)
    # 定义一个5x5的矩形核
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5)) 
    cv2.imwrite("threshold_roi.jpg",threshold_roi) # 保存调试图像
    # 执行开操作，去除小的噪点（毛刺）
    image_open = cv2.morphologyEx(threshold_roi, cv2.MORPH_OPEN, kernel)
    cv2.imwrite("image_open.jpg",image_open) # 保存调试图像
    # 3. --- 轮廓发现与筛选 ---
    contours, _ = cv2.findContours(image_open, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)

    # 如果没有找到任何轮廓，则提前返回
    if not contours:
        if visualize: cv2.imshow("ROI Binary", image_open)
        return None, annotated_frame, None

    # 寻找面积最大的轮廓，这最可能是我们的A4纸
    max_contour = max(contours, key=cv2.contourArea)

    # 4. --- 角点近似与验证 ---
    # 计算轮廓的周长
    peri = cv2.arcLength(max_contour, True)
    # 使用Douglas-Peucker算法对轮廓进行多边形近似
    approx_corners = cv2.approxPolyDP(max_contour, 0.02 * peri, True)

    # 只有当近似结果恰好为四边形时，才继续处理
    if len(approx_corners) == 4:
        # 5. --- 坐标转换与透视变换 ---
        # 将形状从 (4, 1, 2) 修正为 (4, 2)
        four_corners_in_roi = approx_corners.reshape(4, 2)
        # 将ROI内部的局部坐标转换回完整图像的全局坐标
        four_corners_in_frame = four_corners_in_roi + (x, y)
        # 对原始彩色图像的A4纸区域执行透视变换
        warped_a4 = perspective_transform(frame, four_corners_in_frame)

        # 6. --- 精确比例计算 ---
        # 从校正后的图像获取像素尺寸
        (warped_h, warped_w) = warped_a4.shape[:2]
        # 确保高度总是长边，以对应A4纸的297mm
        if warped_w > warped_h:
            warped_h, warped_w = warped_w, warped_h

        # 计算比例尺：毫米/像素
        mm_per_px = 297.0 / warped_h

        # 7. --- 可视化 ---
        # 在标注图像上绘制找到的A4纸轮廓（紫色）
        cv2.drawContours(annotated_frame, [np.intp(four_corners_in_frame)], 0, (255, 0, 255), 3)

        if visualize:
            cv2.imshow("ROI Binary Processed", image_open)
            cv2.imshow("Warped A4 Paper (Final)", warped_a4)

        return mm_per_px, annotated_frame, warped_a4
    else:
        # 如果近似出的不是四边形，则认为没有找到
        if visualize: cv2.imshow("ROI Binary Processed", image_open)
        return None, annotated_frame, None

# def detect_and_measure_shape(warped_a4, mm_per_px):
#     """
#     分析校正后的A4纸图像，通过排除2cm边框来精确识别内部图形并测量其尺寸。

#     Args:
#         warped_a4 (np.ndarray): 校正后的A4纸彩色图像。
#         mm_per_px (float): 比例尺，每个像素对应的毫米数。

#     Returns:
#         tuple: (shape_type, size_mm, annotated_shape_image)
#     """
#     annotated_image = warped_a4.copy()
#     (h, w) = warped_a4.shape[:2]

#     # 1. --- 计算边框像素宽度并创建内部ROI ---
#     # 边框宽度为2cm = 20mm
#     border_width_mm = 20.0
#     border_pixels = int(border_width_mm / mm_per_px)

#     # 定义内部白色区域的坐标
#     roi_x_start = border_pixels
#     roi_y_start = border_pixels
#     roi_x_end = w - border_pixels
#     roi_y_end = h - border_pixels

#     # 检查ROI是否有效
#     if roi_x_start >= roi_x_end or roi_y_start >= roi_y_end:
#         print("错误：计算出的边框过大，没有可分析的内部区域。")
#         return 'Unknown', 0.0, annotated_image

#     # 提取内部白色区域作为新的处理对象
#     inner_a4_area = warped_a4[roi_y_start:roi_y_end, roi_x_start:roi_x_end]

#     # 2. --- 在内部ROI中进行图像预处理 ---
#     gray = cv2.cvtColor(inner_a4_area, cv2.COLOR_BGR2GRAY)
#     blurred = cv2.GaussianBlur(gray, (7, 7), 0)
#     cv2.imwrite("blurred.jpg",blurred) # 保存调试图像
#     _, thresh = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
#     # _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU) # 孙志伟加的，调试
#     cv2.imwrite("thresh.jpg",thresh) # 保存调试图像

#     # 3. --- 在内部ROI中寻找图形轮廓 ---
#     contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

#     if not contours:
#         print("在A4纸的白色区域内未找到任何图形轮廓。")
#         return 'Unknown', 0.0, annotated_image

#     c = max(contours, key=cv2.contourArea)
#     shape_type = 'Unknown'
#     size_mm = 0.0

#     # 4. --- 【已修改】识别与测量 ---
#     peri = cv2.arcLength(c, True)
#     # 使用一个稍小的epsilon值进行形状分类，以防漏掉顶点
#     approx = cv2.approxPolyDP(c, 0.03 * peri, True)

#     size_pixels = 0
#     if len(approx) == 3:
#         shape_type = 'Triangle'
        
#         # --- 【新策略】使用 goodFeaturesToTrack 进行精确角点检测 ---
#         # 创建一个掩码，只在轮廓内部区域寻找角点
#         mask = np.zeros(gray.shape, dtype=np.uint8)
#         cv2.drawContours(mask, [c], -1, 255, -1) # -1 表示填充轮廓

#         # 使用 Shi-Tomasi 算法寻找3个最佳角点
#         # minDistance: 两个角点间的最小距离，避免在同一个角上检测到多个点
#         # qualityLevel: 角点质量的阈值 (0-1)
#         corners = cv2.goodFeaturesToTrack(
#             image=thresh,
#             maxCorners=3,
#             qualityLevel=0.01,
#             minDistance=int(peri / 15), # 最小距离与轮廓周长相关
#             mask=mask
#         )

#         if corners is not None and len(corners) == 3:
#             # --- 成功找到3个角点 ---
#             print("成功使用 goodFeaturesToTrack 检测到3个角点。")
#             points = corners.reshape(-1, 2)
            
#             # 计算三条边的像素长度
#             side1 = np.linalg.norm(points[0] - points[1])
#             side2 = np.linalg.norm(points[1] - points[2])
#             side3 = np.linalg.norm(points[2] - points[0])
#             size_pixels = max(side1, side2, side3)

#             # 【可视化调试】在最终图像上绘制检测到的角点
#             for point in points:
#                 # 将角点坐标从ROI转换回完整图像坐标
#                 global_x = int(point[0]) + roi_x_start
#                 global_y = int(point[1]) + roi_y_start
#                 cv2.circle(annotated_image, (global_x, global_y), 7, (255, 0, 0), -1) # 绘制蓝色实心圆

#         else:
#             # --- 角点检测失败，回退到旧方法 ---
#             print("角点检测失败，回退到 approxPolyDP 方法。")
#             points = approx.reshape(-1, 2)
#             side1 = np.linalg.norm(points[0] - points[1])
#             side2 = np.linalg.norm(points[1] - points[2])
#             side3 = np.linalg.norm(points[2] - points[0])
#             size_pixels = max(side1, side2, side3)
#     elif len(approx) == 4:
#         shape_type = 'Square'
#         _, _, w_box, _ = cv2.boundingRect(approx)
#         size_pixels = w_box
#     else:
#         area = cv2.contourArea(c)
#         if peri > 0:
#             circularity = 4 * np.pi * (area / (peri * peri))
#             if circularity > 0.85:
#                 shape_type = 'Circle'
#                 _, radius = cv2.minEnclosingCircle(c)
#                 size_pixels = radius * 2

#     # 5. --- 单位转换与标注 ---
#     if shape_type != 'Unknown':
#         size_mm = size_pixels * mm_per_px

#         # 【【重要】】将局部坐标转换回完整warped_a4图像的坐标系进行绘制
#         # 获取在内部ROI中的边界框
#         (x_roi, y_roi, w_roi, h_roi) = cv2.boundingRect(c)
#         # 计算在完整图像中的标注位置
#         label_pos_x = x_roi + roi_x_start
#         label_pos_y = y_roi + roi_y_start

#         # 偏移轮廓点以在完整图像上正确绘制
#         approx[:, 0, 0] += roi_x_start
#         approx[:, 0, 1] += roi_y_start

#         cv2.drawContours(annotated_image, [approx], -1, (0, 255, 0), 3)
#         label = f"{shape_type}: {size_mm:.1f}mm"
#         cv2.putText(annotated_image, label, (label_pos_x, label_pos_y - 10),
#                     cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 2)

#     return shape_type, size_mm, annotated_image
import numpy as np
import cv2

def detect_and_measure_shape(warped_a4, mm_per_px):
    """
    分析校正后的A4纸图像，通过排除2cm边框来精确识别内部图形并测量其尺寸。
    【第6.1版：简化四边形逻辑，仅处理正方形】

    Args:
        warped_a4 (np.ndarray): 校正后的A4纸彩色图像。
        mm_per_px (float): 比例尺，每个像素对应的毫米数。

    Returns:
        tuple: (shape_type, size_mm, annotated_shape_image)
    """
    annotated_image = warped_a4.copy()
    (h, w) = warped_a4.shape[:2]

    # 1. --- 创建内部ROI ---
    border_width_mm = 20.0
    border_pixels = int(border_width_mm / mm_per_px)
    roi_x_start, roi_y_start = border_pixels, border_pixels
    roi_x_end, roi_y_end = w - border_pixels, h - border_pixels

    if roi_x_start >= roi_x_end or roi_y_start >= roi_y_end:
        return 'Unknown', 0.0, annotated_image

    inner_a4_area_color = warped_a4[roi_y_start:roi_y_end, roi_x_start:roi_x_end]

    # 2. --- 优化的图像预处理 ---
    gray_roi = cv2.cvtColor(inner_a4_area_color, cv2.COLOR_BGR2GRAY)
    thresh_roi = cv2.adaptiveThreshold(
        gray_roi, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY_INV, 11, 2
    )
    kernel = np.ones((3, 3), np.uint8)
    thresh_roi_closed = cv2.morphologyEx(thresh_roi, cv2.MORPH_CLOSE, kernel)

    # 3. --- 寻找轮廓 ---
    contours, _ = cv2.findContours(thresh_roi_closed.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    if not contours:
        return 'Unknown', 0.0, annotated_image

    c = max(contours, key=cv2.contourArea)
    shape_type = 'Unknown'
    size_mm = 0.0

    # 4. --- 识别与测量逻辑 ---
    peri = cv2.arcLength(c, True)
    approx = cv2.approxPolyDP(c, 0.03 * peri, True)

    size_pixels = 0
    if len(approx) == 3:
        shape_type = 'Triangle'
        # --- 基于等面积的等边三角形模型进行拟合 ---
        area = cv2.contourArea(c)
        if area > 0:
            size_pixels = np.sqrt(4 * area / np.sqrt(3))

    elif len(approx) == 4:
        # --- 【已简化】专门处理正方形的逻辑 ---
        shape_type = 'Square'
        # 使用minAreaRect可以抵抗旋转
        rect = cv2.minAreaRect(c)
        (rect_w, rect_h) = rect[1]
        
        # 将测量到的长和宽取平均值，作为正方形的边长，这样更稳定
        size_pixels = (rect_w + rect_h) / 2.0
        
        # 为了绘制准确的轮廓，我们仍然使用它找到的四个角点
        box = cv2.boxPoints(rect)
        approx = np.int0(box).reshape(4, 1, 2)
        
    else: # 圆形逻辑保持不变
        area = cv2.contourArea(c)
        if peri > 0 and 4 * np.pi * (area / (peri * peri)) > 0.85:
            shape_type = 'Circle'
            _, radius = cv2.minEnclosingCircle(c)
            size_pixels = radius * 2

    # 5. --- 单位转换与标注 ---
    if shape_type != 'Unknown':
        size_mm = size_pixels * mm_per_px

        (x_roi, y_roi, _, _) = cv2.boundingRect(c)
        label_pos_x = x_roi + roi_x_start
        label_pos_y = y_roi + roi_y_start
        
        approx[:, 0, 0] += roi_x_start
        approx[:, 0, 1] += roi_y_start
        
        cv2.drawContours(annotated_image, [approx], -1, (0, 255, 0), 3)
        label = f"{shape_type}: {size_mm:.1f}mm"
        cv2.putText(annotated_image, label, (label_pos_x, label_pos_y - 15),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 2)

    return shape_type, size_mm, annotated_image



def clean_digits(frame: np.ndarray) -> np.ndarray:
    """
    输入：黑底白字的灰度或彩色图
    输出：黑底白字、更清晰锐利的单通道图
    """
    # 1. 统一转灰度
    if len(frame.shape) == 3:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    else:
        gray = frame.copy()

    # 2. 轻度高斯去噪
    denoised = cv2.GaussianBlur(gray, (3, 3), 1)

    # 3. Unsharp Mask 锐化
    blur = cv2.GaussianBlur(denoised, (9, 9), 3)
    detail = denoised.astype(np.float32) - blur.astype(np.float32)
    sharpened = denoised + 1.5 * detail
    sharpened = np.clip(sharpened, 0, 255).astype(np.uint8)

    # 4. 自适应阈值：黑底白字保持
    _, binary = cv2.threshold(
        sharpened,
        0, 255,
        cv2.THRESH_BINARY + cv2.THRESH_OTSU
    )

    # 如果背景较暗、前景较亮，OTSU 通常能保持黑底白字；
    # 若仍反色，可改成 cv2.THRESH_BINARY_INV + OTSU
    return binary
