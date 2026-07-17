# -*- coding: utf-8 -*-

'''
 *@file setConfig.py
 *@brief How to configure parameters of the config register
 *@copyright   Copyright (c) 2010 DFRobot Co.Ltd (http://www.dfrobot.com)
 *@license     The MIT license (MIT)
 *@author [fengli](li.feng@dfrobot.com)
 *@version  V1.0
 *@date  2022-3-1
 *@url https://github.com/DFRobot/DFRobot_INA219
'''

"""DFRobot INA219 配置与连续读数诊断。

整理前的示例在模块导入时即访问 I2C；现将初始化移入 ``main``，避免静态分析
或普通导入时连接硬件。寄存器配置和校准数值保持不变。
"""

import sys
import time
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import settings  # noqa: E402
from third_party.DFRobot_INA219 import INA219  # noqa: E402


def main():
    """初始化 INA219 并持续打印分流电压、总线电压、电流和功率。"""

    ina = INA219(settings.I2C_BUS, settings.INA219_I2C_ADDRESS)
    while not ina.begin():
        time.sleep(2)

    ina.set_bus_RNG(ina.bus_vol_range_32V)
    ina.set_PGA(ina.PGA_bits_8)
    ina.set_bus_ADC(ina.adc_bits_12, ina.adc_sample_8)
    ina.set_shunt_ADC(ina.adc_bits_12, ina.adc_sample_8)
    ina.set_mode(ina.shunt_and_bus_vol_con)

    while True:
        time.sleep(1)
        print("Shunt Voltage : %.2f mV" % ina.get_shunt_voltage_mV())
        print("Bus Voltage   : %.3f V" % ina.get_bus_voltage_V())
        print("Current       : %.f mA" % ina.get_current_mA())
        print("Power         : %.f mW" % ina.get_power_mW())
        print()


if __name__ == "__main__":
    main()
