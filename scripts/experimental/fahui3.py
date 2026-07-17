"""A4 内多数字方框提取与 TFLite 推理的早期实验方案。"""

import sys
from pathlib import Path

import cv2
import numpy as np


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import fh3tf  # noqa: E402
from config import settings  # noqa: E402


def A4(frame,debug = False, radio = 1):
    if frame is None:
        return None, None

    # 转换为灰度图
    frame_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    # 定义ROI区域 (x, y, width, height) - 可根据需要调整
    roi = (600, 0, 750, 1000)
    x, y, w, h = roi

    # 提取ROI区域
    frame_gray_roi = frame_gray[y:y + h, x:x + w]
    frame_roi = frame[y:y + h, x:x + w]
    if debug:
        cv2.imshow("ROI", frame_roi)
        cv2.waitKey(0)

    # 二值化处理
    _, threshold_roi = cv2.threshold(frame_gray_roi, 40, 255,
                                     cv2.THRESH_BINARY_INV)

    # 形态学操作
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (13, 13))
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
    # cv2.imshow("warped", warped)
    cv2.waitKey(0)
    return warped
def extract_squares_from_a4(a4_image):
    """
    从一张经过透视变换校正的A4纸图像中，检测并提取出所有黑色的正方形子图像。
    该函数会自动处理位于A4纸四周的2cm黑色边框。

    Args:
        a4_image (np.ndarray): 一张经过校正的、正视的A4纸彩色图像 (BGR格式)。

    Returns:
        list: 一个包含所有被提取出的正方形图像（Numpy数组）的列表。
              如果未找到任何正方形，则返回一个空列表。
    """
    # 0. --- 初始化和参数设定 ---
    A4_REAL_HEIGHT_MM = 297.0
    BORDER_WIDTH_CM = 2.0

    # 用于存放结果的列表
    extracted_squares = []

    # 复制输入图像，避免在原始图像上修改
    annotated_image = a4_image.copy()
    (h, w) = a4_image.shape[:2]

    # 1. --- 计算并移除边框 ---
    # 计算比例尺：毫米/像素
    mm_per_px = A4_REAL_HEIGHT_MM / h
    # 计算2cm边框对应的像素数
    border_pixels = int((BORDER_WIDTH_CM * 10) / mm_per_px)

    # 定义内部白色区域的ROI
    roi_x_start = border_pixels
    roi_y_start = border_pixels
    roi_x_end = w - border_pixels
    roi_y_end = h - border_pixels

    # 检查ROI是否有效
    if roi_x_start >= roi_x_end or roi_y_start >= roi_y_end:
        print("错误：图像尺寸过小或边框过大，没有可分析的内部区域。")
        return []

    # 提取内部白色区域作为新的处理对象
    content_area = a4_image[roi_y_start:roi_y_end, roi_x_start:roi_x_end]

    # 2. --- 在内部ROI中进行图像预处理 ---
    gray_content = cv2.cvtColor(content_area, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray_content, (5, 5), 0)
    # 反向二值化，使黑色正方形变为白色
    _, thresh = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

    # 使用形态学闭操作填充数字留下的小洞，让正方形轮廓更完整
    kernel = np.ones((5, 5), np.uint8)
    thresh = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel, iterations=1)
    # cv2.imshow("thresh", thresh)
    cv2.waitKey(0)

    # 3. --- 在内部ROI中寻找所有轮廓 ---
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    print(f"在A4纸内部区域找到 {len(contours)} 个初始轮廓。正在进行筛选...")

    # 4. --- 遍历并筛选出所有正方形轮廓 ---
    for c in contours:
        # 筛选条件1：面积不能太小，以过滤掉噪点
        if cv2.contourArea(c) < 500:
            continue

        # 筛选条件2：轮廓必须近似为四边形
        peri = cv2.arcLength(c, True)
        approx = cv2.approxPolyDP(c, 0.04 * peri, True)

        if len(approx) == 4:
            # 筛选条件3：长宽比必须接近1
            (x, y, w_box, h_box) = cv2.boundingRect(approx)
            aspect_ratio = w_box / float(h_box)

            if 0.8 < aspect_ratio < 1.3:
                # 这是一个符合条件的标准正方形！

                # 5. --- 提取正方形图像 ---
                # 从彩色的内部区域图像上裁剪出这个正方形
                square_image = content_area[y:y + h_box, x:x + w_box]
                extracted_squares.append(square_image)

                # 在标注图像上绘制标记（可选，用于调试）
                # 注意：坐标需要加上ROI的偏移量
                approx[:, 0, 0] += roi_x_start
                approx[:, 0, 1] += roi_y_start
                cv2.drawContours(annotated_image, [approx], -1, (0, 255, 0), 3)

    print(f"筛选完成，共提取出 {len(extracted_squares)} 个正方形。")

    # 6. --- 返回提取出的所有正方形图像列表 ---
    return extracted_squares, annotated_image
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

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="离线运行早期 A4 数字方框实验")
    parser.add_argument("image", help="已包含 A4 目标区域的输入图片")
    parser.add_argument("--model", default=str(settings.MODEL_PATH))
    args = parser.parse_args()

    input_image = cv2.imread(args.image)
    if input_image is None:
        raise SystemExit(f"无法读取图像: {args.image}")
    a4_frame = A4(input_image)
    squares, _annotated = extract_squares_from_a4(a4_frame)
    interpreter = fh3tf.load_model(args.model)
    for index, square in enumerate(squares, start=1):
        cleaned = clean_digits(square)
        predicted, confidence, raw_output = fh3tf.predict_digit(
            interpreter,
            cleaned,
        )
        print(f"候选 {index}: 预测={predicted}，置信度={confidence}")
        print(raw_output)
        output = settings.runtime_output_path(f"digit_{index}_{predicted}.jpg")
        cv2.imwrite(str(output), cleaned)

    cv2.destroyAllWindows()
