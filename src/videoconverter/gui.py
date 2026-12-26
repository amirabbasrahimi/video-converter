from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QDragEnterEvent, QDropEvent, QFont, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSlider,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from . import APP_NAME, __version__
from .core import VIDEO_EXTENSIONS, ConversionJob, EncodeSettings, format_bytes
from .worker import ConversionWorker

DARK_STYLE = """
QWidget { background: #171a21; color: #e8eaf0; font-size: 13px; }
QMainWindow { background: #171a21; }
QFrame#Panel { background: #202530; border: 1px solid #303846; border-radius: 12px; }
QLabel#Muted { color: #9aa4b2; }
QLabel#Title { font-size: 26px; font-weight: 700; color: #ffffff; }
QLabel#Section { font-size: 14px; font-weight: 650; color: #f3f5f8; }
QPushButton { background: #303948; border: 1px solid #414d60; border-radius: 8px; padding: 9px 15px; }
QPushButton:hover { background: #3a4658; }
QPushButton:disabled { color: #687384; background: #252b35; }
QPushButton#Primary { background: #6d5dfc; color: white; border: 0; font-weight: 700; padding: 13px 22px; }
QPushButton#Primary:hover { background: #8174ff; }
QPushButton#Primary:disabled { background: #3b3b58; color: #85839f; }
QLineEdit, QComboBox { background: #151922; border: 1px solid #3b4554; border-radius: 7px; padding: 8px; selection-background-color: #6d5dfc; }
QComboBox QAbstractItemView { background: #202530; selection-background-color: #5146bd; }
QTableWidget { background: #191e27; alternate-background-color: #1e2430; border: 1px solid #303846; border-radius: 8px; gridline-color: #2b3340; }
QHeaderView::section { background: #252c38; color: #aeb8c6; border: 0; padding: 9px; font-weight: 600; }
QTableWidget::item { padding: 7px; }
QTableWidget::item:selected { background: #34365b; }
QProgressBar { background: #141820; border: 0; border-radius: 5px; height: 9px; text-align: center; }
QProgressBar::chunk { background: #7a6cff; border-radius: 5px; }
QSlider::groove:horizontal { height: 5px; background: #394252; border-radius: 2px; }
QSlider::handle:horizontal { background: #8c80ff; width: 15px; margin: -5px 0; border-radius: 7px; }
"""


