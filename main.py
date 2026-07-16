import cv2
import numpy as np
import time
import sys
import serialFun as sfun
import I2CFun as ifun
import opencvFun as ofun
import measureFun1 as mfun1
import measureFun2 as mfun2
import measureFun3 as mfun3
import measureFun4 as mfun4
import os
import fh3tf as fh3Fun


def handle_data(data, ser, ina, roi,interpreter,transRatio=1):
    """解析串口屏按键事件"""
    hex_str = data.hex().upper()
    if hex_str == "0101FF":  # 模式1按键
        mfun1.measure1(ser, ina, roi, debug=False,transRatio=2)
    elif hex_str == "0102FF":  # 模式2按键
        mfun2.measure1(ser,ina,roi,transRatio=3)
    elif hex_str == "0103FF":  # 模式3按键
        mfun3.measure2(ser,ina,roi,interpreter,transRatio=transRatio)
    elif hex_str == "0104FF":  # 模式4按键
        mfun4.measure1(ser,ina,roi,transRatio=transRatio)
    elif hex_str == "0105FF":  # 模式4按键
        mfun2.measure2(ser,ina,roi,transRatio=transRatio)
    elif hex_str == "0106FF":  # 模式4按键
        mfun4.measure2(ser,ina,roi,transRatio=transRatio)




def main():
    os.chdir(sys.path[0])
    ofun.InitCamera()
    # roi=(730, 240, 500, 470)#(250,120,150,180)#(830, 340, 300, 370)
    roi=(730, 240, 500, 490)
    ser=sfun.open_serial_port()
    ina=ifun.InitI2C()
    transRatio=2
    interpreter=fh3Fun.load_model("mnist_cnn_quant.tflite")
    #roi=(830, 340, 300, 370)
    print("开始主函数")
    while True:
        try:
            msg = sfun.ReadSerialInfo(ser)
            while msg is None:
                ifun.handleI2C(ser,ina)
                msg = sfun.ReadSerialInfo(ser)
                time.sleep(0.1)
            print(msg.hex().upper())
            handle_data(msg, ser, ina, roi,interpreter,transRatio)
        except Exception as e:
            print(f"Error handling data: {e}")


if __name__ == "__main__":
    main()
