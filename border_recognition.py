import cv2
import numpy as np

def detect_border(frame, roi_x, roi_y, roi_w, roi_h):
    """
    检测ROI区域内的边框并返回相关信息
    
    参数:
        frame: 输入图像帧 (BGR格式)
        roi_x, roi_y: ROI区域左上角坐标
        roi_w, roi_h: ROI区域宽度和高度
        
    返回:
        tuple: (处理后的图像帧, 边框宽度, 边框高度)
              如果没有检测到边框，返回(None, None, None)
    """
    try:
        # 转换为灰度图
        frame_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # 提取ROI区域
        frame_gray_roi = frame_gray[roi_y:roi_y + roi_h, roi_x:roi_x + roi_w]
        frame_roi = frame[roi_y:roi_y + roi_h, roi_x:roi_x + roi_w]
        
        # 在原图上绘制ROI区域
        cv2.rectangle(frame, (roi_x, roi_y), (roi_x + roi_w, roi_y + roi_h), (0, 255, 0), 3)
        
        # 二值化处理
        _, threshold_roi = cv2.threshold(frame_gray_roi, 60, 255, cv2.THRESH_BINARY_INV)
        
        # 形态学开操作
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
        image_open = cv2.morphologyEx(threshold_roi, cv2.MORPH_OPEN, kernel)
        
        # 查找轮廓
        contours, _ = cv2.findContours(image_open, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        
        if not contours:
            return frame, None, None
        
        # 寻找最大轮廓
        max_contour = max(contours, key=lambda x: len(x))
        
        # 获取最小外接矩形
        rect = cv2.minAreaRect(max_contour)
        center, size, angle = rect
        width, height = size
        
        # 确保高度大于宽度
        if width > height:
            width, height = height, width
        
        # 在ROI区域绘制最大轮廓
        cv2.drawContours(frame_roi, [max_contour], -1, (0, 0, 255), 2)
        
        # 绘制最小外接矩形
        box = cv2.boxPoints(rect)
        box = np.intp(box)
        for j in range(4):
            cv2.line(frame_roi, box[j], box[(j + 1) % 4], (255, 0, 0), 2)
        
        # 显示矩形尺寸
        cv2.putText(frame_roi, f"Width:{width:.1f}px", (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.putText(frame_roi, f"Height:{height:.1f}px", (10, 60), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        return frame, width, height
    
    except Exception as e:
        print(f"边框检测出错: {str(e)}")
        return frame, None, None

def detect_border_in_image(image_path, roi_x, roi_y, roi_w, roi_h):
    """
    检测图片ROI区域内的边框并返回相关信息
    
    参数:
        image_path: 输入图片路径 (BGR格式)
        roi_x, roi_y: ROI区域左上角坐标
        roi_w, roi_h: ROI区域宽度和高度
        
    返回:
        tuple: (处理后的图像, 边框宽度, 边框高度)
              如果没有检测到边框，返回(None, None, None)
    """
    try:
        # 读取图片
        frame = cv2.imread(image_path)
        if frame is None:
            raise ValueError("无法加载图片，请检查路径是否正确")
        
        # 转换为灰度图
        frame_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # 提取ROI区域
        frame_gray_roi = frame_gray[roi_y:roi_y + roi_h, roi_x:roi_x + roi_w]
        frame_roi = frame[roi_y:roi_y + roi_h, roi_x:roi_x + roi_w]
        
        # 在原图上绘制ROI区域
        cv2.rectangle(frame, (roi_x, roi_y), (roi_x + roi_w, roi_y + roi_h), (0, 255, 0), 3)
        
        # 二值化处理
        _, threshold_roi = cv2.threshold(frame_gray_roi, 70, 255, cv2.THRESH_BINARY_INV)
        
        # 形态学开操作
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (15, 15))
        image_open = cv2.morphologyEx(threshold_roi, cv2.MORPH_OPEN, kernel)
        
        # 查找轮廓
        contours, _ = cv2.findContours(image_open, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        
        if not contours:
            return frame, None, None
        
        # 寻找最大轮廓
        max_contour = max(contours, key=lambda x: len(x))
        
        # 获取最小外接矩形
        rect = cv2.minAreaRect(max_contour)
        center, size, angle = rect
        width, height = size
        
        # 确保高度大于宽度
        if width > height:
            width, height = height, width
        
        # 在ROI区域绘制最大轮廓
        cv2.drawContours(frame_roi, [max_contour], -1, (0, 0, 255), 2)
        
        # 绘制最小外接矩形
        box = cv2.boxPoints(rect)
        box = np.intp(box)
        for j in range(4):
            cv2.line(frame_roi, box[j], box[(j + 1) % 4], (255, 0, 0), 2)
        
        # 显示矩形尺寸
        cv2.putText(frame_roi, f"Width:{width:.1f}px", (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.putText(frame_roi, f"Height:{height:.1f}px", (10, 60), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        return frame, width, height
    
    except Exception as e:
        print(f"图片边框检测出错: {str(e)}")
        return None, None, None
