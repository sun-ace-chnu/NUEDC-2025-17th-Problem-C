import cv2

import sys  # 添加这行
sys.path.append('/home/pi/anaconda3/lib/python3.13/site-packages')
import pytesseract
import numpy as np
import time

# 设置Tesseract路径（根据实际情况修改）
pytesseract.pytesseract.tesseract_cmd = '/usr/bin/tesseract'

def recognize_digits(image, resize_factor=0.4, debug=False):
    """
    数字识别函数 - 可直接在其他文件中调用
    
    参数:
    image: 输入的BGR格式图像
    resize_factor: 图像缩放比例(0.3-0.5)，平衡速度与精度
    debug: 是否显示调试信息
    
    返回:
    results: 包含识别结果的列表，每个元素是一个字典，包含:
        - 'position': (x, y) 数字左上角坐标
        - 'size': (w, h) 数字的宽度和高度
        - 'digit': 识别到的数字 (0-9)
        - 'confidence': 识别置信度 (0-100)
    """
    start_time = time.time()
    
    # 1. 按比例缩小图像
    if resize_factor != 1.0:
        img = cv2.resize(image, (0, 0), fx=resize_factor, fy=resize_factor)
    else:
        img = image.copy()
    
    # 2. 转换为灰度图
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    # 3. 改进的预处理流程
    # a. 使用CLAHE增强对比度
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)
    
    # b. 自适应阈值处理
    thresh = cv2.adaptiveThreshold(
        enhanced, 255, 
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY_INV, 15, 5
    )
    
    # 4. 查找轮廓
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    # 5. 处理轮廓 - 简化条件，只保留面积筛选
    results = []
    min_area = 80 * (resize_factor ** 2)
    max_area = 1200 * (resize_factor ** 2)
    
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < min_area or area > max_area:
            continue
            
        x, y, w, h = cv2.boundingRect(cnt)
        
        # 6. 提取ROI
        margin = int(min(w, h) * 0.15)
        roi_y1 = max(0, y + margin)
        roi_y2 = min(gray.shape[0], y + h - margin)
        roi_x1 = max(0, x + margin)
        roi_x2 = min(gray.shape[1], x + w - margin)
        
        if roi_y2 - roi_y1 <= 5 or roi_x2 - roi_x1 <= 5:
            continue
            
        roi = enhanced[roi_y1:roi_y2, roi_x1:roi_x2]
        
        # 7. ROI专用预处理
        # a. 尺寸标准化 (Tesseract在28-32px表现最佳)
        target_size = 28
        if roi.shape[0] < target_size or roi.shape[1] < target_size:
            scale_factor = max(target_size / roi.shape[0], target_size / roi.shape[1])
            roi = cv2.resize(roi, None, fx=scale_factor, fy=scale_factor, 
                             interpolation=cv2.INTER_CUBIC)
        
        # b. 反转图像 (白底黑字)
        inverted_roi = cv2.bitwise_not(roi)
        
        # c. 自适应阈值增强
        _, roi_bin = cv2.threshold(inverted_roi, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
        
        # d. 形态学操作
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
        roi_processed = cv2.morphologyEx(roi_bin, cv2.MORPH_CLOSE, kernel)
        
        # e. 边框去除 (确保数字不被边界切割)
        roi_processed = cv2.copyMakeBorder(roi_processed, 5, 5, 5, 5, 
                                          cv2.BORDER_CONSTANT, value=255)
        
        # 8. Tesseract OCR识别
        config = '--psm 10 --oem 1 -c tessedit_char_whitelist=0123456789'
        digit_data = pytesseract.image_to_data(
            roi_processed, 
            config=config, 
            output_type=pytesseract.Output.DICT
        )
        
        # 9. 提取结果
        if digit_data['text'] and digit_data['text'][0].isdigit():
            digit = digit_data['text'][0]
            confidence = float(digit_data['conf'][0]) if digit_data['conf'][0] != '-1' else 0.0
            
            # 计算原始位置
            orig_x = int(x / resize_factor)
            orig_y = int(y / resize_factor)
            orig_w = int(w / resize_factor)
            orig_h = int(h / resize_factor)
            
            result = {
                "position": (orig_x, orig_y),
                "size": (orig_w, orig_h),
                "digit": digit,
                "confidence": confidence
            }
            
            if debug:
                result["roi_img"] = roi_processed
            
            results.append(result)
    
    if debug:
        process_time = time.time() - start_time
        print(f"OCR处理耗时: {process_time:.3f}秒, 找到 {len(results)} 个数字")
    
    return results

# 示例：实时摄像头识别
def demo_camera_recognition():
    """演示如何使用识别函数进行实时摄像头识别"""
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("错误: 无法打开摄像头")
        return
    
    print("按 'q' 键退出演示程序")
    
    # 摄像头设置
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 480)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 360)
    cap.set(cv2.CAP_PROP_FPS, 20)
    
    last_ocr_time = 0
    ocr_interval = 0.25  # 4 FPS OCR处理
    last_results = []
    
    while True:
        ret, frame = cap.read()
        if not ret:
            print("错误: 无法读取帧")
            break
        
        # 执行OCR (限制频率)
        current_time = time.time()
        if current_time - last_ocr_time >= ocr_interval:
            results = recognize_digits(frame, resize_factor=0.4, debug=True)
            last_results = results
            last_ocr_time = current_time
        else:
            results = last_results
        
        # 绘制结果
        display_frame = frame.copy()
        for res in results:
            x, y = res['position']
            w, h = res['size']
            digit = res['digit']
            conf = res.get('confidence', 0)
            
            cv2.rectangle(display_frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
            cv2.putText(display_frame, f'{digit} ({conf:.1f}%)', 
                        (x + w//2 - 20, y + h//2 + 10), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        cv2.imshow('Digit Recognition Demo', display_frame)
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    
    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    demo_camera_recognition()
