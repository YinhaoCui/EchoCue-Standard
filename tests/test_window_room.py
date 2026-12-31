"""How far the Listen window can grow around its panels for Context."""

import unittest

from glass_desktop import room_limits


class WindowRoomTests(unittest.TestCase):
    def test_room_around_the_window_reaches_the_desktop_edges(self):
        left, right = (-1920, 0, 0, 1040), (0, 0, 2560, 1400)
        main = (100, 50, 1100, 850)
        self.assertEqual(room_limits(main, [(right, 96)]), (100, 50, 1460, 550))
        self.assertEqual(room_limits(main, [(left, 96), (right, 96)]), (2020, 50, 1460, 550))
        # Mixed scales: stay on the monitor that holds the window.
        self.assertEqual(room_limits(main, [(left, 144), (right, 96)]), (100, 50, 1460, 550))
        self.assertEqual(room_limits((-50, -20, 900, 700), [(right, 96)])[:2], (0, 0))
