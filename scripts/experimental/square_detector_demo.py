"""从静态图片离线调用 V1/V3 多正方形检测器。"""

import argparse
import sys
from pathlib import Path

import cv2


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import multiSquareDectect as detector_v1  # noqa: E402
import multiSquareDectectV3 as detector_v3  # noqa: E402
from config import settings  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description="离线测试多正方形检测算法")
    parser.add_argument("image", help="包含 A4 参照物的输入图片")
    parser.add_argument("--version", choices=("v1", "v3"), default="v1")
    parser.add_argument("--ratio", type=int, default=1)
    parser.add_argument(
        "--roi",
        nargs=4,
        type=int,
        metavar=("X", "Y", "W", "H"),
        default=settings.DEFAULT_ROI,
    )
    parser.add_argument("--debug", action="store_true")
    args = parser.parse_args()

    frame = cv2.imread(args.image)
    if frame is None:
        raise SystemExit(f"无法读取图像: {args.image}")
    if args.version == "v1":
        lengths, warped = detector_v1.detect_squares(
            frame,
            tuple(args.roi),
            debug=args.debug,
            radio=args.ratio,
        )
    else:
        lengths, warped = detector_v3.detect_squaresV3(
            frame,
            tuple(args.roi),
            debug=args.debug,
            radio=args.ratio,
        )

    print(f"检测到的边长列表: {lengths}")
    if warped is not None:
        output = settings.runtime_output_path(f"square_detector_{args.version}.jpg")
        cv2.imwrite(str(output), warped)
        print(f"已保存: {output}")


if __name__ == "__main__":
    main()
