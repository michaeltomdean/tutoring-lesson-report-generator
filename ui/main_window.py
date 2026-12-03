
import sys
from pathlib import Path

from PySide6.QtCore import QMimeData, QStandardPaths, Qt
from PySide6.QtGui import QPixmap

from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QLineEdit,
    QFileDialog,
    QPlainTextEdit,
    QProgressBar,
    QTabWidget,
    QMessageBox,
    QComboBox,
    QCheckBox,
)

import config

from workers.task_worker import TaskWorker
from exporters.pdf_exporter import export_lesson_pdf
from services.report_format import report_editor_text


class ReportEditor(QPlainTextEdit):

    def createMimeDataFromSelection(self):
        mime_data = QMimeData()
        mime_data.setText(super().createMimeDataFromSelection().text())
        return mime_data


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.worker = None
        self.transcript_segments = []
        self.original_transcript = ""

        documents = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation)
        self.recording_directory = Path(documents) if documents and Path(documents).is_dir() else Path.home()
        self.pdf_directory = self.recording_directory if getattr(sys, "frozen", False) else config.OUTPUT_DIR

        self.setup_ui()
        self.apply_styles()

    def setup_ui(self):

        central = QWidget()
        self.setCentralWidget(central)

        root = QVBoxLayout(central)

        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(14)

        # Application header

        header = QHBoxLayout()

        if config.BUSINESS_LOGO_PATH.is_file():

            logo = QLabel()

            pixmap = QPixmap(
                str(config.BUSINESS_LOGO_PATH)
            )

            logo.setPixmap(
                pixmap.scaledToHeight(
                    config.LOGO_HEIGHT,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )

            header.addWidget(logo)

        heading = QVBoxLayout()

        title = QLabel(config.APPLICATION_DISPLAY_NAME)
        title.setObjectName("AppTitle")

        subtitle = QLabel(config.APPLICATION_DESCRIPTION)
        subtitle.setObjectName("Muted")

        heading.addWidget(title)
        heading.addWidget(subtitle)

        header.addLayout(heading)
        header.addStretch()

        self.status_label = QLabel("Ready")

        header.addWidget(self.status_label)

        root.addLayout(header)

        # Media selection

        root.addWidget(QLabel("Lesson recording"))

        file_row = QHBoxLayout()

        self.file_input = QLineEdit()

        self.file_input.setPlaceholderText(
            "Select an audio or video recording..."
        )

        browse_button = QPushButton("Browse")
        browse_button.clicked.connect(self.browse_file)

        file_row.addWidget(self.file_input)
        file_row.addWidget(browse_button)

        root.addLayout(file_row)

        # Transcription settings

        settings = QHBoxLayout()

        settings.addWidget(QLabel("Language"))

        self.language_combo = QComboBox()

        for label, code in config.SUPPORTED_LANGUAGES.items():
            self.language_combo.addItem(label, code)

        language_index = self.language_combo.findData(
            config.DEFAULT_LANGUAGE
        )

        if language_index >= 0:
            self.language_combo.setCurrentIndex(language_index)

        settings.addWidget(self.language_combo)

        self.diarization_checkbox = QCheckBox(
            "Identify speakers"
        )

        self.diarization_checkbox.setChecked(
            config.DIARIZATION_ENABLED
        )

        settings.addWidget(self.diarization_checkbox)
        settings.addStretch()

        root.addLayout(settings)

        names = QHBoxLayout()

        self.tutor_name_input = QLineEdit()
        self.tutee_name_input = QLineEdit()

        for label_text, field in (
            ("Tutor name", self.tutor_name_input),
            ("Tutee name", self.tutee_name_input),
        ):
            label = QLabel(label_text)
            label.setBuddy(field)
            field.setAccessibleName(label_text)
            field.setPlaceholderText("Required")
            names.addWidget(label)
            names.addWidget(field, 1)

        root.addLayout(names)

        # Report instructions

        root.addWidget(QLabel("Report instructions"))

        self.instruction_editor = QPlainTextEdit()

        self.instruction_editor.setPlainText(
            config.DEFAULT_REPORT_INSTRUCTION
        )

        self.instruction_editor.setMaximumHeight(180)

        root.addWidget(self.instruction_editor)

        # Action buttons

        actions = QHBoxLayout()

        self.transcribe_button = QPushButton(
            "Transcribe recording"
        )

        self.transcribe_button.clicked.connect(
            self.start_transcription
        )

        self.generate_button = QPushButton(
            "Generate report"
        )
        self.generate_button.setObjectName("PrimaryAction")

        self.generate_button.clicked.connect(
            self.generate_report
        )

        self.export_button = QPushButton("Export PDF")

        self.export_button.clicked.connect(
            self.save_pdf
        )

        self.export_button.setEnabled(False)

        actions.addWidget(self.transcribe_button)
        actions.addWidget(self.generate_button)
        actions.addWidget(self.export_button)

        root.addLayout(actions)

        # Progress

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)

        root.addWidget(self.progress_bar)

        # Transcript and report editors

        self.tabs = QTabWidget()

        self.transcript_editor = QPlainTextEdit()

        self.transcript_editor.setPlaceholderText(
            "The lesson transcript will appear here."
        )

        self.report_editor = ReportEditor()

        self.report_editor.setPlaceholderText(
            "The generated lesson report will appear here."
        )

        self.tabs.addTab(
            self.transcript_editor,
            "Transcript",
        )

        self.tabs.addTab(
            self.report_editor,
            "Lesson Report",
        )

        root.addWidget(self.tabs, 1)

        self.transcript_editor.textChanged.connect(
            self.update_export_state
        )

        self.report_editor.textChanged.connect(
            self.update_export_state
        )

    def apply_styles(self):

        self.setStyleSheet(f"""
            QWidget {{
                background: {config.BACKGROUND_COLOUR};
                color: {config.TEXT_COLOUR};
            }}

            QLabel#AppTitle {{
                font-size: 25px;
                font-weight: bold;
            }}

            QLabel#Muted {{
                color: {config.MUTED_TEXT_COLOUR};
            }}

            QLineEdit, QPlainTextEdit, QComboBox {{
                background: {config.INPUT_BACKGROUND_COLOUR};
                border: 1px solid {config.BORDER_COLOUR};
                border-radius: 6px;
                padding: 8px;
            }}

            QComboBox {{
                combobox-popup: 0;
            }}

            QComboBox QAbstractItemView {{
                background: {config.INPUT_BACKGROUND_COLOUR};
                color: {config.TEXT_COLOUR};
                border: 1px solid {config.BORDER_COLOUR};
                outline: none;
                selection-background-color: {config.SECONDARY_COLOUR};
                selection-color: {config.INPUT_BACKGROUND_COLOUR};
            }}

            QPushButton {{
                background: {config.INPUT_BACKGROUND_COLOUR};
                color: {config.TEXT_COLOUR};
                border: 1px solid {config.BORDER_COLOUR};
                border-radius: 6px;
                padding: 10px 16px;
                font-weight: bold;
            }}

            QPushButton:hover {{
                background: {config.BACKGROUND_COLOUR};
                border-color: {config.MUTED_TEXT_COLOUR};
            }}

            QPushButton:pressed {{
                background: {config.BORDER_COLOUR};
            }}

            QPushButton#PrimaryAction:enabled {{
                background: {config.SECONDARY_COLOUR};
                color: white;
                border-color: {config.SECONDARY_COLOUR};
            }}

            QPushButton#PrimaryAction:enabled:hover {{
                background: {config.TEXT_COLOUR};
            }}

            QPushButton#PrimaryAction:enabled:pressed {{
                background: {config.SECONDARY_COLOUR};
            }}

            QPushButton:focus {{
                border-color: {config.PRIMARY_COLOUR};
            }}

            QPushButton#PrimaryAction:enabled:focus {{
                border-color: {config.ACCENT_COLOUR};
            }}

            QPushButton:disabled {{
                background: {config.BACKGROUND_COLOUR};
                color: {config.MUTED_TEXT_COLOUR};
                border-color: {config.BORDER_COLOUR};
            }}

            QProgressBar {{
                background: {config.INPUT_BACKGROUND_COLOUR};
                border: 1px solid {config.BORDER_COLOUR};
                border-radius: 5px;
                text-align: center;
            }}

            QProgressBar::chunk {{
                background: {config.PRIMARY_COLOUR};
            }}

            QTabWidget::pane {{
                border: 1px solid {config.BORDER_COLOUR};
            }}

            QTabBar::tab {{
                background: {config.BACKGROUND_COLOUR};
                color: {config.MUTED_TEXT_COLOUR};
                border-bottom: 2px solid transparent;
                padding: 10px 20px;
            }}

            QTabBar::tab:hover {{
                background: {config.INPUT_BACKGROUND_COLOUR};
            }}

            QTabBar::tab:selected {{
                background: {config.INPUT_BACKGROUND_COLOUR};
                color: {config.TEXT_COLOUR};
                border-bottom-color: {config.SECONDARY_COLOUR};
            }}
        """)

    def browse_file(self):

        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Select lesson recording",
            str(self.recording_directory),
            config.MEDIA_FILE_FILTER,
        )

        if filename:
            self.recording_directory = Path(filename).parent
            self.file_input.setText(filename)

    def start_transcription(self):

        media_text = self.file_input.text().strip()
        media_file = Path(media_text).expanduser()

        if not media_text or not media_file.is_file():

            QMessageBox.warning(
                self,
                config.APPLICATION_DISPLAY_NAME,
                "Select a valid recording first.",
            )

            return

        self.transcript_segments = []
        self.original_transcript = ""

        self.transcript_editor.clear()
        self.report_editor.clear()

        self.progress_bar.setValue(0)

        self.worker = TaskWorker(
            "transcribe",
            media_file=str(media_file.absolute()),
            language=self.language_combo.currentData(),
            diarization=self.diarization_checkbox.isChecked(),
            parent=self,
        )

        self.start_worker()

    def generate_report(self):

        transcript = self.transcript_editor.toPlainText().strip()

        instruction = (
            self.instruction_editor.toPlainText().strip()
        )

        if not transcript or not instruction:

            QMessageBox.warning(
                self,
                config.APPLICATION_DISPLAY_NAME,
                "A transcript and report instructions are required.",
            )

            return

        tutor_name = self.tutor_name_input.text().strip()
        tutee_name = self.tutee_name_input.text().strip()
        if not tutor_name or not tutee_name:
            QMessageBox.warning(
                self,
                config.APPLICATION_DISPLAY_NAME,
                "Enter both the tutor name and the tutee name to generate a report.",
            )
            (self.tutee_name_input if tutor_name else self.tutor_name_input).setFocus()
            return

        instruction += f"\n\nLesson participants:\nTutor: {tutor_name}\nTutee: {tutee_name}"

        self.worker = TaskWorker(
            "generate_report",
            transcript=transcript,
            instruction=instruction,
            parent=self,
        )

        self.progress_bar.setRange(0, 0)

        self.start_worker()

    def start_worker(self):

        self.set_busy(True)

        self.worker.status.connect(
            self.status_label.setText
        )

        self.worker.progress.connect(
            self.progress_bar.setValue
        )

        self.worker.succeeded.connect(
            self.on_task_succeeded
        )

        self.worker.failed.connect(
            self.on_task_failed
        )

        self.worker.finished.connect(
            self.on_worker_finished
        )

        self.worker.start()

    def on_task_succeeded(self, result):

        if isinstance(result, dict):

            self.transcript_segments = result["segments"]

            lines = []

            for segment in self.transcript_segments:

                heading = []

                if config.PDF_INCLUDE_TIMESTAMPS:
                    heading.append(
                        f"[{self.format_time(segment['start'])}"
                        f" - {self.format_time(segment['end'])}]"
                    )

                if config.PDF_INCLUDE_SPEAKER_LABELS:
                    heading.append(segment["speaker"])

                if heading:
                    lines.append(" ".join(heading))

                lines.append(segment["text"])
                lines.append("")

            self.original_transcript = "\n".join(lines)

            self.transcript_editor.setPlainText(
                self.original_transcript
            )

            self.tabs.setCurrentIndex(0)

            self.status_label.setText(
                "Transcription complete"
            )

        elif isinstance(result, str):

            self.report_editor.setPlainText(
                report_editor_text(
                    result,
                    tutor_name=self.tutor_name_input.text().strip(),
                    tutee_name=self.tutee_name_input.text().strip(),
                )
            )

            self.tabs.setCurrentIndex(1)

            self.status_label.setText(
                "Report generated"
            )

        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(100)

    def on_task_failed(self, message):

        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)

        self.status_label.setText("Processing failed")

        QMessageBox.critical(
            self,
            config.APPLICATION_DISPLAY_NAME,
            message,
        )

    def on_worker_finished(self):

        worker = self.worker
        self.worker = None

        if worker:
            worker.deleteLater()

        self.set_busy(False)

    def set_busy(self, busy):

        self.transcribe_button.setEnabled(not busy)
        self.generate_button.setEnabled(not busy)

        self.transcript_editor.setReadOnly(busy)
        self.report_editor.setReadOnly(busy)
        self.tutor_name_input.setReadOnly(busy)
        self.tutee_name_input.setReadOnly(busy)

        self.update_export_state()

    def update_export_state(self):

        busy = self.worker is not None

        has_content = bool(
            self.transcript_editor.toPlainText().strip()
            or self.report_editor.toPlainText().strip()
        )

        self.export_button.setEnabled(
            not busy and has_content
        )

    def save_pdf(self):

        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Export lesson report",
            str(
                self.pdf_directory / config.DEFAULT_REPORT_FILENAME
            ),
            "PDF files (*.pdf)",
        )

        if not filename:
            return

        if not filename.lower().endswith(".pdf"):
            filename += ".pdf"

        current_transcript = (
            self.transcript_editor.toPlainText()
        )

        edited_transcript = None

        if current_transcript != self.original_transcript:
            edited_transcript = current_transcript

        try:
            export_lesson_pdf(
                filename,
                self.transcript_segments,
                self.report_editor.toPlainText(),
                edited_transcript=edited_transcript,
                tutor_name=self.tutor_name_input.text().strip(),
                tutee_name=self.tutee_name_input.text().strip(),
            )
            self.pdf_directory = Path(filename).parent

            QMessageBox.information(
                self,
                config.APPLICATION_DISPLAY_NAME,
                f"PDF saved successfully:\n{filename}",
            )

        except Exception as exc:

            QMessageBox.critical(
                self,
                "PDF export failed",
                str(exc),
            )

    @staticmethod
    def format_time(seconds):

        seconds = int(seconds)

        hours, remainder = divmod(seconds, 3600)
        minutes, seconds = divmod(remainder, 60)

        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

    def closeEvent(self, event):

        if self.worker and self.worker.isRunning():

            QMessageBox.warning(
                self,
                config.APPLICATION_DISPLAY_NAME,
                "Wait for the current task to finish.",
            )

            event.ignore()
            return

        event.accept()
