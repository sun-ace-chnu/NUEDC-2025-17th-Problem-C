#!/usr/bin/env python3
"""
test_cam.py
一键检测相机能否被 OpenCV 正常打开并读取画面
"""
import cv2
import time
import sys

def test_camera(index=0):
    # 强制使用 V4L2 驱动（树莓派 / Linux 推荐）
    cap = cv2.VideoCapture(index, cv2.CAP_V4L2)
    if not cap.isOpened():
        print(f"[ERROR] 无法打开相机 /dev/video{index}")
        return False

    # 设置分辨率（可改）
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    # 读一帧
    ok, frame = cap.read()
    if not ok or frame is None:
        print("[ERROR] 相机已打开，但读取帧失败")
        return False

    print(f"[OK] 相机 /dev/video{index} 正常！分辨率：{frame.shape[1]}x{frame.shape[0]}")

    # 保存一张快照
    cv2.imwrite("test_snapshot.jpg", frame)
    print("[OK] 已保存 test_snapshot.jpg 到当前目录")

    cap.release()
    return True

if __name__ == "__main__":
    idx = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    test_camera(idx)