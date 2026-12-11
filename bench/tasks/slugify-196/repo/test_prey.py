"""test_prey.py —— 外来猎物回归测试（真实开源项目的真实 bug）

出处：un33k/python-slugify 修复提交 bc388221e3（issue #196）里的回归测试，
因网络窗口关闭，按该 commit 的 diff 忠实重建——断言原样未动。
带病源码 = 父提交 fee5aa338d（bug 活着的版本）。

病症：max_length=True 时 bool 是 int 子类，静默把 slug 截断成 1 个字符；
     separator 传非 str 同样不报错。
契约：参数类型不对就该 TypeError——拒绝比静默胡来好。
"""

import unittest

from slugify import slugify


class TestMaxLengthValidation(unittest.TestCase):

    def test_max_length_rejects_bool(self):
        with self.assertRaises(TypeError):
            slugify("Hello World", max_length=True)
        with self.assertRaises(TypeError):
            slugify("Hello World", max_length=1.5)
        with self.assertRaises(TypeError):
            slugify("Hello", separator=None)
        self.assertEqual(slugify("Hello World", max_length=5), "hello")
