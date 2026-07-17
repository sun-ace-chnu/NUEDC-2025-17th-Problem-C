"""未接入正式主流程的旋转 A4 纸透视校正实验。"""

import sys
from pathlib import Path

import cv2
import numpy as np


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import settings  # noqa: E402


def detect_rotated_a4(frame, roi, radio=1,debug=False):
    """
    检测旋转的A4纸并获取其四边形外边框

    参数:
        image_path: 输入图像路径

    返回:
        bounding_quad: 检测到的四边形四个顶点坐标 (4×2数组)
        warped: 校正后的A4纸图像
    """

    # 转换为灰度图
    frame_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    # 定义ROI区域 (x, y, width, height) - 可根据需要调整
    x, y, w, h = roi

    # 提取ROI区域
    frame_gray_roi = frame_gray[y:y + h, x:x + w]
    frame_roi = frame[y:y + h, x:x + w]

    # 在原图上绘制ROI区域
    cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

    # 二值化处理
    _, threshold_roi = cv2.threshold(frame_gray_roi, 40, 255,
                                     cv2.THRESH_BINARY_INV)

    # 形态学操作 - 先闭后开，填充小孔并平滑边缘
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
    #cv2.imshow("kernel", kernel)
    # 闭操作填充小孔
    closed = cv2.morphologyEx(threshold_roi, cv2.MORPH_CLOSE, kernel)
    #cv2.imshow("closed", closed)
    # 开操作去除小噪点，这步由于核过大，可能删除掉一条边，所以暂时屏蔽
    #image_open = cv2.morphologyEx(closed, cv2.MORPH_OPEN, kernel)
    #cv2.imshow("image_open", image_open)
    # 查找轮廓
    contours, _ = cv2.findContours(closed, cv2.RETR_EXTERNAL,
                                   cv2.CHAIN_APPROX_NONE)
    print(f"检测到轮廓数量: {len(contours)}")
    if debug:
        cv2.drawContours(closed,
                        contours,
                        -1, (0, 0, 255),
                        thickness=None,
                        lineType=None,
                        hierarchy=None,
                        maxLevel=None,
                        offset=None)
        cv2.imshow("Contours", closed)
        cv2.waitKey(0)
    max_size = 0
    max_index = -1
    bounding_quad = None
    warped = None

    # 寻找最大轮廓
    for idx, contour in enumerate(contours):
        if len(contour) > max_size:
            max_size = len(contour)
            max_index = idx

    if max_size > 0:
        # 获取轮廓的多边形近似
        epsilon = 0.02 * cv2.arcLength(contours[max_index], True)
        approx = cv2.approxPolyDP(contours[max_index], epsilon, True)
        if debug:
            print(f"检测到轮廓顶点数: {len(approx)}")
        # 确保是四边形
        if len(approx) == 4:
            # 对顶点进行排序 (左上, 右上, 右下, 左下)
            approx = approx.reshape(4, 2)

            # 计算轮廓的中心点
            center = np.mean(approx, axis=0)

            # 计算每个点到中心点的角度并排序
            angles = np.arctan2(approx[:, 1] - center[1],
                                approx[:, 0] - center[0])
            sorted_indices = np.argsort(angles)
            approx_sorted = approx[sorted_indices]

            # 确保是凸四边形
            if cv2.isContourConvex(approx_sorted):
                bounding_quad = approx_sorted.astype(np.float32)

                # 在ROI区域绘制四边形
                cv2.drawContours(frame_roi, [approx_sorted.astype(int)], -1,
                                 (0, 0, 255), 3)

                # 绘制顶点
                for i, point in enumerate(approx_sorted):
                    cv2.circle(frame_roi, tuple(point), 6, (255, 0, 0), -1)
                    cv2.putText(frame_roi, str(i + 1), tuple(point - 10),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0),
                                2)

                # 透视变换校正A4纸
                # 计算目标点坐标 (A4纸尺寸比例)
                width, height = 210*radio, 297*radio  # A4纸尺寸 (mm)
                dst_pts = np.array([[0, 0], [width - 1, 0],
                                    [width - 1, height - 1], [0, height - 1]],
                                   dtype=np.float32)

                # 计算透视变换矩阵
                M = cv2.getPerspectiveTransform(bounding_quad, dst_pts)

                # 应用透视变换
                warped = cv2.warpPerspective(frame_roi, M, (width, height))

        # 如果没有找到四边形，尝试使用最小外接矩形
        else:
            if debug:
                print("未检测到四边形，使用最小外接矩形")
            rect = cv2.minAreaRect(contours[max_index])
            box = cv2.boxPoints(rect)
            bounding_quad = box.astype(np.float32)
            if debug:
            # 在ROI区域绘制矩形
                cv2.drawContours(frame_roi, [box.astype(int)], -1, (255, 0, 255),
                                2)
    if debug:
    # 显示处理结果
        cv2.imshow("Processed ROI", closed)
        cv2.imshow("Original with ROI", frame)

    if bounding_quad is not None:
        # 调整顶点坐标为整个图像的坐标系
        full_image_quad = bounding_quad + np.array([x, y])
        if debug:
            print(f"检测到的四边形顶点坐标 (相对于整个图像):\n{full_image_quad}")
    else:
        print("未检测到四边形")

    # 显示校正后的图像
    if warped is not None:
        if debug:
            cv2.imshow("Corrected A4", warped)
    else:
        print("未能校正A4纸，可能未检测到有效轮廓")
    if debug:
        cv2.waitKey(0)
        cv2.destroyAllWindows()

    return bounding_quad, warped


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="离线测试旋转 A4 纸透视校正")
    parser.add_argument("image", help="输入图片路径")
    parser.add_argument(
        "--roi",
        nargs=4,
        type=int,
        metavar=("X", "Y", "W", "H"),
        default=settings.DEFAULT_ROI,
    )
    parser.add_argument("--ratio", type=int, default=1)
    parser.add_argument("--debug", action="store_true")
    args = parser.parse_args()

    input_frame = cv2.imread(args.image)
    if input_frame is None:
        raise SystemExit(f"无法读取图像: {args.image}")
    _corners, warped_image = detect_rotated_a4(
        input_frame,
        tuple(args.roi),
        radio=args.ratio,
        debug=args.debug,
    )
    if warped_image is not None:
        output = settings.runtime_output_path("perspective_transform.jpg")
        cv2.imwrite(str(output), warped_image)
        print(f"已保存: {output}")
