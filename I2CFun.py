"""INA219 初始化、采样及串口屏功率数据刷新。"""

import time

import serialFun as display
from config import settings
from third_party.DFRobot_INA219 import INA219


max_power_val = 0


def handleI2C(ser, ina):
    """读取一次 INA219 数据并更新串口屏。

    Args:
        ser: 已打开的串口对象。
        ina: 已初始化的 DFRobot ``INA219`` 对象。

    Notes:
        函数包含两次 0.5 秒休眠，以保持原装置的刷新节奏；调用会阻塞约一秒。
    """

    global max_power_val

    current_ma = ina.get_current_mA()
    voltage_v = ina.get_bus_voltage_V()
    power_mw = ina.get_power_mW()

    if power_mw > max_power_val:
        max_power_val = power_mw

    time.sleep(0.5)
    display.set_current(ser, current_ma)
    display.set_voltage(ser, voltage_v)
    display.set_power(ser, power_mw)
    display.set_max_power(ser, max_power_val)
    time.sleep(0.5)


def InitI2C():
    """初始化 I2C-1 上地址为 0x45 的 INA219。

    Returns:
        初始化并完成线性校准的 ``INA219`` 对象。

    Notes:
        驱动探测失败时会每两秒重试一次；未连接设备时此函数会持续阻塞。
        校准值 ``1000, 1000`` 完全沿用原项目，来源未在仓库中记录。
    """

    ina = INA219(settings.I2C_BUS, settings.INA219_I2C_ADDRESS)
    while not ina.begin():
        time.sleep(2)
    ina.linear_cal(
        settings.INA219_CALIBRATION_READING_MA,
        settings.INA219_CALIBRATION_REFERENCE_MA,
    )
    return ina
