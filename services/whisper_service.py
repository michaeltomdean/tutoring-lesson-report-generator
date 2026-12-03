
import logging
import sys

from ctranslate2 import get_supported_compute_types
from faster_whisper import WhisperModel

import config
from services.hardware import metal_available

logger = logging.getLogger(__name__)


class WhisperService:

    def __init__(
        self,
        model_name=None,
        device=config.WHISPER_DEVICE,
        compute_type=config.WHISPER_COMPUTE_TYPE,
    ):
        packaged = getattr(sys, "frozen", False)
        if model_name is None:
            if packaged or config.WHISPER_MODEL_DIR.is_dir():
                model_name = config.WHISPER_MODEL_DIR
            else:
                model_name = config.WHISPER_MODEL_NAME

        if packaged:
            model_path = config.resolve_path(model_name)
            if not (model_path / "tokenizer.json").is_file():
                raise FileNotFoundError(f"Bundled Whisper model is incomplete: {model_path}")
            model_name = model_path

        self.model_name = str(model_name)
        self.local_files_only = packaged
        self.automatic = device == "auto"
        if self.automatic:
            device = "mps" if metal_available() else "cuda"
            try:
                if not get_supported_compute_types(device):
                    device = "cpu"
            except (RuntimeError, ValueError):
                device = "cpu"

        try:
            self._load_model(device, compute_type)
        except (RuntimeError, ValueError) as error:
            if not self.automatic or device == "cpu":
                raise
            logger.warning("Whisper could not start on %s. Retrying on CPU: %s", device, error)
            self._load_model("cpu", "int8")

    def _load_model(self, device, compute_type):
        if device == "cpu" and compute_type == "auto":
            compute_type = "int8"
        self.model = WhisperModel(
            self.model_name,
            device=device,
            compute_type=compute_type,
            local_files_only=self.local_files_only,
        )
        self.device = device

    def transcribe(self, media_file, language=config.DEFAULT_LANGUAGE, progress_callback=None,
                   status_callback=None):
        try:
            return self._transcribe(media_file, language, progress_callback)
        except RuntimeError as error:
            if not self.automatic or self.device == "cpu":
                raise
            logger.warning("Whisper failed on %s. Retrying on CPU: %s", self.device, error)
        if status_callback:
            status_callback("Whisper GPU processing failed. Retrying on CPU…")
        self.model = None
        self._load_model("cpu", "int8")
        return self._transcribe(media_file, language, progress_callback)

    def _transcribe(self, media_file, language, progress_callback):
        segments, info = self.model.transcribe(
            str(media_file),
            language=language,
            beam_size=config.WHISPER_BEAM_SIZE,
            vad_filter=config.WHISPER_VAD_FILTER,
        )

        duration = getattr(info, "duration", 0) or 0
        results = []

        for segment in segments:

            results.append({
                "start": float(segment.start),
                "end": float(segment.end),
                "text": segment.text.strip(),
                "speaker": config.DEFAULT_SPEAKER_LABEL,
            })

            if progress_callback and duration > 0:
                progress = int(segment.end / duration * 100)

                progress_callback(
                    min(99, max(0, progress))
                )

        if progress_callback:
            progress_callback(100)

        return {
            "text": " ".join(
                segment["text"] for segment in results
            ),
            "segments": results,
            "language": info.language,
            "duration": duration,
        }
