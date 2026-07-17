"""不访问摄像头、串口、I2C 或模型的纯函数测试。"""

import unittest

from measurement_utils import group_and_average, hex_ascii_to_number


class GroupAndAverageTests(unittest.TestCase):
    def test_empty_input(self):
        self.assertEqual(group_and_average([], threshold=5), [])

    def test_groups_against_first_value(self):
        values = group_and_average([10, 12, 17, 30], threshold=5)
        self.assertEqual(values, [11.0, 17.0, 30.0])


class HexAsciiTests(unittest.TestCase):
    def test_digit(self):
        self.assertEqual(hex_ascii_to_number("35"), 5)

    def test_rejects_non_digit(self):
        with self.assertRaises(ValueError):
            hex_ascii_to_number("41")

    def test_rejects_multi_byte_payload(self):
        with self.assertRaises(ValueError):
            hex_ascii_to_number("3132")


if __name__ == "__main__":
    unittest.main()
