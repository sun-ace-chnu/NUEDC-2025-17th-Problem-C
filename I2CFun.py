import serialFun as sf
from DFRobot_INA219 import INA219
import time
max_power_val=0


def handleI2C(ser,ina):
    global max_power_val
    # 2. 从INA219获取实时数据
    current_val = ina.get_current_mA()
    voltage_val = ina.get_bus_voltage_V()
    power_val = ina.get_power_mW()

    # 3. 更新最大功率（如果当前功率更大）
    if power_val > max_power_val:
        max_power_val = power_val
    time.sleep(0.5)
    # 4. 发送数据到串口屏
    sf.set_current(ser, current_val)
    sf.set_voltage(ser, voltage_val)
    sf.set_power(ser, power_val)
    sf.set_max_power(ser, max_power_val)

    time.sleep(0.5)  # 调整采样间隔，避免数据


def ResetMaxPower():
    """重置最大功率值"""
    global max_power_val
    max_power_val = 0
    set_max_power(ser, max_power_val)  # 更新显示为0



def InitI2C():
    """初始化I2C设备"""
    # 初始化INA219传感器
    ina = INA219(1, INA219.INA219_I2C_ADDRESS4)  # 对应硬件I2C地址
    # 等待传感器初始化成功
    while not ina.begin():
        time.sleep(2)
    ina.linear_cal(1000, 1000)
    # 可根据实际情况进行线性校准
    # ina.linear_cal(ina219_reading_mA, ext_meter_reading_mA)
    return ina
