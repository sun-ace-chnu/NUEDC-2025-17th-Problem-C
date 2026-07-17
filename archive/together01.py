"""整理前的早期整合原型，仅供历史对照，不参与当前主程序。"""

import sys
import time
from pathlib import Path

import serial


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from third_party.DFRobot_INA219 import INA219  # noqa: E402

# 配置信息
SERIAL_PORT = "/dev/ttyAMA0"
BAUD_RATE = 115200
TIMEOUT = 1

# 初始化INA219传感器
ina = INA219(1, INA219.INA219_I2C_ADDRESS4)  # 对应硬件I2C地址
# 等待传感器初始化成功
while not ina.begin():
    time.sleep(2)
ina.linear_cal(1000,1000)
# 可根据实际情况进行线性校准
# ina.linear_cal(ina219_reading_mA, ext_meter_reading_mA)


def send_command(ser, cmd):
    """向陶晶驰串口屏发送指令"""
    try:
        full_cmd = cmd.encode('utf-8') + b'\xff\xff\xff'
        ser.write(full_cmd)
        print(f"发送指令: {cmd}")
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


# ---------------------- 模式测量函数 ----------------------
def measure_mode1(ser):
    """模式1：基本目标物测量"""
    distance = 10.5
    edge_length = 5.2
    cmd14 = f"t14.txt=\"{distance:.1f}\""
    send_command(ser, cmd14)
    time.sleep(0.1)
    cmd15 = f"t15.txt=\"{edge_length:.1f}\""
    send_command(ser, cmd15)

def measure_mode2(ser):
    """模式2：发挥目标物测量"""
    distance = 20.8
    edge_length = 8.3
    cmd14 = f"t14.txt=\"{distance}\""
    send_command(ser, cmd14)
    time.sleep(0.1)
    cmd15 = f"t15.txt=\"{edge_length}\""
    send_command(ser, cmd15)
    time.sleep(0.1)
    send_command(ser, "ref")

def measure_mode3(ser):
    """模式3：输入编号目标物测量"""
    target_id = 1001
    measure_result = 35.7
    send_command(ser, f"t13.txt=\"{target_id}\"")
    time.sleep(0.1)
    send_command(ser, f"t14.txt=\"{measure_result}\"")


def measure_mode4(ser):
    """模式4：水平转动目标物测量"""
    rotation_angle = 45.0
    measure_result = 60.2
    send_command(ser, f"t15.txt=\"{rotation_angle}\"")
    time.sleep(0.1)
    send_command(ser, f"t16.txt=\"{measure_result}\"")


def handle_data(data, ser):
    """解析串口屏按键事件"""
    hex_str = data.hex().upper()
    if hex_str == "0101FF":  # 模式1按键
        measure_mode1(ser)
    elif hex_str == "0102FF":  # 模式2按键
        measure_mode2(ser)
    elif hex_str == "0103FF":  # 模式3按键
        measure_mode3(ser)
    elif hex_str == "0104FF":  # 模式4按键
        measure_mode4(ser)


def main():
    """主循环：初始化串口 + 处理数据更新"""
    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=TIMEOUT)
        if not ser.is_open:
            print("串口打开失败")
            return
        print(f"串口已打开: {SERIAL_PORT}")

        max_power_val = 0  # 初始化最大功率记录

        while True:
            # 1. 处理串口屏按键事件
            if ser.in_waiting > 0:
                raw_data = ser.read(ser.in_waiting)
                handle_data(raw_data, ser)

            # 2. 从INA219获取实时数据
            current_val = ina.get_current_mA()
            voltage_val = ina.get_bus_voltage_V()
            power_val = ina.get_power_mW()

            # 3. 更新最大功率（如果当前功率更大）
            if power_val > max_power_val:
                max_power_val = power_val
            time.sleep(0.5)
            # 4. 发送数据到串口屏
            set_current(ser, current_val)
            set_voltage(ser, voltage_val)
            set_power(ser, power_val)
            set_max_power(ser, max_power_val)

            time.sleep(0.5)  # 调整采样间隔，避免数据刷新过快

    except Exception as e:
        print(f"运行错误: {e}")
    finally:
        if 'ser' in locals() and ser.is_open:
            ser.close()
            print("串口已关闭")


if __name__ == "__main__":
    main()
