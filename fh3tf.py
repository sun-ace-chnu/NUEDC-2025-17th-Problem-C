import tflite_runtime.interpreter as tflite
import numpy as np
import cv2
import pytesseract
from PIL import Image

def load_model(model_path):
    """
    加载TFLite模型并分配张量。
    这个函数应该在你的程序开始时只调用一次。

    Args:
        model_path (str): .tflite模型文件的路径。

    Returns:
        tflite.Interpreter: 加载好的模型解释器对象。
    """
    try:
        interpreter = tflite.Interpreter(model_path=model_path)
        interpreter.allocate_tensors()
        print("模型加载成功。")
        return interpreter
    except Exception as e:
        print(f"模型加载失败: {e}")
        return None


def predict_digit(interpreter, image):
    """
    使用预加载的模型对单张图片进行数字识别。

    Args:
        interpreter (tflite.Interpreter): 已经加载好的模型解释器。
        image (numpy.ndarray): 输入的图像，格式为OpenCV读取的BGR或灰度图。

    Returns:
        int: 预测出的数字 (0-9)。
        float: 预测的置信度。
        返回 (None, None) 如果发生错误。
    """
    if interpreter is None:
        print("错误：模型解释器未初始化。")
        return None, None

    # --- 1. 获取输入输出张量的详细信息 ---
    input_details = interpreter.get_input_details()[0]
    output_details = interpreter.get_output_details()[0]

    # --- 2. 预处理输入图像 ---
    # 检查图像是否已经是灰度图，如果不是，则转换
    if len(image.shape) == 3 and image.shape[2] == 3:
        image_gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        image_gray = image

    # 将图像大小调整为模型期望的28x28像素
    img_resized = cv2.resize(image_gray, (28, 28), interpolation=cv2.INTER_AREA)

    # 将图像数据从 [0, 255] 的范围转换为 [0.0, 1.0] 的浮点数
    img_float = img_resized.astype(np.float32) / 255.0

    # 获取量化参数
    input_scale, input_zero_point = input_details['quantization']

    # **关键步骤：将浮点图像数据量化为int8**
    img_quantized = (img_float / input_scale) + input_zero_point

    # 转换数据类型为模型输入的类型 (e.g., int8)
    input_data = img_quantized.astype(input_details['dtype'])

    # 为模型添加batch和channel维度，形状变为 (1, 28, 28, 1)
    # 注意：这里需要确保最终形状与 input_details['shape'] 匹配
    input_data = np.expand_dims(input_data, axis=0)
    if len(input_data.shape) == 3:
        input_data = np.expand_dims(input_data, axis=-1)

    # --- 3. 执行推理 ---
    interpreter.set_tensor(input_details['index'], input_data)
    interpreter.invoke()

    # --- 4. 获取并处理输出结果 ---
    output_data = interpreter.get_tensor(output_details['index'])
    predicted_digit = np.argmax(output_data)

    # 获取置信度（需要反量化）
    output_scale, output_zero_point = output_details['quantization']
    output_dequantized = (output_data.astype(np.float32) - output_zero_point) * output_scale
    confidence = float(np.max(output_dequantized))

    return int(predicted_digit), confidence, output_data


def orc_digit(image):
    gray_image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    gray_image = cv2.bitwise_not(gray_image)
    _, binary_image = cv2.threshold(gray_image, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    processed_image = cv2.medianBlur(binary_image, 3)
    try:
        custom_config = r'--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789'
        
        # 调用image_to_string函数进行识别
        text = pytesseract.image_to_string(processed_image, config=custom_config)
        text =text.strip()
        print(f"{text} type is {type(text)},length is {len(text)}")
        
        if text in ['0','1','2','3','4','5','6','7','8','9']:
            result=int(text)
        else:
            result=-1
        # --- 4. 输出结果 ---
        return result

    except pytesseract.TesseractNotFoundError:
        print("\n错误：Tesseract未安装或未在系统的PATH中。")
        print("请使用 'sudo apt-get install tesseract-ocr' 命令进行安装。")
    except Exception as e:
        print(f"OCR识别过程中发生错误: {e}")

# --- 主程序示例 ---
if __name__ == "__main__":
    # --- 配置你的文件路径 ---
    MODEL_PATH = 'mnist_cnn_quant.tflite'
    IMAGE_PATH = 'cleaned.jpg'  # 替换成你的图片文件名

    # 1. 在程序开始时加载一次模型
    mnist_interpreter = load_model(MODEL_PATH)

    # 2. 检查模型是否加载成功
    if mnist_interpreter:
        # 3. 加载你需要识别的图片
        image_to_predict = cv2.imread(IMAGE_PATH, cv2.IMREAD_GRAYSCALE)

        if image_to_predict is not None:
            # 4. 调用函数进行预测
            predicted_number, conf = predict_digit(mnist_interpreter, image_to_predict)

            if predicted_number is not None:
                print("\n--- 推理结果 ---")
                print(f"预测的数字是: {predicted_number}")
                print(f"置信度: {conf:.2f}")
        else:
            print(f"错误：无法加载图像 {IMAGE_PATH}")
