import os
import tempfile
import unittest
from pathlib import Path

from PySide6.QtWidgets import QApplication

from videoconverter.gui import MainWindow


class MainWindowSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.window = MainWindow()

    def tearDown(self):
        self.window.close()
        self.window.deleteLater()
        self.app.processEvents()

    def test_start_button_requires_queue_then_enables(self):
        self.assertFalse(self.window.start_button.isEnabled())
        with tempfile.TemporaryDirectory() as folder:
            video = Path(folder) / "holiday.mkv"
            video.write_bytes(b"test")
            self.window.add_paths([video])
            self.assertTrue(self.window.start_button.isEnabled())
            self.assertEqual(self.window.table.rowCount(), 1)
            self.assertFalse(self.window.table.item(0, 0).flags() & self.window.table.item(0, 0).flags().__class__.ItemIsEditable)
            self.assertTrue(self.window.table.item(0, 2).flags() & self.window.table.item(0, 2).flags().__class__.ItemIsEditable)

    def test_output_filename_is_editable_and_updates_job(self):
        with tempfile.TemporaryDirectory() as folder:
            video = Path(folder) / "holiday.mkv"
            video.write_bytes(b"test")
            self.window.add_paths([video])
            self.window.table.item(0, 2).setText("summer-trip")
            self.assertEqual(self.window.jobs[0].output_name, "summer-trip")

    def test_empty_output_folder_disables_start(self):
        with tempfile.TemporaryDirectory() as folder:
            video = Path(folder) / "holiday.mkv"
            video.write_bytes(b"test")
            self.window.add_paths([video])
            self.window.output_edit.clear()
            self.assertFalse(self.window.start_button.isEnabled())


if __name__ == "__main__":
    unittest.main()
