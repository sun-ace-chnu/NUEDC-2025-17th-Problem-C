import serial

def send_command(ser, cmd):
    """向陶晶驰串口屏发送指令"""
    try:
        full_cmd = cmd.encode('utf-8') + b'\xff\xff\xff'
        ser.write(full_cmd)
        #print(f"发送指令: {cmd}")
    except Exception as e:
        print(f"发送失败: {e}")


# ---------------------- 数据显示函数 ----------------------
def set_current(ser, value):
    """更新直流电流显示（对应控件 t2）"""
    cmd = f"t2.txt=\"{value:.1f} mA\""  # 增加单位显示
    send_command(ser, cmd)


def set_voltage(ser, value):
    """更新直流电压显示（对应控件 t4）"""
    cmd = f"t4.txt=\"{value:.2f} V\""   # 增加单位显示
    send_command(ser, cmd)

def set_power(ser, value):
    """更新功率P显示（对应控件 t6）"""
    cmd = f"t6.txt=\"{value:.1f} mW\""  # 增加单位显示
    send_command(ser, cmd)


def set_max_power(ser, value):
    """更新最大功率显示（对应控件 t8）"""
    cmd = f"t8.txt=\"{value:.1f} mW\""  # 增加单位显示
    send_command(ser, cmd)


def set_object_info(ser, info):
    """更新检测到的物体信息（对应控件 t16）"""
    cmd = f"t16.txt=\"{info}\""
    send_command(ser, cmd)


def set_distance(ser, value):
    """更新距离（对应控件 t14）"""
    cmd = f"t14.txt=\"{value:.1f} cm\""  # 增加单位显示
    send_command(ser, cmd)


def set_edgelength(ser, value):
    """更新边长（对应控件 t14）"""
    cmd = f"t15.txt=\"{value:.1f} cm\""  # 增加单位显示
    send_command(ser, cmd)


def set_edgelengthString(ser, value):
    """更新距离（对应控件 t14）"""
    cmd = f"t15.txt=\"{value} cm\""  # 增加单位显示
    send_command(ser, cmd)

def open_serial_port():
    """打开串口"""
    SERIAL_PORT = "/dev/ttyAMA0"
    BAUD_RATE = 115200
    TIMEOUT = 1
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=TIMEOUT)
    if not ser.is_open:
        print("串口打开失败")
        return None
    print(f"串口已打开: {SERIAL_PORT}")
    return ser


def ReadSerialInfo(ser, isDebug=False):
    # 读取串口屏数据,注意如果是多帧的话需要拼接
    if not ser.isOpen():
        print("Serial Screen Open Failed")
        return
    try:
        if ser.in_waiting > 0:
            raw_data = ser.read(ser.in_waiting)
            return raw_data
        else:
            return None
    except KeyboardInterrupt:
        return None
        #if ser != None:
        #    ser.close()
    return
