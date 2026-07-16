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
import persTransFun as ptFun


# def measure1(ser, ina, roi, debug=False,transRatio=1):
#     frame = ofun.get_frame()
#     #_,frameA4=ptFun.detect_rotated_a4(frame,roi,debug=debug,radio=transRatio)
#  # 保存调试图像
#     #cv2.imwrite("frameA4.jpg",frameA4)
#     SideLengthList1, warped1 = msdFun.detect_squares(frame, roi, debug=debug, radio=transRatio)
#     sortedList=sorted(SideLengthList1)
#     newList=[f"{(i+3)/10:.1f}" for i in sortedList]
#     result = ",".join([f"{((i+3)/10):.1f}".rstrip('0').rstrip('.') for i in sortedList])
#     print(f"m4.m1:{result}")
#     sfun.set_edgelengthString(ser, result)
#     ifun.handleI2C(ser,ina)
#     return
# +++ 将上面的辅助函数放在这里，或者放在一个单独的工具文件中导入 +++
def group_and_average(sorted_numbers, threshold):
    if not sorted_numbers:
        return []
    averaged_list = []
    current_group = [sorted_numbers[0]]
    for i in range(1, len(sorted_numbers)):
        num = sorted_numbers[i]
        if num - current_group[0] <= threshold:
            current_group.append(num)
        else:
            averaged_list.append(np.mean(current_group))
            current_group = [num]
    if current_group:
        averaged_list.append(np.mean(current_group))
    return averaged_list


def measure1(ser, ina, roi, debug=False, transRatio=1):
    frame = ofun.get_frame()
    # _,frameA4=ptFun.detect_rotated_a4(frame,roi,debug=debug,radio=transRatio)
    # cv2.imwrite("frameA4.jpg",frameA4)
    SideLengthList1, warped1 = msdFun.detect_squares(frame, roi, debug=debug, radio=transRatio)
    sortedList = sorted(SideLengthList1)

    # --- 这里是核心修改 ---
    # 1. 对排序后的列表进行分组和平均值计算
    threshold = 5  # 定义分组的阈值
    averagedList = group_and_average(sortedList, threshold)
    # --- 修改结束 ---

    # 2. 使用新的 averagedList 来生成 newList 和 result
    # 注意：现在是对平均值后的列表进行后续操作
    newList = [f"{(i+3)/10:.1f}" for i in averagedList]
    result = ",".join([f"{((i+3)/10):.1f}".rstrip('0').rstrip('.') for i in averagedList])
    
    # 打印结果时可以加上标识，方便调试
    print(f"m4.m1 (Original Sorted): {sortedList}")
    print(f"m4.m1 (Averaged Result): {result}")
    
    sfun.set_edgelengthString(ser, result)
    ifun.handleI2C(ser, ina)
    return


def measure2(ser, ina, roi, debug=False,transRatio=1):
    frame = ofun.get_frame()
    SideLengthList1, warped1 = msdFun3.detect_squaresV3(frame,roi, debug=debug, radio=transRatio)
    sortedList=sorted(SideLengthList1)
    # result = ",".join([f"{((i+3)/10):.1f}".rstrip('0').rstrip('.') for i in sortedList])
    # print(f"m4.m2:{result}")
    # sfun.set_edgelengthString(ser, result)
    # ifun.handleI2C(ser,ina)
    # return
    # --- 这里是核心修改 ---
    # 1. 对排序后的列表进行分组和平均值计算
    threshold = 5  # 定义分组的阈值
    averagedList = group_and_average(sortedList, threshold)
    # --- 修改结束 ---

    # 2. 使用新的 averagedList 来生成 newList 和 result
    # 注意：现在是对平均值后的列表进行后续操作
    newList = [f"{(i+3)/10:.1f}" for i in averagedList]
    result = ",".join([f"{((i+3)/10):.1f}".rstrip('0').rstrip('.') for i in averagedList])
    
    # 打印结果时可以加上标识，方便调试
    print(f"m4.m1 (Original Sorted): {sortedList}")
    print(f"m4.m1 (Averaged Result): {result}")
    
    sfun.set_edgelengthString(ser, result)
    ifun.handleI2C(ser, ina)
    return