import unittest
from desktop_backdrop import backdrop_parameters, blur_mix


class DesktopBackdropTests(unittest.TestCase):
    def test_only_visible_frost_surfaces_are_scaled_not_hit_test_gaps(self):
        layout = dict(view='listen', frost=80, frost_rects=[[10, 20, 200, 100, 8]], rects=[[0, 0, 1000, 1000, 0]])
        self.assertEqual(backdrop_parameters(layout, 1.5), (80, [15, 30, 300, 150, 12]))
        layout['view'] = 'settings'
        self.assertEqual(backdrop_parameters(layout, 1.5), (0, []))

    def test_invalid_strength_and_rectangles_cannot_reach_compositor(self):
        for amount in (-1, 101, float('nan'), float('inf'), 'bad', None):
            self.assertEqual(backdrop_parameters(dict(view='listen', frost=amount), 1), (0, []))
        self.assertEqual(
            backdrop_parameters(dict(view='listen', frost=25, frost_rects=[[0, 0, float('nan'), 10, 0]]), 1), (25, [])
        )

    def test_blur_slider_changes_the_look_gradually(self):
        self.assertEqual([blur_mix(n) for n in (0, 25, 50, 75, 100)], [(0, 0), (0.5, 0), (1, 0), (1, 20), (1, 40)])
        self.assertLess(blur_mix(1)[0], 0.05)  # no jump to a full blur at the first step

    def test_transparency_does_not_change_blur_parameters(self):
        layout = dict(view='listen', frost=40, frost_rects=[[0, 0, 100, 100, 0]], transparency=1)
        expected = backdrop_parameters(layout, 1)
        layout['transparency'] = 99
        self.assertEqual(backdrop_parameters(layout, 1), expected)