class QueueTable(QTableWidget):
    files_dropped = Signal(list)

    def __init__(self) -> None:
        super().__init__(0, 5)
        self.setHorizontalHeaderLabels(["Input video", "Size", "Output filename", "Status", "Progress"])
        self.setAcceptDrops(True)
        self.viewport().setAcceptDrops(True)
        self.setDragDropOverwriteMode(False)
        self.setAlternatingRowColors(True)
        self.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.setSelectionMode(QTableWidget.SelectionMode.ExtendedSelection)
        self.verticalHeader().setVisible(False)
        self.horizontalHeader().setStretchLastSection(False)
        self.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.setColumnWidth(1, 100)
        self.setColumnWidth(3, 110)
        self.setColumnWidth(4, 90)
        self.setMinimumHeight(250)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:
        paths = []
        for url in event.mimeData().urls():
            if url.isLocalFile():
                path = Path(url.toLocalFile())
                if path.is_file() and path.suffix.lower() in VIDEO_EXTENSIONS:
                    paths.append(path)
        if paths:
            self.files_dropped.emit(paths)
            event.acceptProposedAction()


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} — Video compression")
        self.resize(1080, 760)
        self.setMinimumSize(850, 650)
        self.jobs: list[ConversionJob] = []
        self.worker: ConversionWorker | None = None
        self.output_dir = Path.home() / "Videos" / APP_NAME
        self._build_ui()
        self._refresh_actions()

    def _build_ui(self) -> None:
        root = QWidget()
        layout = QVBoxLayout(root)
        layout.setContentsMargins(26, 22, 26, 22)
        layout.setSpacing(15)

        header = QHBoxLayout()
        titles = QVBoxLayout()
        title = QLabel(APP_NAME)
        title.setObjectName("Title")
        subtitle = QLabel("Compress videos to MP4. Keep control of quality, size and output names.")
        subtitle.setObjectName("Muted")
        titles.addWidget(title)
        titles.addWidget(subtitle)
        header.addLayout(titles)
        header.addStretch()
        version = QLabel(f"VERSION {__version__}")
        version.setObjectName("Muted")
        header.addWidget(version, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(header)

        queue_panel = QFrame()
        queue_panel.setObjectName("Panel")
        queue_layout = QVBoxLayout(queue_panel)
        queue_layout.setContentsMargins(16, 14, 16, 14)
        queue_head = QHBoxLayout()
        section = QLabel("Conversion queue")
        section.setObjectName("Section")
        self.queue_count = QLabel("0 videos")
        self.queue_count.setObjectName("Muted")
        queue_head.addWidget(section)
        queue_head.addStretch()
        queue_head.addWidget(self.queue_count)
        queue_layout.addLayout(queue_head)

        toolbar = QHBoxLayout()
        self.add_files_button = QPushButton("＋  Add videos")
        self.add_folder_button = QPushButton("Add folder")
        self.remove_button = QPushButton("Remove selected")
        self.clear_button = QPushButton("Clear queue")
        toolbar.addWidget(self.add_files_button)
        toolbar.addWidget(self.add_folder_button)
        toolbar.addStretch()
        toolbar.addWidget(self.remove_button)
        toolbar.addWidget(self.clear_button)
        queue_layout.addLayout(toolbar)

        self.table = QueueTable()
        self.table.files_dropped.connect(self.add_paths)
        queue_layout.addWidget(self.table)
        hint = QLabel("Tip: drag video files here. Double-click an output filename to rename it before conversion.")
        hint.setObjectName("Muted")
        queue_layout.addWidget(hint)
        layout.addWidget(queue_panel, 1)

        output_panel = QFrame()
        output_panel.setObjectName("Panel")
        output_layout = QVBoxLayout(output_panel)
        output_layout.setContentsMargins(16, 14, 16, 14)
        output_title = QLabel("Save to")
        output_title.setObjectName("Section")
        output_layout.addWidget(output_title)
        output_row = QHBoxLayout()
        self.output_edit = QLineEdit(str(self.output_dir))
        self.output_edit.setClearButtonEnabled(True)
        self.output_edit.setToolTip("Choose any existing folder where your user account has write permission.")
        self.browse_output_button = QPushButton("Browse…")
        self.browse_output_button.setToolTip("Open the native folder picker. Any writable folder on this computer can be selected.")
        output_row.addWidget(self.output_edit, 1)
        output_row.addWidget(self.browse_output_button)
        output_layout.addLayout(output_row)
        layout.addWidget(output_panel)

        settings_panel = QFrame()
        settings_panel.setObjectName("Panel")
        settings_layout = QVBoxLayout(settings_panel)
        settings_layout.setContentsMargins(16, 14, 16, 14)
        settings_title = QLabel("Compression settings")
        settings_title.setObjectName("Section")
        settings_layout.addWidget(settings_title)
        settings_row = QHBoxLayout()
        settings_row.addWidget(QLabel("Video codec"))
        self.codec_combo = QComboBox()
        self.codec_combo.addItem("H.264 · Best compatibility", "h264")
        self.codec_combo.addItem("H.265 / HEVC · Smaller files", "h265")
        self.codec_combo.setToolTip("H.264 is recommended for broad compatibility. H.265 can reduce file size but may not play on older devices.")
        settings_row.addWidget(self.codec_combo)
        settings_row.addSpacing(15)
        settings_row.addWidget(QLabel("Encoding speed"))
        self.preset_combo = QComboBox()
        self.preset_combo.addItems(["ultrafast", "veryfast", "fast", "medium", "slow", "slower"])
        self.preset_combo.setCurrentText("medium")
        self.preset_combo.setToolTip("Slower presets take longer but usually compress more efficiently. Medium is the recommended balance.")
        settings_row.addWidget(self.preset_combo)
        settings_row.addStretch()
        settings_layout.addLayout(settings_row)

        quality_row = QHBoxLayout()
        quality_row.addWidget(QLabel("Quality"))
        self.quality_slider = QSlider(Qt.Orientation.Horizontal)
        self.quality_slider.setRange(18, 30)
        self.quality_slider.setValue(23)
        self.quality_slider.setToolTip("CRF controls visual quality: lower values preserve more detail and create larger files. 23 is a balanced H.264 starting point.")
        self.quality_slider.setMaximumWidth(260)
        self.quality_label = QLabel("23 · Balanced")
        self.quality_label.setMinimumWidth(120)
        quality_row.addWidget(self.quality_slider)
        quality_row.addWidget(self.quality_label)
        quality_row.addStretch()
        settings_layout.addLayout(quality_row)
        note = QLabel("Lower CRF means higher quality and larger files. The recommended starting point is 23 for H.264.")
        note.setObjectName("Muted")
        settings_layout.addWidget(note)
        layout.addWidget(settings_panel)

        footer_panel = QFrame()
        footer_panel.setObjectName("Panel")
        footer_layout = QVBoxLayout(footer_panel)
        footer_layout.setContentsMargins(16, 13, 16, 13)
        progress_row = QHBoxLayout()
        self.status_label = QLabel("Ready — add videos to start.")
        self.status_label.setObjectName("Muted")
        self.progress_label = QLabel("0%")
        progress_row.addWidget(self.status_label, 1)
        progress_row.addWidget(self.progress_label)
        footer_layout.addLayout(progress_row)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        footer_layout.addWidget(self.progress_bar)
        action_row = QHBoxLayout()
        self.open_output_button = QPushButton("Open output folder")
        self.cancel_button = QPushButton("Cancel")
        self.start_button = QPushButton("Start compression  →")
        self.start_button.setObjectName("Primary")
        action_row.addWidget(self.open_output_button)
        action_row.addStretch()
        action_row.addWidget(self.cancel_button)
        action_row.addWidget(self.start_button)
        footer_layout.addLayout(action_row)
        layout.addWidget(footer_panel)
        self.setCentralWidget(root)

        self.add_files_button.clicked.connect(self.choose_files)
        self.add_folder_button.clicked.connect(self.choose_folder)
        self.remove_button.clicked.connect(self.remove_selected)
        self.clear_button.clicked.connect(self.clear_queue)
        self.browse_output_button.clicked.connect(self.choose_output)
        self.open_output_button.clicked.connect(self.open_output)
        self.start_button.clicked.connect(self.start_conversion)
        self.cancel_button.clicked.connect(self.cancel_conversion)
        self.quality_slider.valueChanged.connect(self.update_quality_label)
        self.codec_combo.currentIndexChanged.connect(self.update_codec_quality)
        self.table.itemChanged.connect(self.update_job_name)
        self.output_edit.textChanged.connect(self._refresh_actions)
        self.cancel_button.setEnabled(False)

    def choose_files(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(
            self, "Select video files", str(Path.home()),
            "Video files (*.3g2 *.3gp *.asf *.avi *.flv *.m2ts *.m4v *.mkv *.mov *.mp4 *.mpeg *.mpg *.mts *.ogv *.ts *.vob *.webm *.wmv);;All files (*)",
        )
        self.add_paths([Path(item) for item in files])

    def choose_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Choose a folder containing videos", str(Path.home()))
        if not folder:
            return
        paths = sorted(
            (path for path in Path(folder).iterdir() if path.is_file() and path.suffix.lower() in VIDEO_EXTENSIONS),
            key=lambda path: path.name.casefold(),
        )
        self.add_paths(paths)
        if not paths:
            QMessageBox.information(self, APP_NAME, "No supported video files were found in this folder.")

    def add_paths(self, paths: list[Path]) -> None:
        existing = {job.source.resolve() for job in self.jobs}
        added = 0
        for path in paths:
            path = Path(path).expanduser()
            if not path.is_file() or path.suffix.lower() not in VIDEO_EXTENSIONS:
                continue
            if path.resolve() in existing:
                continue
            self.jobs.append(ConversionJob(path))
            existing.add(path.resolve())
            row = self.table.rowCount()
            self.table.insertRow(row)
            input_item = QTableWidgetItem(path.name)
            input_item.setFlags(input_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(row, 0, input_item)
            size_item = QTableWidgetItem(format_bytes(path.stat().st_size))
            size_item.setFlags(size_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(row, 1, size_item)
            name_item = QTableWidgetItem(f"{path.stem}_compressed")
            name_item.setToolTip("Edit this filename before conversion. The .mp4 extension is added automatically.")
            self.table.setItem(row, 2, name_item)
            status_item = QTableWidgetItem("Queued")
            status_item.setFlags(status_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(row, 3, status_item)
            progress_item = QTableWidgetItem("0%")
            progress_item.setFlags(progress_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(row, 4, progress_item)
            self.table.item(row, 0).setToolTip(str(path))
            added += 1
        self.queue_count.setText(f"{len(self.jobs)} video(s)")
        if added:
            self.status_label.setText(f"Added {added} video(s) to the queue.")
        self._refresh_actions()

    def update_job_name(self, item: QTableWidgetItem) -> None:
        if item.column() != 2 or item.row() >= len(self.jobs):
            return
        job = self.jobs[item.row()]
        self.jobs[item.row()] = ConversionJob(job.source, item.text())

    def remove_selected(self) -> None:
        if self.worker and self.worker.isRunning():
            return
        rows = sorted({item.row() for item in self.table.selectedItems()}, reverse=True)
        for row in rows:
            self.table.removeRow(row)
            del self.jobs[row]
        self.queue_count.setText(f"{len(self.jobs)} video(s)")
        self._refresh_actions()

    def clear_queue(self) -> None:
        if self.worker and self.worker.isRunning():
            return
        self.jobs.clear()
        self.table.setRowCount(0)
        self.queue_count.setText("0 videos")
        self.progress_bar.setValue(0)
        self.progress_label.setText("0%")
        self.status_label.setText("Queue cleared.")
        self._refresh_actions()

    def choose_output(self) -> None:
        current = self.output_edit.text().strip() or str(Path.home())
        folder = QFileDialog.getExistingDirectory(self, "Choose output folder", current)
        if folder:
            self.output_edit.setText(folder)

    def update_quality_label(self, value: int) -> None:
        self.quality_label.setText(f"{value} · " + ("Higher quality" if value <= 20 else "Balanced" if value <= 25 else "Smaller files"))

    def update_codec_quality(self, _index: int) -> None:
        recommended = 28 if self.codec_combo.currentData() == "h265" else 23
        self.quality_slider.setValue(recommended)

    def _refresh_actions(self, _text: str = "") -> None:
        running = bool(self.worker and self.worker.isRunning())
        has_jobs = bool(self.jobs)
        self.start_button.setEnabled(has_jobs and not running and bool(self.output_edit.text().strip()))
        self.add_files_button.setEnabled(not running)
        self.add_folder_button.setEnabled(not running)
        self.remove_button.setEnabled(has_jobs and not running)
        self.clear_button.setEnabled(has_jobs and not running)
        self.browse_output_button.setEnabled(not running)
        self.output_edit.setEnabled(not running)
        self.codec_combo.setEnabled(not running)
        self.preset_combo.setEnabled(not running)
        self.quality_slider.setEnabled(not running)
        self.table.setEnabled(not running)
        self.cancel_button.setEnabled(running)

    def start_conversion(self) -> None:
        if not self.jobs:
            return
        output_dir = Path(self.output_edit.text().strip()).expanduser()
        try:
            output_dir.mkdir(parents=True, exist_ok=True)
            if not output_dir.is_dir():
                raise NotADirectoryError(output_dir)
        except OSError as exc:
            QMessageBox.critical(self, APP_NAME, f"Cannot use output folder:\n{exc}")
            return
        settings = EncodeSettings(
            codec=str(self.codec_combo.currentData()),
            quality=self.quality_slider.value(),
            preset=self.preset_combo.currentText(),
        )
        self.progress_bar.setValue(0)
        self.progress_label.setText("0%")
        self.status_label.setText("Preparing conversion…")
        self.worker = ConversionWorker(list(self.jobs), output_dir, settings)
        self.worker.file_started.connect(self.on_file_started)
        self.worker.progress_changed.connect(self.on_file_progress)
        self.worker.file_finished.connect(self.on_file_finished)
        self.worker.file_failed.connect(self.on_file_failed)
        self.worker.batch_finished.connect(self.on_batch_finished)
        self.worker.finished.connect(self._refresh_actions)
        self.worker.start()
        self._refresh_actions()

    def on_file_started(self, index: int, output_name: str) -> None:
        self.table.item(index, 3).setText("Converting")
        self.status_label.setText(f"Converting {index + 1}/{len(self.jobs)} · {output_name}")

    def on_file_progress(self, index: int, percent: int) -> None:
        self.table.item(index, 4).setText(f"{percent}%")
        total = len(self.jobs)
        overall = round((index * 100 + percent) / total)
        self.progress_bar.setValue(overall)
        self.progress_label.setText(f"{overall}%")

    def on_file_finished(self, index: int, output_path: str, before: int, after: int) -> None:
        self.table.item(index, 3).setText("Completed")
        self.table.item(index, 4).setText("100%")
        saved = (1 - after / before) * 100 if before else 0
        self.status_label.setText(f"Saved {Path(output_path).name} · {saved:.1f}% size change")

    def on_file_failed(self, index: int, error: str) -> None:
        if index < 0:
            self.status_label.setText(error[:180])
            QMessageBox.critical(self, APP_NAME, error)
            return
        self.table.item(index, 3).setText("Failed")
        self.table.item(index, 3).setToolTip(error)
        self.status_label.setText(f"Failed: {self.jobs[index].source.name}")

    def on_batch_finished(self, cancelled: bool) -> None:
        if cancelled:
            for row in range(self.table.rowCount()):
                if self.table.item(row, 3).text() == "Converting":
                    self.table.item(row, 3).setText("Cancelled")
            self.status_label.setText("Conversion cancelled. Completed outputs were kept.")
        else:
            completed = sum(
                1 for row in range(self.table.rowCount())
                if self.table.item(row, 3).text() == "Completed"
            )
            self.status_label.setText(f"Finished · {completed}/{len(self.jobs)} video(s) converted.")
        if not cancelled and all(
            self.table.item(row, 3).text() == "Completed" for row in range(self.table.rowCount())
        ):
            self.progress_bar.setValue(100)
            self.progress_label.setText("100%")
        self._refresh_actions()

    def cancel_conversion(self) -> None:
        if self.worker and self.worker.isRunning():
            self.status_label.setText("Stopping after the current FFmpeg process exits…")
            self.worker.cancel()
            self.cancel_button.setEnabled(False)

    def open_output(self) -> None:
        folder = Path(self.output_edit.text().strip()).expanduser()
        try:
            folder.mkdir(parents=True, exist_ok=True)
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder))):
                raise OSError("The system could not open the selected folder.")
        except OSError as exc:
            QMessageBox.critical(self, APP_NAME, f"Cannot open output folder:\n{exc}")

    def closeEvent(self, event) -> None:
        if self.worker and self.worker.isRunning():
            answer = QMessageBox.question(
                self, APP_NAME, "A conversion is running. Cancel it and close the app?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
            self.worker.cancel()
            if not self.worker.wait(5000):
                QMessageBox.warning(self, APP_NAME, "FFmpeg is still stopping. Please close the app again in a moment.")
                event.ignore()
                return
        event.accept()


def main() -> None:
    smoke_test = "--smoke-test" in sys.argv[1:]
    app = QApplication([sys.argv[0]])
    app.setApplicationName(APP_NAME)
    app.setOrganizationName("Amir Abbas Rahimi")
    app.setStyle("Fusion")
    app.setStyleSheet(DARK_STYLE)
    app.setFont(QFont("Inter", 10))
    bundle_root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))
    icon_path = bundle_root / "assets" / "app.ico"
    if icon_path.is_file():
        app.setWindowIcon(QIcon(str(icon_path)))
    window = MainWindow()
    if smoke_test:
        if app.windowIcon().isNull():
            raise RuntimeError("The native desktop application icon could not be loaded.")
        if window.start_button.isEnabled():
            raise RuntimeError("The desktop GUI should start with an empty conversion queue.")
        if not window.windowTitle().startswith(APP_NAME):
            raise RuntimeError("The desktop window title is incorrect.")
        window.close()
        app.processEvents()
        return
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
