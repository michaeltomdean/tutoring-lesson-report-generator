
from faster_whisper import WhisperModel

import config


class WhisperService:

    def __init__(
        self,
        model_name=config.WHISPER_MODEL_NAME,
        device=config.WHISPER_DEVICE,
        compute_type=config.WHISPER_COMPUTE_TYPE,
    ):
        self.model = WhisperModel(
            model_name,
            device=device,
            compute_type=compute_type,
        )

    def transcribe(
        self,
        media_file,
        language=config.DEFAULT_LANGUAGE,
        progress_callback=None,
    ):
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
