"""데모 가게 테스트:  python3 test_app.py"""
import unittest

from app import menu_with_price
from menu import MENU


class MenuTest(unittest.TestCase):
    def test_all_items(self):
        self.assertEqual(len(menu_with_price()), len(MENU))

    def test_price_is_positive_int(self):
        for m in menu_with_price():
            self.assertIsInstance(m["price"], int)
            self.assertGreater(m["price"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
