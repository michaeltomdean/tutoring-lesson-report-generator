
import logging
import os

import config

logger = logging.getLogger(__name__)


class SpeakerDiarizationService:

    def __init__(self, model_path=config.DIARIZATION_MODEL_DIR, device=config.DIARIZATION_DEVICE):
        model_path = config.resolve_path(model_path)
        if not (model_path / "config.yaml").is_file():
            raise FileNotFoundError(f"Local speaker identification model is missing: {model_path}")

        os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")

        import torch
        from pyannote.audio import Pipeline

        self.pipeline = Pipeline.from_pretrained(model_path)

        if self.pipeline is None:
            raise RuntimeError(
                "Could not load the diarization pipeline."
            )

        self.automatic = device == "auto"
        if self.automatic:
            if torch.cuda.is_available():
                device = "cuda"
            elif torch.backends.mps.is_available():
                device = "mps"
            else:
                device = "cpu"

        try:
            self.pipeline.to(torch.device(device))
        except (RuntimeError, NotImplementedError) as error:
            if not self.automatic or device == "cpu":
                raise
            logger.warning("Speaker identification could not start on %s: %s", device, error)
            self.pipeline.to(torch.device("cpu"))
            device = "cpu"
        self.device = device

    def assign_speakers(
        self, audio_file, segments, hook=None, status_callback=None, *, num_speakers=None
    ):
        if not segments:
            return []

        from faster_whisper.audio import decode_audio
        from torch import device, from_numpy

        sample_rate = 16000
        waveform = from_numpy(decode_audio(str(audio_file), sampling_rate=sample_rate))
        audio = {"waveform": waveform.unsqueeze(0), "sample_rate": sample_rate}
        try:
            result = self.pipeline(audio, hook=hook, num_speakers=num_speakers)
        except (RuntimeError, NotImplementedError) as error:
            if not self.automatic or self.device == "cpu":
                raise
            logger.warning("Speaker identification failed on %s: %s", self.device, error)
            if status_callback:
                status_callback("Speaker identification GPU processing failed. Retrying on CPU…")
            self.pipeline.to(device("cpu"))
            self.device = "cpu"
            result = self.pipeline(audio, hook=hook, num_speakers=num_speakers)

        annotation = getattr(
            result,
            "speaker_diarization",
            result,
        )

        speaker_turns = []

        for turn, _, speaker in annotation.itertracks(
            yield_label=True
        ):
            speaker_turns.append({
                "start": float(turn.start),
                "end": float(turn.end),
                "speaker": str(speaker),
            })

        updated_segments = []

        for segment in segments:

            best_label = config.DEFAULT_SPEAKER_LABEL
            best_overlap = 0.0

            for turn in speaker_turns:

                overlap = max(
                    0.0,
                    min(segment["end"], turn["end"])
                    - max(segment["start"], turn["start"]),
                )

                if overlap > best_overlap:
                    best_overlap = overlap
                    best_label = turn["speaker"]

            updated_segments.append({
                **segment,
                "speaker": config.SPEAKER_LABELS.get(
                    best_label,
                    best_label,
                ),
            })

        return updated_segments
