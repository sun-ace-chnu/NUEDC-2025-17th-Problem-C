"""不依赖摄像头、串口或 I2C 的测量辅助函数。"""

from collections.abc import Sequence


def group_and_average(
    sorted_numbers: Sequence[float], threshold: float
) -> list[float]:
    """合并数值接近的相邻测量值并返回各组平均值。

    Args:
        sorted_numbers: 已按升序排列的测量值。
        threshold: 当前值与本组首值允许的最大差值。

    Returns:
        每一组的算术平均值；输入为空时返回空列表。
    """

    if not sorted_numbers:
        return []

    averaged_values: list[float] = []
    current_group = [sorted_numbers[0]]
    for number in sorted_numbers[1:]:
        if number - current_group[0] <= threshold:
            current_group.append(number)
        else:
            averaged_values.append(sum(current_group) / len(current_group))
            current_group = [number]

    averaged_values.append(sum(current_group) / len(current_group))
    return averaged_values


def hex_ascii_to_number(hex_string: str) -> int:
    """将单个十六进制 ASCII 数字转换为 0～9。

    Args:
        hex_string: 串口返回的十六进制 ASCII 字符串，例如 ``"35"``。

    Raises:
        ValueError: 输入不是一个 ASCII 数字字符时抛出。
    """

    try:
        ascii_value = int(hex_string, 16)
        character = chr(ascii_value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"无效的十六进制 ASCII 数字: {hex_string!r}") from exc

    if not character.isascii() or not character.isdigit():
        raise ValueError(f"字符 {character!r} 不是 ASCII 数字字符")
    return int(character)
