"""A second launch finds the running copy and asks it to show its window."""

import threading
import unittest
import uuid

import single_instance


class SingleInstanceTests(unittest.TestCase):
    def setUp(self):
        self.app_id = 'EchoCue.Test.' + uuid.uuid4().hex  # never the real app's names

    def test_names_are_per_edition_and_per_session(self):
        self.assertEqual(
            single_instance.names('EchoCue.Desktop'), ('Local\\EchoCue.Desktop.Instance', 'Local\\EchoCue.Desktop.Show')
        )
        self.assertNotEqual(single_instance.names('EchoCue.Desktop'), single_instance.names('EchoCue-Standard.Desktop'))

    def test_second_copy_shows_the_first(self):
        first = single_instance.claim(self.app_id)
        self.assertTrue(first)
        self.assertIsNone(single_instance.claim(self.app_id))
        shown, stopped = threading.Event(), threading.Event()
        watcher = threading.Thread(target=single_instance.watch, args=(self.app_id, stopped, shown.set))
        watcher.start()
        try:
            self.assertTrue(single_instance.show_running(self.app_id))
            self.assertTrue(shown.wait(5))
        finally:
            stopped.set()
            watcher.join(5)
        self.assertFalse(watcher.is_alive())

    def test_a_launch_during_start_up_is_kept_until_the_window_watches(self):
        self.assertTrue(single_instance.claim(self.app_id))
        self.assertTrue(single_instance.show_running(self.app_id))
        shown, stopped = threading.Event(), threading.Event()

        def on_show():
            shown.set()
            stopped.set()

        single_instance.watch(self.app_id, stopped, on_show)
        self.assertTrue(shown.is_set())


if __name__ == '__main__':
    unittest.main()
