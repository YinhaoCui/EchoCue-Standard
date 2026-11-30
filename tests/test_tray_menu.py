"""Tray hint text follows the app language."""

import unittest

from tray_menu import hint


class TrayHintTests(unittest.TestCase):
    def test_tray_hint_follows_the_language(self):
        self.assertIn('still running', hint({'language': 'en'}))
        self.assertIn('托盘', hint({'language': 'zh'}))
        self.assertIn('still running', hint(None))


if __name__ == '__main__':
    unittest.main()
