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

def measure1(ser, ina, roi, debug=False,transRatio=1):
    frame = ofun.get_frame()
    ratio, warped = ofun.get_pixelLengthRatio(frame, roi, debug=debug,transRatio=transRatio)
    distance = ofun.getDistance(ratio)
    sfun.set_distance(ser, distance)
    SideLengthList1, warped1 = msdFun.detect_squares(frame,roi, debug=debug, radio=2)
    min_side_length1 = min(SideLengthList1) if SideLengthList1 else 0
    print(f"Detected square side lengths1: {SideLengthList1}")
    #SideLengthList2, warped2 = msdFun3.detect_squaresV3(frame,roi, debug=debug, radio=2)
    #min_side_length2 = min(SideLengthList2) if SideLengthList2 else 0
    #print(f"Detected square side lengths2: {SideLengthList2}")
    #min_side_length=min(min_side_length1, min_side_length2)
    print(f"Result: {min_side_length1}")
    sfun.set_edgelength(ser, (min_side_length1+3)/10)
    ifun.handleI2C(ser,ina)
    return

def measure2(ser, ina, roi, debug=False,transRatio=1):
    frame = ofun.get_frame()
    ratio, warped = ofun.get_pixelLengthRatio(frame, roi, debug=debug,transRatio=transRatio)
    distance = ofun.getDistance(ratio)
    sfun.set_distance(ser, distance)
    SideLengthList1, warped1 = msdFun3.detect_squaresV3(frame,roi, debug=debug, radio=2)
    min_side_length1 = min(SideLengthList1) if SideLengthList1 else 0
    print(f"Detected square side lengths1: {SideLengthList1}")
    #SideLengthList2, warped2 = msdFun3.detect_squaresV3(frame,roi, debug=debug, radio=2)
    #min_side_length2 = min(SideLengthList2) if SideLengthList2 else 0
    #print(f"Detected square side lengths2: {SideLengthList2}")
    #min_side_length=min(min_side_length1, min_side_length2)
    print(f"Result: {min_side_length1}")
    sfun.set_edgelength(ser, (min_side_length1+3)/10)
    ifun.handleI2C(ser,ina)
    return