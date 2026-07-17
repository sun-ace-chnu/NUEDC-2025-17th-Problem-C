"""数字识别：TFLite 量化模型推理与 Tesseract OCR 备用方案。"""

import cv2
import numpy as np
import pytesseract

try:
    import tflite_runtime.interpreter as tflite
except ModuleNotFoundError:
    # Windows 静态审计或未安装匹配架构 wheel 时仍允许导入 OCR 辅助函数。
    tflite = None


def load_model(model_path):
    """加载 TFLite 模型并分配张量。

    Args:
        model_path: ``.tflite`` 文件路径；可传入字符串或 ``Path``。

    Returns:
        已分配张量的解释器；运行库缺失或加载失败时返回 ``None``。
    """

    if tflite is None:
        print(
            "未安装 tflite-runtime；请安装与树莓派架构和 Python 版本匹配的包。"
        )
        return None
    try:
        interpreter = tflite.Interpreter(model_path=str(model_path))
        interpreter.allocate_tensors()
        print("模型加载成功。")
        return interpreter
    except Exception as exc:
        print(f"模型加载失败: {exc}")
        return None


def predict_digit(interpreter, image):
    """使用 28x28 量化 TFLite 模型识别单个数字。

    输入图像会转为灰度、缩放至 28x28、归一化到 0～1，再依据模型张量中的
    scale/zero-point 量化。输出类别取 argmax，并按输出量化参数反量化置信度。

    Returns:
        ``(digit, confidence, raw_output)``；解释器未初始化时返回三个 ``None``。
    """

    if interpreter is None:
        print("错误：模型解释器未初始化。")
        return None, None, None

    input_details = interpreter.get_input_details()[0]
    output_details = interpreter.get_output_details()[0]

    if len(image.shape) == 3 and image.shape[2] == 3:
        image_gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        image_gray = image

    image_resized = cv2.resize(image_gray, (28, 28), interpolation=cv2.INTER_AREA)
    image_float = image_resized.astype(np.float32) / 255.0

    input_scale, input_zero_point = input_details["quantization"]
    image_quantized = (image_float / input_scale) + input_zero_point
    input_data = image_quantized.astype(input_details["dtype"])
    input_data = np.expand_dims(input_data, axis=0)
    if len(input_data.shape) == 3:
        input_data = np.expand_dims(input_data, axis=-1)

    interpreter.set_tensor(input_details["index"], input_data)
    interpreter.invoke()

    output_data = interpreter.get_tensor(output_details["index"])
    predicted_digit = int(np.argmax(output_data))
    output_scale, output_zero_point = output_details["quantization"]
    output_dequantized = (
        output_data.astype(np.float32) - output_zero_point
    ) * output_scale
    confidence = float(np.max(output_dequantized))
    return predicted_digit, confidence, output_data


def ocr_digit(image):
    """使用 Tesseract OCR 识别单个数字，失败或非单数字时返回 -1。"""

    gray_image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    gray_image = cv2.bitwise_not(gray_image)
    _, binary_image = cv2.threshold(
        gray_image,
        0,
        255,
        cv2.THRESH_BINARY + cv2.THRESH_OTSU,
    )
    processed_image = cv2.medianBlur(binary_image, 3)
    try:
        config = "--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789"
        text = pytesseract.image_to_string(processed_image, config=config).strip()
        print(f"{text} type is {type(text)}, length is {len(text)}")
        return int(text) if text in "0123456789" and len(text) == 1 else -1
    except pytesseract.TesseractNotFoundError:
        print("错误：未找到 Tesseract 可执行程序，请先安装 tesseract-ocr。")
    except Exception as exc:
        print(f"OCR 识别过程发生错误: {exc}")
    return -1


def orc_digit(image):
    """兼容原拼写的别名；新代码应调用 :func:`ocr_digit`。"""

    return ocr_digit(image)


if __name__ == "__main__":
    import argparse

    from config import settings

    parser = argparse.ArgumentParser(description="离线测试仓库中的数字 TFLite 模型")
    parser.add_argument("image", help="包含单个数字的图片路径")
    parser.add_argument("--model", default=str(settings.MODEL_PATH))
    args = parser.parse_args()

    model_interpreter = load_model(args.model)
    image_to_predict = cv2.imread(args.image, cv2.IMREAD_GRAYSCALE)
    if image_to_predict is None:
        raise SystemExit(f"无法读取图像: {args.image}")
    digit, confidence, _raw_output = predict_digit(
        model_interpreter,
        image_to_predict,
    )
    if digit is not None:
        print(f"预测数字: {digit}，反量化输出最大值: {confidence:.4f}")
