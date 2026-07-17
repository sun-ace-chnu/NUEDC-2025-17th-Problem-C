"""陶晶驰串口屏通信协议封装。"""

import serial

from config import settings


def send_command(ser, command):
    """发送一条文本指令，并追加串口屏要求的三个 ``0xFF`` 结束字节。"""

    try:
        full_command = command.encode("utf-8") + b"\xff\xff\xff"
        ser.write(full_command)
    except Exception as exc:
        print(f"串口屏指令发送失败: {exc}")


def _set_text(ser, component, text):
    send_command(ser, f'{component}.txt="{text}"')


def set_current(ser, value):
    """更新直流电流控件 t2，单位为 mA。"""

    _set_text(ser, settings.DISPLAY_COMPONENTS["current"], f"{value:.1f} mA")


def set_voltage(ser, value):
    """更新直流电压控件 t4，单位为 V。"""

    _set_text(ser, settings.DISPLAY_COMPONENTS["voltage"], f"{value:.2f} V")


def set_power(ser, value):
    """更新实时功率控件 t6，单位为 mW。"""

    _set_text(ser, settings.DISPLAY_COMPONENTS["power"], f"{value:.1f} mW")


def set_max_power(ser, value):
    """更新最大功率控件 t8，单位为 mW。"""

    _set_text(ser, settings.DISPLAY_COMPONENTS["max_power"], f"{value:.1f} mW")


def set_object_info(ser, info):
    """更新目标类型控件 t16。"""

    _set_text(ser, settings.DISPLAY_COMPONENTS["object_info"], info)


def set_distance(ser, value):
    """更新距离控件 t14，单位为 cm。"""

    _set_text(ser, settings.DISPLAY_COMPONENTS["distance"], f"{value:.1f} cm")


def set_edgelength(ser, value):
    """更新边长控件 t15，单位为 cm。"""

    _set_text(ser, settings.DISPLAY_COMPONENTS["edge_length"], f"{value:.1f} cm")


def set_edgelengthString(ser, value):
    """向边长控件 t15 写入逗号分隔的多个边长，单位为 cm。"""

    _set_text(ser, settings.DISPLAY_COMPONENTS["edge_length"], f"{value} cm")


def open_serial_port(
    port=settings.SERIAL_PORT,
    baud_rate=settings.SERIAL_BAUD_RATE,
    timeout=settings.SERIAL_TIMEOUT_SECONDS,
):
    """打开树莓派串口屏连接。

    默认设备为 ``/dev/ttyAMA0``，Windows 环境不应替换项目默认值来伪造验证。
    """

    ser = serial.Serial(port, baud_rate, timeout=timeout)
    if not ser.is_open:
        print("串口打开失败")
        return None
    print(f"串口已打开: {port}")
    return ser


def ReadSerialInfo(ser, isDebug=False):
    """读取串口缓冲区中当前可用的全部字节，无数据时返回 ``None``。"""

    if not ser.isOpen():
        print("串口屏未打开")
        return None
    try:
        if ser.in_waiting > 0:
            raw_data = ser.read(ser.in_waiting)
            if isDebug:
                print(f"串口接收: {raw_data.hex().upper()}")
            return raw_data
    except KeyboardInterrupt:
        return None
    return None
