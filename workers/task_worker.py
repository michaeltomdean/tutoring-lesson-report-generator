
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
        num_speakers=2,
        instruction=None,
        transcript=None,
        role_name=None,
        parent=None,
    ):
        super().__init__(parent)

        self.task = task
        self.media_file = media_file
        self.language = language
        self.diarization = diarization
        self.num_speakers = num_speakers
        self.instruction = instruction
        self.transcript = transcript
        self.role_name = role_name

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

        self.status.emit(f"Transcribing recording on {service.device.upper()}…")

        result = service.transcribe(
            self.media_file,
            language=self.language,
            status_callback=self.status.emit,
            progress_callback=lambda value: self.progress.emit(
                int(value * 0.85) if self.diarization else value
            ),
        )

        del service

        if self.diarization and result["segments"]:

            from services.speaker_service import (
                SpeakerDiarizationService,
            )

            self.status.emit("Loading speaker identification model…")

            diarizer = SpeakerDiarizationService()

            def speaker_progress(step, _, total=None, completed=None, **kwargs):
                label = {
                    "segmentation": "Detecting speech",
                    "embeddings": "Comparing voices",
                }.get(step, "Assigning speaker labels")
                detail = f" ({completed}/{total})" if total and completed is not None else ""
                self.status.emit(f"{label} on {diarizer.device.upper()}{detail}…")
                if step == "segmentation":
                    self.progress.emit(85 + int(6 * completed / total) if detail else 91)
                elif step == "embeddings":
                    self.progress.emit(91 + int(8 * completed / total) if detail else 99)

            self.status.emit(f"Identifying speakers on {diarizer.device.upper()}…")
            result["segments"] = diarizer.assign_speakers(
                self.media_file,
                result["segments"],
                hook=speaker_progress,
                num_speakers=self.num_speakers,
                status_callback=self.status.emit,
            )

            del diarizer
            speakers = list(dict.fromkeys(
                s["speaker"] for s in result["segments"]
                if s["speaker"] != config.DEFAULT_SPEAKER_LABEL
            ))
            result["speakers"] = speakers
            if len(speakers) == 2:
                from services.llm_service import LocalLLMService
                from services.roles import suggest_roles

                self.status.emit("Suggesting speaker roles locally…")
                try:
                    model = LocalLLMService(context_size=8192)
                    try:
                        result["suggestions"] = suggest_roles(model, result["segments"], speakers)
                    finally:
                        model.close()
                except Exception as exc:  # noqa: BLE001 - optional model must not discard transcription
                    # Keep a successful transcript available even if inference fails.
                    result["suggestion_error"] = str(exc)

        self.progress.emit(100)
        self.succeeded.emit(result)

    def generate_report(self):
        from services.llm_service import LocalLLMService

        self.status.emit("Loading local language model...")

        service = LocalLLMService()

        try:
            self.status.emit(f"Reading transcript on {service.device}…")

            def report_progress(chunks):
                if chunks == 1 or chunks % 32 == 0:
                    self.status.emit(f"Writing lesson report on {service.device}…")

            if self.role_name:
                from services.roles import generate_with_roles

                report, sources = generate_with_roles(
                    service, self.instruction, self.transcript, self.role_name,
                    report_progress, self.status.emit,
                )
                self.succeeded.emit((report, sources))
                return

            report = service.generate(
                self.instruction,
                self.transcript,
                chunk_callback=report_progress,
            )

            self.succeeded.emit(report)

        finally:
            service.close()
