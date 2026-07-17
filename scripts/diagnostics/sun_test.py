#!/usr/bin/env python3
"""在树莓派/Linux 上用 V4L2 检查摄像头能否打开并读取一帧。"""

import sys
from pathlib import Path

import cv2


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import settings  # noqa: E402 - 允许直接运行嵌套脚本


def test_camera(index=0):
    """读取指定 ``/dev/videoN`` 并将快照写入 ``runtime_output``。"""

    cap = cv2.VideoCapture(index, cv2.CAP_V4L2)
    if not cap.isOpened():
        print(f"[ERROR] 无法打开相机 /dev/video{index}")
        return False

    # 诊断脚本沿用原有 640x480 快速检查参数，不代表主程序分辨率。
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    ok, frame = cap.read()
    if not ok or frame is None:
        cap.release()
        print("[ERROR] 相机已打开，但读取帧失败")
        return False

    print(
        f"[OK] 相机 /dev/video{index} 正常，"
        f"实际帧尺寸：{frame.shape[1]}x{frame.shape[0]}"
    )
    output_path = settings.runtime_output_path("test_snapshot.jpg")
    cv2.imwrite(str(output_path), frame)
    print(f"[OK] 已保存快照: {output_path}")
    cap.release()
    return True


if __name__ == "__main__":
    camera_index = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    test_camera(camera_index)
