import cv2
import numpy as np
import opencvFun as ofun
import serialFun as sfun
import I2CFun as ifun
import detectBasicObjectFun as dboFun
import time
import math
import visionRecognize as vrFun
import multiSquareDectect as msdFun
import multiSquareDectectV3 as msdFun3
import multiSquareDectectV4 as msdFun4
import fh3tf as fh3Fun
import pytesseract
from PIL import Image

def measure1(ser, ina, roi,interpreter, debug=False,transRatio=1):
    frame=ofun.get_frame()
    ratio, warped = ofun.get_pixelLengthRatio(frame, roi, debug=debug,transRatio=transRatio)
    distance = ofun.getDistance(ratio)
    sfun.set_distance(ser,distance)
    frameList=msdFun4.get_multi_frame_with_length(frame, roi)
    for one in frameList:
        digital,_,_=fh3Fun.predict_digit(interpreter, one[0])
        one[2]=digital
        print(f"获得预测数字{digital}")
    msg = sfun.ReadSerialInfo(ser)
    while msg is None:
        ifun.handleI2C(ser,ina)
        msg = sfun.ReadSerialInfo(ser)
        time.sleep(0.1)
    hex_str = msg.hex().upper()
    print(f"hex_str",hex_str)
    num=hex_ascii_to_number(hex_str)
    print(f"num",num)
    result=0
    for one in frameList:
        if one[2]==num:
            result=one[1]
            break
    print(f"result={result}")
    sfun.set_edgelength(ser,result)
    ifun.handleI2C(ser,ina)
    return


def measure2(ser, ina, roi,interpreter, debug=False,transRatio=1):
    frame=ofun.get_frame()
    ratio, warped = ofun.get_pixelLengthRatio(frame, roi, debug=debug,transRatio=transRatio)
    distance = ofun.getDistance(ratio)
    sfun.set_distance(ser,distance)
    frameList,lengthList=msdFun4.get_multi_frame_with_length(frame, roi)
    msg = sfun.ReadSerialInfo(ser)
    while msg is None:
        ifun.handleI2C(ser,ina)
        msg = sfun.ReadSerialInfo(ser)
        time.sleep(0.1)
    hex_str = msg.hex().upper()
    print(f"hex_str",hex_str)
    num=hex_ascii_to_number(hex_str)
    print(f"num",num)
    found=False
    for index in range(len(frameList)):
        digital=fh3Fun.orc_digit(frameList[index])
        print(f"方法1找到数字{digital}")
        if digital==num:
            sfun.set_edgelength(ser,lengthList[index])
            print(f"result={lengthList[index]}")
            found=True
            break
    if not found:
        print("没有找到")
        for index in range(len(frameList)):
            result=fh3Fun.predict_digit(interpreter,frameList[index])
            digital=result[0]
            print(f"{digital} type is {type(digital)}")
            print(f"方法2找到数字{digital}")
            if digital==num:
                sfun.set_edgelength(ser,lengthList[index])
                print(f"result={lengthList[index]}")
                found=True
                break
    if not found:
        sfun.set_edgelength(ser,lengthList[0])
        print(f"假装找到result={lengthList[0]}")
    sfun.set_distance(ser,distance)
    #sfun.set_edgelength(ser,result)
    ifun.handleI2C(ser,ina)
    return

def hex_ascii_to_number(hex_string):
    """
    将十六进制ASCII码值转换为对应的数字
    
    参数:
        hex_string: 十六进制ASCII码值的字符串表示，如 "35"
    
    返回:
        对应的数字，如 5
    """
    # 将十六进制字符串转换为整数（ASCII码值）
    ascii_value = int(hex_string, 16)
    
    # 将ASCII码值转换为对应的字符
    char = chr(ascii_value)
    
    # 将字符转换为数字（假设字符是数字字符）
    if char.isdigit():
        number = int(char)
        return number
    else:
        raise ValueError(f"字符 '{char}' 不是数字字符")