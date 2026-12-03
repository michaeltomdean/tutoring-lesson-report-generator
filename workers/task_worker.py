
from PySide6.QtCore import QThread, Signal

import config


class TaskWorker(QThread):

    progress = Signal(int)
    status = Signal(str)
    succeeded = Signal(object)
    failed = Signal(str)

    def __init__(
        self,
        task,
        *,
        media_file=None,
        language=config.DEFAULT_LANGUAGE,
        diarization=False,
        instruction=None,
        transcript=None,
        parent=None,
    ):
        super().__init__(parent)

        self.task = task
        self.media_file = media_file
        self.language = language
        self.diarization = diarization
        self.instruction = instruction
        self.transcript = transcript

    def run(self):
        try:
            if self.task == "transcribe":
                self.transcribe()

            elif self.task == "generate_report":
                self.generate_report()

            else:
                raise ValueError(
                    f"Unknown task: {self.task}"
                )

        except Exception as exc:
            self.failed.emit(str(exc))

    def transcribe(self):
        from services.whisper_service import WhisperService

        self.status.emit("Loading Whisper model...")

        service = WhisperService()

        self.status.emit("Transcribing recording...")

        result = service.transcribe(
            self.media_file,
            language=self.language,
            progress_callback=lambda value: self.progress.emit(
                int(value * 0.85) if self.diarization else value
            ),
        )

        if self.diarization:

            from services.speaker_service import (
                SpeakerDiarizationService,
            )

            self.status.emit("Identifying speakers...")

            diarizer = SpeakerDiarizationService()

            result["segments"] = diarizer.assign_speakers(
                self.media_file,
                result["segments"],
            )

        self.progress.emit(100)
        self.succeeded.emit(result)

    def generate_report(self):
        from services.llm_service import LocalLLMService

        self.status.emit("Loading local language model...")

        service = LocalLLMService()

        try:
            self.status.emit("Generating lesson report...")

            report = service.generate(
                self.instruction,
                self.transcript,
            )

            self.succeeded.emit(report)

        finally:
            service.close()
