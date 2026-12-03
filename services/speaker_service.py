
import config


class SpeakerDiarizationService:

    def __init__(self, model_path=config.DIARIZATION_MODEL_DIR):
        model_path = config.resolve_path(model_path)
        if not (model_path / "config.yaml").is_file():
            raise FileNotFoundError(f"Local speaker identification model is missing: {model_path}")

        from pyannote.audio import Pipeline

        self.pipeline = Pipeline.from_pretrained(model_path)

        if self.pipeline is None:
            raise RuntimeError(
                "Could not load the diarization pipeline."
            )

    def assign_speakers(self, audio_file, segments):

        from faster_whisper.audio import decode_audio
        from torch import from_numpy

        sample_rate = 16000
        waveform = from_numpy(decode_audio(str(audio_file), sampling_rate=sample_rate))
        result = self.pipeline({
            "waveform": waveform.unsqueeze(0),
            "sample_rate": sample_rate,
        })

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
